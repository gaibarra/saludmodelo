"""Service appointments: school-scoped scheduling, expiring holds and acceptance."""
import hashlib,json
from datetime import timedelta
from django.db import transaction,IntegrityError
from django.db.models import Q,F
from django.core.serializers.json import DjangoJSONEncoder
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied,ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema
from drf_spectacular.types import OpenApiTypes
from .models import (Service,School,Site,SchoolMember,RoleAssignment,AppointmentRequest,
                     AppointmentProposal,AppointmentEvent,AgendaResource,PatientProfile)
from .admin_serializers import StrictSerializer
from .school_access import managed_schools
from .access import scopes
from .governance import record
from .person_names import person_name
from .workflow import Conflict

OPEN=['pending','information','proposed','confirmed']
PENDING_REQUEST=['pending','information','proposed']

def ensure_writable():
    from django.conf import settings
    if settings.AGENDA_READ_ONLY:raise PermissionDenied('La agenda está temporalmente en modo consulta. No se ha guardado ningún cambio.')

def appointments_enabled():
    from .public_portal import enabled
    enabled()

def patient(user):
    from .public_portal import patient_for
    return patient_for(user)

def schedulers(service):
    today=timezone.localdate()
    return RoleAssignment.objects.filter(service=service,role='scheduler',user__is_active=True,
        user__schoolmember__school_id=service.school_id,starts__lte=today,ends__gte=today,revoked_at__isnull=True).filter(
        Q(substitutes__isnull=True)|Q(substitutes__revoked_at__isnull=True,substitutes__user__is_active=True,substitutes__user__schoolmember__school_id=service.school_id,substitutes__starts__lte=today,substitutes__ends__gte=today))

def can_operate(user,service):
    return user.is_authenticated and user.is_active and service.school_id and not service.archived_at and service.pk in scopes(user,{'scheduler'}) and schedulers(service).filter(user=user).exists()

def service_rows(user):
    if not user.is_authenticated or not user.is_active:return Service.objects.none()
    candidates=Service.objects.filter(school__isnull=False).filter(Q(school_id__in=managed_schools(user))|Q(pk__in=scopes(user,{'scheduler'}))).distinct()
    schools=set(managed_schools(user))
    return Service.objects.filter(pk__in=[s.pk for s in candidates if s.school_id in schools or can_operate(user,s)])

def usable_resources(service):
    return service.agenda_resources.filter(active=True,site__archived_at__isnull=True,school_id=service.school_id).filter(
        Q(professional__isnull=True)|Q(professional__is_active=True,professional__schoolmember__school_id=service.school_id)).distinct()

def readiness(service):
    if service.kind=='academic':return 'Programa o espacio de práctica académica; no recibe solicitudes de atención'
    if service.archived_at:return 'Servicio archivado'
    if not service.school_id:return 'Falta escuela responsable'
    if not service.confirmed:return 'Pendiente de confirmación del servicio'
    if not any(service.pk in scopes(a.user,{'scheduler'}) for a in schedulers(service).select_related('user')):return 'Falta responsable de atención y agenda vigente'
    if not usable_resources(service).exists():return 'Faltan recursos de agenda'
    return ''

def event(row,actor,action,**kw):
    return AppointmentEvent.objects.create(request=row,actor=actor,action=action,**kw)

def expire_one(row):
    proposal=row.proposals.filter(status='held',expires_at__lte=timezone.now()).first()
    if proposal:
        proposal.status='expired';proposal.save(update_fields=['status'])
        row.status='pending';row.etag+=1;row.save(update_fields=['status','etag'])
        event(row,None,'expired',message='La propuesta venció. Tu solicitud vuelve a revisión.',details={'proposal':proposal.pk})

def expire_requests(ids=None):
    q=AppointmentRequest.objects.filter(proposals__status='held',proposals__expires_at__lte=timezone.now())
    if ids is not None:q=q.filter(pk__in=ids)
    for pk in q.values_list('pk',flat=True).distinct():
        with transaction.atomic():
            row=AppointmentRequest.objects.select_for_update().get(pk=pk)
            expire_one(row)

def proposal_item(p,staff=False):
    result={'id':p.pk,'previous':p.previous_id,'status':p.status,'site':p.site_id,'site_name':p.site.name,'timezone':p.site.timezone,
        'starts':p.starts,'ends':p.ends,'expires_at':p.expires_at,'instructions':p.instructions,
        'acceptance_channel':p.acceptance_channel,'accepted_at':p.accepted_at}
    if staff:result.update(resources=list(p.resources.values_list('id',flat=True)),accepted_by=p.accepted_by_id,contact_at=p.contact_at,contact_person=p.contact_person,acceptance_note=p.acceptance_note)
    return result

def patient_actions(row, p, now):
    actions=[]
    if row.status in ['pending','information','proposed']:
        actions.append('withdraw')
    if row.status=='information':actions.append('respond')
    if row.status=='proposed' and p and p.status=='held' and p.expires_at>now:
        actions.append('another_option')
        if row.service and not readiness(row.service) and not p.resources.exclude(pk__in=usable_resources(row.service)).exists():actions.append('accept')
    if row.status=='confirmed' and (p.starts if p else row.confirmed_start) and (p.starts if p else row.confirmed_start)>now:actions.append('cancel')
    if row.status=='cancelled' and row.service and not readiness(row.service) and not AppointmentRequest.objects.filter(patient=row.patient,service=row.service,status__in=PENDING_REQUEST).exclude(pk=row.pk).exists():actions.append('reopen')
    if row.status in OPEN and row.service and not row.service.archived_at:actions.append('message')
    return actions

def item(row,staff=False,user=None,summary=False):
    proposals=list(row.proposals.select_related('site').order_by('id'))
    now=timezone.now();latest=proposals[-1] if proposals else None
    events=list(row.events.select_related('actor').order_by('id'))
    correspondence=[e for e in events if e.action in ['message','respond','reply']]
    pending_reply=row.status in OPEN and bool(correspondence and correspondence[-1].action in ['message','respond'])
    public_messages=[e for e in events if e.message and e.action in ['message','respond','reply','request_information']]
    last_message=public_messages[-1] if public_messages else None
    result={'latest_message':{'sender':'Tú' if last_message.actor_id==row.patient.user_id else 'Equipo del servicio','message':last_message.message,'created_at':last_message.created_at} if last_message else None,
        'server_time':now,'school':row.service.school_id if row.service else None,'school_name':row.service.school.name if row.service and row.service.school else '',
        'allowed_actions':patient_actions(row,latest,now) if not staff else [],'pending_reply':pending_reply,
        'schedule_finished':bool(row.status=='confirmed' and latest and latest.ends<=now),
        'id':str(row.public_id),'service':row.service_slug,'service_id':row.service_id,'service_name':row.service.name if row.service else row.service_slug,
        'site_preference':row.site_preference,'preferred_site':row.preferred_site_id,'preferred_site_name':row.preferred_site.name if row.preferred_site_id else {'cholul':'Cholul','casita':'Casita'}.get(row.site_preference,'Cualquiera'),'preferred_day':row.preferred_day,
        'preferred_time':row.preferred_time,'status':row.status,'reason':row.reason,'availability':row.availability,'etag':row.etag,'created_at':row.created_at,
        'confirmed_start':row.confirmed_start,'confirmed_site':row.confirmed_site,'first_response_at':row.first_response_at,
        'proposals':[proposal_item(p,staff) for p in (proposals[-1:] if summary else proposals)],
        'events':[{'sender':'Tú' if e.actor_id==row.patient.user_id else ('Equipo del servicio' if e.actor_id else 'Sistema'),'action':e.action,'channel':e.channel,'message':e.message,'created_at':e.created_at,
                   **({'actor':person_name(e.actor) if e.actor else 'Sistema','internal_note':e.internal_note,'details':e.details} if staff else {})}
                  for e in ([] if summary else events) if staff or e.message],
        'legacy_review':row.service_id is None or (row.status=='confirmed' and not proposals)}
    if staff:result.update(patient_name=person_name(row.patient.user),patient_email=row.patient.email_normalized,patient_phone=row.patient.phone,
        can_operate=bool(row.service and can_operate(user,row.service)),coverage_issue=readiness(row.service) if row.service else 'Servicio histórico pendiente de identificar')
    return result

class AgendaRequestInput(StrictSerializer):
    service_id=serializers.IntegerField(min_value=1,required=False)
    service=serializers.CharField(max_length=40,required=False)
    preferred_site=serializers.IntegerField(min_value=1,required=False,allow_null=True)
    site_preference=serializers.CharField(max_length=20,default='indistinta')
    preferred_day=serializers.DateField(required=False,allow_null=True)
    preferred_time=serializers.TimeField(required=False,allow_null=True)
    reason=serializers.CharField(max_length=500,required=False,allow_blank=True,default='')
    availability=serializers.CharField(max_length=500,required=False,allow_blank=True,default='')
    client_key=serializers.UUIDField()
    def validate(self,v):
        if ('service_id' in v)==('service' in v):raise ValidationError('Seleccione un servicio concreto.')
        if v.get('preferred_day') and v['preferred_day']<timezone.localdate():raise ValidationError('Seleccione una fecha futura.')
        if v.get('preferred_time') and not v.get('preferred_day'):raise ValidationError('Indique el día del horario preferido.')
        return v

class AgendaActionInput(StrictSerializer):
    version=serializers.IntegerField(min_value=1)
    client_key=serializers.UUIDField()
    action=serializers.ChoiceField(choices=['request_information','respond','propose','accept','accept_phone','another_option','decline','withdraw','cancel','reopen','attended','absent','contact','note','message','reply'])
    message=serializers.CharField(max_length=2000,allow_blank=True,default='')
    internal_note=serializers.CharField(max_length=2000,allow_blank=True,default='')
    starts=serializers.DateTimeField(required=False)
    ends=serializers.DateTimeField(required=False)
    site=serializers.IntegerField(min_value=1,required=False)
    resources=serializers.ListField(child=serializers.IntegerField(min_value=1),min_length=1,max_length=20,required=False)
    instructions=serializers.CharField(max_length=2000,allow_blank=True,default='')
    proposal=serializers.IntegerField(min_value=1,required=False)
    contact_at=serializers.DateTimeField(required=False)
    contact_person=serializers.CharField(max_length=150,required=False)
    contact_result=serializers.ChoiceField(choices=['no_answer','contacted','accepted'],required=False)
    acceptance_note=serializers.CharField(max_length=500,required=False,allow_blank=True)

class PatientRequests(APIView):
    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self,request):
        profile=patient(request.user)
        rows=AppointmentRequest.objects.filter(patient=profile)
        expire_requests(rows.values('pk'))
        rows=rows.select_related('service__school','patient__user')
        if request.query_params.get('view')=='summary':
            from .portal_account import summary_page
            return summary_page(request, rows)
        return private({'results':[item(r) for r in rows.order_by('-id')]})
    @extend_schema(request=AgendaRequestInput,responses=OpenApiTypes.OBJECT)
    @transaction.atomic
    def post(self,request):
        ensure_writable()
        profile=patient(request.user);v=validated(AgendaRequestInput,request)
        # Lock the user profile to serialize duplicate/retry creation.
        PatientProfile.objects.select_for_update().get(pk=profile.pk)
        if 'service_id' in v:service=get_object_or_404(Service,pk=v['service_id'])
        else:
            matches=Service.objects.filter(Q(public_slug=v['service'])|Q(institutional_information__area=v['service']),archived_at__isnull=True).distinct()
            if matches.count()!=1:raise ValidationError('Categoría sin correspondencia única; seleccione el servicio real.')
            service=matches.get()
        values={'service_id':service.pk,'preferred_site_id':v.get('preferred_site'),'site_preference':v['site_preference'],'preferred_day':v.get('preferred_day'),'preferred_time':v.get('preferred_time'),'reason':v['reason'],'availability':v['availability']}
        old=AppointmentRequest.objects.filter(patient=profile,client_key=v['client_key']).first()
        if old:
            if any(getattr(old,k)!=value for k,value in values.items()):raise ValidationError('Clave usada para otra solicitud.')
            return private(item(old))
        service=Service.objects.select_for_update().get(pk=service.pk)
        issue=readiness(service)
        if issue:raise ValidationError('Este servicio aún no recibe solicitudes. Consulta su contacto en el directorio.')
        if v.get('preferred_site') and not usable_resources(service).filter(site_id=v['preferred_site']).exists():raise ValidationError('Sede no disponible en este servicio.')
        if AppointmentRequest.objects.filter(patient=profile,service=service,status__in=PENDING_REQUEST).exists():raise ValidationError('Ya tiene una solicitud abierta para este servicio.')
        row=AppointmentRequest.objects.create(patient=profile,service_slug=service.public_slug or str(service.pk),client_key=v['client_key'],**values)
        event(row,request.user,'requested',message='Solicitud recibida; aún no hay cita confirmada.')
        return private(item(row),201)

class PatientAction(APIView):
    @extend_schema(request=AgendaActionInput,responses=OpenApiTypes.OBJECT)
    def post(self,request,public_id):
        profile=patient(request.user)
        row=get_object_or_404(AppointmentRequest,public_id=public_id,patient=profile)
        return perform(request,row,False)

class StaffRequests(APIView):
    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self,request):
        appointments_enabled()
        services=list(service_rows(request.user).select_related('school'))
        # Do not expose another school's requests through shared public categories.
        rows=AppointmentRequest.objects.filter(service__in=services).select_related('service','patient__user')
        selected=request.query_params.get('service')
        if selected:
            if not selected.isdigit() or int(selected) not in [s.pk for s in services]:raise PermissionDenied('Servicio no autorizado.')
            rows=rows.filter(service_id=int(selected))
        target=request.query_params.get('request')
        if target:
            from uuid import UUID
            try:target=UUID(target)
            except (ValueError,TypeError):raise ValidationError('Solicitud inválida.')
            row=get_object_or_404(rows,public_id=target)
            rows=rows.filter(pk=row.pk)
        expire_requests(rows.values('pk'))
        resources=AgendaResource.objects.filter(services__in=services,active=True).distinct().order_by('name','id')
        return private({'results':[item(r,True,request.user) for r in rows.order_by('-id')],
            'services':[{'id':s.pk,'name':s.name,'school':s.school_id,'coverage_issue':readiness(s),'can_operate':bool(can_operate(request.user,s))} for s in services if not s.archived_at],
            'resources':[resource_item(r) for r in resources]})

class StaffAction(APIView):
    @extend_schema(request=AgendaActionInput,responses=OpenApiTypes.OBJECT)
    def post(self,request,public_id):
        appointments_enabled()
        row=get_object_or_404(AppointmentRequest,public_id=public_id,service__in=service_rows(request.user))
        return perform(request,row,True)

def validated(cls,request):
    s=cls(data=request.data);s.is_valid(raise_exception=True);return s.validated_data

def private(data,status=200):
    r=Response(data,status=status);r['Cache-Control']='private, no-store';return r

def perform(request,initial,staff,payload=None):
    ensure_writable()
    v=payload if payload is not None else validated(AgendaActionInput,request)
    if not staff:
        if v['action'] not in ['respond','accept','another_option','withdraw','cancel','reopen','message']:raise PermissionDenied('Acción reservada al responsable de agenda.')
        if v['internal_note'] or any(k in v for k in ['contact_at','contact_person','contact_result','acceptance_note','resources','site','starts','ends']):raise ValidationError('Campos reservados al personal.')
    # Expiration commits independently even if the following request is stale.
    expire_requests([initial.pk])
    with transaction.atomic():
        PatientProfile.objects.select_for_update().get(pk=initial.patient_id)
        if initial.service_id:
            service=Service.objects.get(pk=initial.service_id)
            if service.school_id:School.objects.select_for_update().get(pk=service.school_id)
            service=Service.objects.select_for_update().get(pk=service.pk)
        else:service=None
        row=AppointmentRequest.objects.select_for_update().get(pk=initial.pk)
        if staff and (not service or not can_operate(request.user,service)):raise PermissionDenied('Requiere función vigente de Responsable de atención y agenda.')
        digest=hashlib.sha256(json.dumps(v,sort_keys=True,cls=DjangoJSONEncoder).encode()).hexdigest()
        old=row.events.filter(actor=request.user,client_key=v['client_key']).first()
        if old:
            if old.payload_hash!=digest:raise ValidationError('Clave usada para otra acción.')
            return private(item(row,staff,request.user))
        if row.etag!=v['version']:raise Conflict()
        action=v['action'];now=timezone.now();before=row.status
        p=row.proposals.order_by('-id').first()
        details={'previous_status':before}
        message=v['message']
        if action in ['request_information','respond','another_option','decline','withdraw','cancel','reopen','contact','note','message','reply'] and not message:raise ValidationError('Indique el motivo o mensaje.')
        def need(states):
            if row.status not in states:raise ValidationError('Acción incompatible con el estado actual.')
        def release(status):
            if p and p.status in ['held','accepted']:
                p.status=status;p.save(update_fields=['status'])
        if action=='propose':
            need(['pending'])
            if not service or readiness(service):raise ValidationError('Servicio sin configuración o responsable vigente.')
            if not all(k in v for k in ['starts','ends','site','resources']):raise ValidationError('Indique horario, sede y recursos.')
            if v['starts']<=now or v['ends']<=v['starts']:raise ValidationError('El horario debe ser futuro y tener duración positiva.')
            ids=sorted(set(v['resources']))
            resources=list(AgendaResource.objects.select_for_update().filter(pk__in=ids).order_by('pk'))
            if len(resources)!=len(ids) or any(not r.active or r.school_id!=service.school_id or r.site_id!=v['site'] or not usable_resources(service).filter(pk=r.pk).exists() for r in resources):raise ValidationError('Recursos ajenos, inactivos o de otra sede.')
            from .calendar_api import legacy_extra_conflicts
            legacy_extra_conflicts(service,row.patient,resources,v['starts'],v['ends'])
            busy=AppointmentProposal.objects.filter(resources__in=resources,starts__lt=v['ends'],ends__gt=v['starts']).filter(Q(status__in=['accepted','completed'])|Q(status='held',expires_at__gt=now))
            if busy.exists():raise ValidationError('Uno de los recursos ya está reservado en ese horario.')
            p=AppointmentProposal.objects.create(request=row,previous=p,site_id=v['site'],starts=v['starts'],ends=v['ends'],expires_at=min(now+timedelta(hours=service.agenda_hold_hours),v['starts']),instructions=v['instructions'],created_by=request.user)
            p.resources.set(resources);row.status='proposed';message=message or 'Tienes una propuesta de cita pendiente de aceptación.'
        elif action in ['accept','accept_phone']:
            need(['proposed'])
            if not p or p.status!='held' or p.pk!=v.get('proposal') or p.expires_at<=now:raise ValidationError('La propuesta ya no está vigente.')
            if not service or readiness(service):raise ValidationError('El servicio requiere revisión antes de confirmar.')
            if p.resources.exclude(pk__in=usable_resources(service)).exists():raise ValidationError('Algún recurso ya no está disponible; solicite otra propuesta.')
            from .calendar_api import legacy_extra_conflicts
            legacy_extra_conflicts(service,row.patient,list(p.resources.select_related('site')),p.starts,p.ends)
            # Patient profile was locked first: concurrent cross-school acceptances serialize.
            overlap=AppointmentProposal.objects.filter(request__patient=row.patient,request__status__in=['confirmed','attended'],status__in=['accepted','completed'],starts__lt=p.ends,ends__gt=p.starts).exclude(request=row).select_related('request').first()
            if overlap:
                if staff:raise ValidationError('El usuario tiene una cita incompatible con este horario. Solicite otra opción.')
                raise ValidationError({'detail':'Ya tienes una cita confirmada que se cruza con este horario. Solicita otra opción.','conflicting_request':str(overlap.request.public_id)})
            if action=='accept_phone':
                if v.get('contact_result') != 'accepted' or not v.get('contact_person'):
                    raise ValidationError('Indique quién aceptó la cita y confirme su aceptación.')
                contact_at = v.get('contact_at', now)
                if not p.created_at.replace(microsecond=0) <= contact_at <= now:
                    raise ValidationError('La hora de la llamada debe estar entre la creación de la propuesta y el momento actual.')
                p.contact_at = contact_at
                p.contact_person = v['contact_person']
                p.acceptance_note = v.get('acceptance_note', '')
            elif staff:raise ValidationError('Use aceptación telefónica; la aceptación desde cuenta corresponde al usuario.')
            p.status='accepted';p.accepted_by=request.user;p.accepted_at=now;p.acceptance_channel='phone' if staff else 'account';p.save()
            row.status='confirmed';row.confirmed_start=p.starts;row.confirmed_site=p.site.name[:20]
            message='Cita confirmada por teléfono.' if staff else 'Aceptaste la propuesta. Cita confirmada.'
        elif action=='request_information':need(['pending']);row.status='information'
        elif action=='respond':need(['information']);row.status='pending'
        elif action=='another_option':need(['proposed']);release('released');row.status='pending'
        elif action=='decline':need(['pending','information','proposed']);release('released');row.status='declined'
        elif action=='withdraw':need(['pending','information','proposed']);release('released');row.status='withdrawn'
        elif action=='cancel':
            need(['confirmed'])
            start=p.starts if p else row.confirmed_start
            if not start or start<=now:raise ValidationError('La cancelación debe realizarse antes del inicio.')
            release('cancelled');row.status='cancelled'
            from .models import CalendarSession
            for alternative in CalendarSession.objects.select_for_update().filter(replaces_legacy=p,status='held'):
                alternative.status='cancelled';alternative.revision+=1;alternative.save(update_fields=['status','revision'])
                from .calendar_api import audit
                audit(request.user,'cancelled',service=alternative.service,person=alternative.person,session=alternative,reason='La cita original fue cancelada.')
        elif action=='reopen':
            need(['cancelled'])
            if not service or readiness(service):raise ValidationError('Servicio no disponible para reprogramar.')
            if AppointmentRequest.objects.filter(patient=row.patient,service=service,status__in=PENDING_REQUEST).exclude(pk=row.pk).exists():raise ValidationError('Existe otra solicitud abierta.')
            row.status='pending';row.confirmed_start=None;row.confirmed_site=''
        elif action in ['attended','absent']:
            need(['confirmed','attended','absent'])
            if not p or p.status not in ['accepted','completed']:raise ValidationError('Cita histórica sin propuesta; requiere revisión.')
            if now<(p.starts if action=='attended' else p.ends):raise ValidationError('Aún no corresponde registrar este resultado.')
            if before in ['attended','absent'] and not message:raise ValidationError('Indique motivo de corrección.')
            row.status=action;p.status='completed';p.save(update_fields=['status']);message=message or ('Asistencia registrada.' if action=='attended' else 'Inasistencia registrada.')
        elif action in ['message','reply']:
            need(OPEN)
            if not service or service.archived_at:raise ValidationError('Este servicio ya no admite mensajes nuevos.')
            if (action=='reply') != staff:raise PermissionDenied('Acción no autorizada para esta cuenta.')
        elif action=='contact':
            if not v.get('contact_at') or v['contact_at']>now or not v.get('contact_person') or v.get('contact_result') not in ['no_answer','contacted']:raise ValidationError('Registre fecha, contacto y resultado; para aceptar use la acción específica.')
            details.update(contact_at=v['contact_at'].isoformat(),contact_person=v['contact_person'],contact_result=v['contact_result'])
        elif action=='note':
            v['internal_note']=message;message=''
        if p:details['proposal']=p.pk
        row.etag+=1
        if staff:
            row.reviewed_by=request.user;row.reviewed_at=now
            if not row.first_response_at and action not in ['note']:row.first_response_at=now
        row.save()
        event(row,request.user,action,channel='phone' if action in ['accept_phone','contact'] else 'account',message=message,internal_note=v['internal_note'],details=details,client_key=v['client_key'],payload_hash=digest)
        return private(item(row,staff,request.user))

def resource_item(r):
    return {'id':r.pk,'name':r.name,'kind':r.kind,'site':r.site_id,'site_name':r.site.name,'school':r.school_id,'professional':r.professional_id,'active':r.active,'etag':r.etag,'services':list(r.services.values_list('id',flat=True))}

class ConfigurationInput(StrictSerializer):
    action=serializers.ChoiceField(choices=['resource','hold_hours'])
    id=serializers.IntegerField(min_value=1,required=False)
    version=serializers.IntegerField(min_value=1,required=False)
    name=serializers.CharField(max_length=160,required=False)
    kind=serializers.ChoiceField(choices=['room','chair','professional'],required=False)
    professional=serializers.IntegerField(min_value=1,required=False,allow_null=True)
    site=serializers.IntegerField(min_value=1,required=False)
    services=serializers.ListField(child=serializers.IntegerField(min_value=1),min_length=1,required=False)
    active=serializers.BooleanField(default=True)
    service=serializers.IntegerField(min_value=1,required=False)
    hours=serializers.IntegerField(min_value=1,max_value=168,required=False)

class AgendaConfiguration(APIView):
    def school(self,user,pk):return get_object_or_404(School,pk=pk,pk__in=managed_schools(user))
    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self,request,pk):
        school=self.school(request.user,pk)
        services=Service.objects.filter(school=school,archived_at__isnull=True).order_by('name','id')
        return private({'school':school.name,'services':[{'id':s.pk,'name':s.name,'hours':s.agenda_hold_hours,'coverage_issue':readiness(s)} for s in services],
            'resources':[resource_item(r) for r in AgendaResource.objects.filter(school=school).order_by('name','id')],
            'sites':list(Site.objects.filter(archived_at__isnull=True,campus__institution_id=school.institution_id).values('id','name','timezone')),
            'people':[{'id':m.user_id,'name':person_name(m.user)} for m in SchoolMember.objects.filter(school=school,user__is_active=True,user__patient_profile__isnull=True).select_related('user').order_by('user__last_name','user__first_name','user_id')]})
    @extend_schema(request=ConfigurationInput,responses=OpenApiTypes.OBJECT)
    @transaction.atomic
    def post(self,request,pk):
        ensure_writable()
        school=self.school(request.user,pk);School.objects.select_for_update().get(pk=school.pk)
        v=validated(ConfigurationInput,request)
        if v['action']=='hold_hours':
            if not v.get('service') or not v.get('hours'):raise ValidationError('Indique servicio y horas.')
            service=get_object_or_404(Service.objects.select_for_update(),pk=v['service'],school=school,archived_at__isnull=True)
            service.agenda_hold_hours=v['hours'];service.etag+=1;service.save(update_fields=['agenda_hold_hours','etag'])
            record(request.user,school.institution_id,'agenda.hours',service.pk,f"Reserva temporal: {v['hours']} horas",service)
            return private({'id':service.pk})
        if not all(k in v for k in ['name','kind','site','services']):raise ValidationError('Indique nombre, tipo, sede y servicios.')
        site=get_object_or_404(Site,archived_at__isnull=True,pk=v['site'],campus__institution_id=school.institution_id)
        services=list(Service.objects.filter(pk__in=set(v['services']),school=school,archived_at__isnull=True))
        if len(services)!=len(set(v['services'])):raise ValidationError('Servicios ajenos o archivados.')
        professional=v.get('professional')
        if v['kind']=='professional':
            if not professional or not SchoolMember.objects.filter(school=school,user_id=professional,user__is_active=True,user__patient_profile__isnull=True).exists():raise ValidationError('Seleccione un profesional de esta escuela.')
        elif professional:raise ValidationError('El vínculo personal requiere tipo Profesional.')
        resource=None
        if v.get('id'):
            resource=get_object_or_404(AgendaResource.objects.select_for_update(),pk=v['id'],school=school)
            if resource.etag!=v.get('version'):raise Conflict()
            if AppointmentProposal.objects.filter(resources=resource).filter(Q(status__in=['accepted','completed'],ends__gt=timezone.now())|Q(status='held',expires_at__gt=timezone.now())).exists():raise ValidationError('El recurso tiene reservas vigentes; resuélvalas antes de cambiarlo.')
        try:
            with transaction.atomic():
                if resource is None:resource=AgendaResource(school=school)
                for k in ['name','kind','active']:setattr(resource,k,v[k])
                resource.site=site;resource.professional_id=professional;resource.etag+=1 if resource.pk else 0;resource.save();resource.services.set(services)
        except IntegrityError:raise ValidationError('Ya existe ese recurso o profesional en la escuela.')
        record(request.user,school.institution_id,'agenda.resource',resource.pk,'Configuración de recurso de agenda')
        return private(resource_item(resource))

class LegacyWithdraw(APIView):
    @extend_schema(request=OpenApiTypes.OBJECT,responses=OpenApiTypes.OBJECT)
    def post(self,request,public_id):
        import uuid
        from .public_portal import WithdrawInput
        profile=patient(request.user)
        row=get_object_or_404(AppointmentRequest,public_id=public_id,patient=profile)
        version=validated(WithdrawInput,request)['version']
        v={'action':'withdraw','version':version,'client_key':uuid.uuid5(uuid.NAMESPACE_URL,f'{public_id}/withdraw/{version}'),'message':'Solicitud retirada por el usuario.','internal_note':''}
        return perform(request,row,False,v)
