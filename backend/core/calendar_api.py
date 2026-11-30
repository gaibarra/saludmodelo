"""School-scoped assisted scheduling. Legacy proposals remain authoritative.
All mutations reuse agenda permissions and serialize on the school/resource locks.
"""
import hashlib, json, secrets, uuid, unicodedata
from datetime import timedelta, datetime, time
from zoneinfo import ZoneInfo
from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.core.serializers.json import DjangoJSONEncoder
from rest_framework import serializers
from rest_framework.views import APIView
from rest_framework.exceptions import ValidationError, PermissionDenied
from drf_spectacular.utils import extend_schema
from drf_spectacular.types import OpenApiTypes
from .models import (CalendarPerson, CalendarSession, CalendarSeries, ResourceOpening,
    ResourceException, CalendarEvent, CalendarOperation, CalendarLinkCode, Service,
    School, PatientProfile, AgendaResource, AppointmentProposal, AppointmentRequest, CalendarFollowup)
from .admin_serializers import StrictSerializer
from .agenda import (can_operate, service_rows, usable_resources, readiness, private,
    patient, event as legacy_event, expire_requests, ensure_writable)
from .governance import managed_services
from .person_names import person_name
from .workflow import Conflict

CHANNELS=['phone','in_person','account']
LIVE=['confirmed','attended','absent']

def visible_services(user):
    return Service.objects.filter(Q(pk__in=service_rows(user))|Q(pk__in=managed_services(user))).filter(school__isnull=False).distinct()

def school_access(user, school, operate=False):
    try:school=int(school)
    except (TypeError,ValueError):raise ValidationError('Escuela inválida.')
    services=visible_services(user).filter(school_id=school)
    if operate:services=services.filter(pk__in=[s.pk for s in services if can_operate(user,s)])
    if not services.exists():raise PermissionDenied('No tiene acceso a esta escuela.')
    return services

def audit(actor, action, *, service=None, person=None, session=None, channel='staff', reason='', details=None):
    return CalendarEvent.objects.create(actor=actor,school_id=(service.school_id if service else person.school_id),service=service,person=person,session=session,action=action,channel=channel,reason=reason,details=details or {})

def active(qs):
    return qs.filter(Q(status__in=LIVE)|Q(status='held',expires_at__gt=timezone.now()))

def person_item(p):
    return {'id':p.pk,'folio':str(p.folio),'name':f'{p.last_name} {p.first_name}'.strip(),
        'first_name':p.first_name,'last_name':p.last_name,'phone':p.phone,'email':p.email,
        'no_contact':p.no_contact,'linked':bool(p.profile_id),'revision':p.revision}

def session_item(s, user=None, staff=True):
    result={'id':str(s.public_id),'legacy':False,'title':person_item(s.person)['name'] if staff else s.service.name,
        'service':s.service_id,'service_name':s.service.name,'school':s.service.school_id,'school_name':s.service.school.name,
        'site':s.site_id,'site_name':s.site.name,'timezone':s.site.timezone,'starts':s.starts,'ends':s.ends,
        'status':s.status,'expires_at':s.expires_at,'revision':s.revision,'origin':s.origin,
        'series':str(s.series.public_id) if s.series_id else None,'replaces':str(s.replaces.public_id) if s.replaces_id else None,
        'instructions':s.instructions,'accepted_at':s.accepted_at,'can_operate':bool(staff and user and can_operate(user,s.service))}
    if staff:result.update(person=person_item(s.person),resources=list(s.resources.values_list('pk',flat=True)),acceptance=s.acceptance)
    return result

def expiration():
    now=timezone.now()
    for sid in CalendarSession.objects.filter(status='held',expires_at__lte=now).values_list('pk',flat=True):
        with transaction.atomic():
            initial=CalendarSession.objects.get(pk=sid)
            School.objects.select_for_update().get(pk=initial.service.school_id)
            s=CalendarSession.objects.select_for_update().get(pk=sid)
            if s.status!='held' or s.expires_at>now:continue
            s.status='expired';s.revision+=1;s.save(update_fields=['status','revision'])
            audit(None,'expired',service=s.service,person=s.person,session=s,channel='system',reason='La propuesta venció; revisar otra opción.')

def lock_scope(person, service):
    if person.profile_id:PatientProfile.objects.select_for_update().get(pk=person.profile_id)
    School.objects.select_for_update().get(pk=service.school_id)
    return CalendarPerson.objects.select_for_update().get(pk=person.pk)

def schedule_available(resource, start, end):
    """Local weekly hours; closures override both regular and extra openings."""
    if ResourceException.objects.filter(resource=resource,available=False,starts__lt=end,ends__gt=start).exists():return False
    if ResourceException.objects.filter(resource=resource,available=True,starts__lte=start,ends__gte=end).exists():return True
    zone=ZoneInfo(resource.site.timezone);a=start.astimezone(zone);b=end.astimezone(zone)
    if a.date()!=b.date():return False
    return ResourceOpening.objects.filter(resource=resource,weekday=a.weekday(),starts__lte=a.time().replace(tzinfo=None),ends__gte=b.time().replace(tzinfo=None)).exists()

def validate_slot(service, person, site, ids, start, end, exclude=None, legacy=None, require_hours=True, lock=True):
    if start<=timezone.now() or end<=start:raise ValidationError('El horario debe ser futuro y tener duración positiva.')
    if end>timezone.now()+timedelta(days=366):raise ValidationError('El horizonte máximo es de doce meses.')
    resources=AgendaResource.objects.select_related('site').filter(pk__in=sorted(set(ids))).order_by('pk')
    resources=list(resources.select_for_update() if lock else resources)
    allowed=set(usable_resources(service).values_list('pk',flat=True))
    if not resources or len(resources)!=len(set(ids)) or any(r.pk not in allowed or r.site_id!=site for r in resources):raise ValidationError('Seleccione recursos activos del servicio y de la misma sede.')
    if require_hours and any(not schedule_available(r,start,end) for r in resources):raise ValidationError('El horario está fuera de disponibilidad o tiene un bloqueo.')
    new=active(CalendarSession.objects.filter(starts__lt=end,ends__gt=start)).exclude(pk=exclude)
    old=AppointmentProposal.objects.filter(starts__lt=end,ends__gt=start).filter(Q(status__in=['accepted','completed'])|Q(status='held',expires_at__gt=timezone.now())).exclude(pk=legacy)
    if new.filter(resources__in=resources).exists() or old.filter(resources__in=resources).exists():raise ValidationError('Un recurso ya está reservado en ese horario.')
    people=Q(person_id=person.pk)
    if person.profile_id:people|=Q(person__profile_id=person.profile_id)
    if new.filter(people).exists() or (person.profile_id and old.filter(request__patient_id=person.profile_id).exists()):raise ValidationError('La persona tiene otro horario reservado; no se muestran datos de otros servicios.')
    return resources

def legacy_extra_conflicts(service, profile, resources, start, end):
    # Called inside the existing agenda transaction/locks, preventing bypass via old APIs.
    for r in resources:
        if not schedule_available(r,start,end):raise ValidationError('Falta disponibilidad configurada o existe un bloqueo para ese horario.')
    rows=active(CalendarSession.objects.filter(starts__lt=end,ends__gt=start))
    if rows.filter(Q(resources__in=resources)|Q(person__profile=profile)).exists():raise ValidationError('El horario ya tiene una reserva.')

class PersonInput(StrictSerializer):
    school=serializers.IntegerField(min_value=1)
    first_name=serializers.CharField(max_length=150)
    last_name=serializers.CharField(max_length=150)
    phone=serializers.RegexField(r'^\+?[0-9 -]{7,24}$',required=False,allow_blank=True,default='')
    email=serializers.EmailField(required=False,allow_blank=True,default='')
    no_contact=serializers.BooleanField(default=False)
    client_key=serializers.UUIDField()
    def validate(self,v):
        if not v['phone'] and not v['email'] and not v['no_contact']:raise ValidationError('Indique contacto o marque Sin contacto disponible.')
        if v['phone'] or v['email']:v['no_contact']=False
        v['phone']=v['phone'].replace(' ','').replace('-','')
        if len(v['phone'])>20:raise ValidationError('Teléfono demasiado largo.')
        return v

class Acceptance(StrictSerializer):
    channel=serializers.ChoiceField(choices=['phone','in_person'])
    contact_at=serializers.DateTimeField()
    contact_person=serializers.CharField(max_length=150)
    representative=serializers.BooleanField(default=False)
    relationship=serializers.CharField(max_length=100,allow_blank=True,default='')
    authorization=serializers.CharField(max_length=500,allow_blank=True,default='')
    note=serializers.CharField(max_length=500)
    def validate(self,v):
        if v['contact_at']>timezone.now():raise ValidationError('La fecha de contacto no puede ser futura.')
        if v['representative'] and (not v['relationship'] or not v['authorization']):raise ValidationError('Registre relación y comprobación de autorización del representante.')
        return v

class Slot(StrictSerializer):
    starts=serializers.DateTimeField()
    ends=serializers.DateTimeField()

class AppointmentOrder(StrictSerializer):
    before=serializers.UUIDField(required=False)
    after=serializers.UUIDField(required=False)

class RepresentativeAcceptance(StrictSerializer):
    contact_person=serializers.CharField(max_length=150)
    relationship=serializers.CharField(max_length=100)
    authorization=serializers.CharField(max_length=500)


class BookingInput(StrictSerializer):
    service=serializers.IntegerField(min_value=1)
    person=serializers.IntegerField(min_value=1,required=False)
    request=serializers.UUIDField(required=False)
    followup=serializers.UUIDField(required=False)
    site=serializers.IntegerField(min_value=1)
    resources=serializers.ListField(child=serializers.IntegerField(min_value=1),min_length=1,max_length=20)
    slots=Slot(many=True,allow_empty=False)
    acceptance=Acceptance(required=False)
    patient_accepted=serializers.BooleanField(required=False)
    representative_acceptance=RepresentativeAcceptance(required=False)
    use_room_acceptance=serializers.BooleanField(required=False)
    origin=serializers.ChoiceField(choices=['phone','in_person','account'])
    instructions=serializers.CharField(max_length=2000,allow_blank=True,default='')
    client_key=serializers.UUIDField()
    preview=serializers.BooleanField(default=False)
    same_day_requested=serializers.BooleanField(required=False)
    clinical_order=AppointmentOrder(required=False)
    def validate(self,v):
        if len(v['slots'])>52:raise ValidationError('Máximo 52 sesiones por serie.')
        if sum(key in v for key in ('person','request','followup'))!=1:raise ValidationError('Seleccione persona, solicitud o seguimiento.')
        if sum(bool(v.get(key)) for key in ('acceptance','patient_accepted','representative_acceptance','use_room_acceptance'))>1:
            raise ValidationError('Seleccione una sola forma de aceptación.')
        if (v.get('patient_accepted') or v.get('representative_acceptance')) and v['origin'] not in ['phone','in_person']:
            raise ValidationError('Indique si la persona aceptó en sala o por teléfono.')
        if v.get('use_room_acceptance') and ('followup' not in v or len(v['slots'])!=1 or v['origin']!='in_person'):
            raise ValidationError('La aceptación en sala corresponde a un solo horario de seguimiento.')
        if 'followup' in v and len(v['slots'])!=1:
            raise ValidationError('El pendiente de sala corresponde a una sola sesión.')
        if 'acceptance' in v and v['origin']!=v['acceptance']['channel']:raise ValidationError('El canal debe coincidir con la aceptación.')
        return v

def parse(cls, request):
    v=cls(data=request.data);v.is_valid(raise_exception=True);return v.validated_data

def operation(actor,v,action):
    ensure_writable()
    # Serialize retry keys even when the first response was lost.
    get_user_model().objects.select_for_update().get(pk=actor.pk)
    digest=hashlib.sha256(json.dumps({'action':action,**v},sort_keys=True,cls=DjangoJSONEncoder).encode()).hexdigest()
    old=CalendarOperation.objects.filter(actor=actor,key=v['client_key']).first()
    if old:
        if old.digest!=digest:raise ValidationError('Clave utilizada para otra operación.')
        return digest,old.result
    return digest,None

def finish(actor,v,digest,result):
    result=json.loads(json.dumps(result,cls=DjangoJSONEncoder))
    CalendarOperation.objects.create(actor=actor,key=v['client_key'],digest=digest,result=result)
    return private(result,201)

def pending_followups():
    return CalendarFollowup.objects.filter(resolved_session__isnull=True, discarded_at__isnull=True)

def recorded_contact(channel, name, representative=None):
    details = {'channel': channel, 'contact_at': timezone.now(), 'contact_person': name,
               'note': 'Gestión registrada por agenda.'}
    if representative:
        details.update(representative, representative=True)
    return details

def change_contact(values, name):
    if values.get('direct_contact') or values.get('representative_contact'):
        return recorded_contact(values['channel'], name, values.get('representative_contact'))
    return values.get('acceptance', {})

def contact_required(values):
    if values['action']=='reschedule' and values['channel']=='account' and not values.get('confirm_change'):
        return False
    return values['action'] in ['accept','cancel','reschedule']
class People(APIView):
    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self,request):
        school=request.query_params.get('school');school_access(request.user,school,True)
        rows=CalendarPerson.objects.filter(school_id=school)
        def norm(value):return ''.join(c for c in unicodedata.normalize('NFD',value.casefold()) if not unicodedata.combining(c))
        words=norm(request.query_params.get('q','')).split()
        candidates=[p for p in rows if all(w in norm(f'{p.last_name} {p.first_name} {p.phone} {p.folio}') for w in words)]
        candidates.sort(key=lambda p:(norm(p.last_name),norm(p.first_name),p.pk))
        try:offset=max(0,int(request.query_params.get('offset','0')))
        except ValueError:raise ValidationError('Paginación inválida.')
        return private({'count':len(candidates),'results':[person_item(p) for p in candidates[offset:offset+30]]})
    @extend_schema(request=PersonInput,responses=OpenApiTypes.OBJECT)
    @transaction.atomic
    def post(self,request):
        v=parse(PersonInput,request);school_access(request.user,v['school'],True)
        digest,old=operation(request.user,v,'person')
        if old is not None:return private(old)
        p=CalendarPerson.objects.create(school_id=v['school'],created_by=request.user,**{k:v[k] for k in ['first_name','last_name','phone','email','no_contact']})
        audit(request.user,'person.created',person=p)
        return finish(request.user,v,digest,person_item(p))

class Bookings(APIView):
    @extend_schema(request=BookingInput,responses=OpenApiTypes.OBJECT)
    @transaction.atomic
    def post(self,request):
        v=parse(BookingInput,request)
        service=get_object_or_404(visible_services(request.user),pk=v['service'])
        if not can_operate(request.user,service):raise PermissionDenied('Requiere función vigente de atención y agenda.')
        issue=readiness(service)
        if issue:raise ValidationError(issue)
        digest,old=operation(request.user,v,'book')
        if old is not None:return private(old)
        source=None
        followup=None
        if 'request' in v:
            source=get_object_or_404(AppointmentRequest,public_id=v['request'],service=service,status__in=['pending','information'])
            profile=source.patient
            PatientProfile.objects.select_for_update().get(pk=profile.pk)
            person,_=CalendarPerson.objects.get_or_create(school_id=service.school_id,profile=profile,defaults={'first_name':profile.user.first_name,'last_name':profile.user.last_name,'phone':profile.phone,'email':profile.email_normalized,'created_by':request.user})
        elif 'followup' in v:
            followup=get_object_or_404(pending_followups().select_related('source__person'),public_id=v['followup'],source__service=service)
            person=followup.source.person
        else:person=get_object_or_404(CalendarPerson,pk=v['person'],school_id=service.school_id)
        person=lock_scope(person,service)
        if source:
            source=AppointmentRequest.objects.select_for_update().get(pk=source.pk)
            if source.status not in ['pending','information']:raise Conflict()
        if followup:
            followup=CalendarFollowup.objects.select_for_update().get(pk=followup.pk)
            if followup.resolved_session_id or followup.discarded_at:raise Conflict()
        acceptance=v.get('acceptance')
        if v.get('patient_accepted'):
            acceptance=recorded_contact(v['origin'],person_item(person)['name'])
            acceptance['note']='Aceptación expresa registrada por agenda.'
        if v.get('representative_acceptance'):
            acceptance=recorded_contact(v['origin'],person_item(person)['name'],v['representative_acceptance'])
            acceptance['note']='Aceptación expresa del representante registrada por agenda.'
        if v.get('use_room_acceptance'):
            slot=v['slots'][0]
            if not followup.agreed_at or followup.source.status not in ['confirmed','attended'] or v['site']!=followup.source.site_id or slot['starts']!=followup.starts or slot['ends']!=followup.starts+timedelta(minutes=followup.duration):
                raise ValidationError('El horario cambió. Solicite una nueva aceptación.')
            acceptance={'channel':'in_person','contact_at':followup.agreed_at,
                        'contact_person':person_item(person)['name'],'note':'Aceptación expresa registrada en sala.',
                        'recorded_by':followup.submitted_by_id}
        series=CalendarSeries.objects.create(service=service,person=person,created_by=request.user) if len(v['slots'])>1 else None
        result=[];conflicts=[]
        for index,slot in enumerate(v['slots']):
            try:
                resources=validate_slot(service,person,v['site'],v['resources'],slot['starts'],slot['ends'])
                from .clinical_coordination import coordination_guard
                coordination_guard(service,person,v['site'],slot['starts'],slot['ends'],v.get('same_day_requested',False),order=v.get('clinical_order'))
            except ValidationError as exc:
                conflicts.append({'index':index,'starts':slot['starts'],'reason':exc.detail});continue
            s=CalendarSession.objects.create(service=service,person=person,request=source,series=series,site_id=v['site'],**slot,
                status='confirmed' if acceptance else 'held',expires_at=None if acceptance else min(timezone.now()+timedelta(hours=service.agenda_hold_hours),slot['starts']),
                origin=v['origin'],acceptance=json.loads(json.dumps(acceptance or {},cls=DjangoJSONEncoder)),accepted_at=timezone.now() if acceptance else None,instructions=v['instructions'],created_by=request.user,clinical_same_day_requested=v.get('same_day_requested',False),clinical_order={key:str(value) for key,value in v.get('clinical_order',{}).items()})
            s.resources.set(resources);audit(request.user,'created',service=service,person=person,session=s,channel=v['origin'],details={'acceptance':s.acceptance,'status':s.status});result.append(session_item(s,request.user))
        if conflicts or v['preview']:
            transaction.set_rollback(True)
            return private({'preview':True,'conflicts':conflicts,'results':result},200 if v['preview'] else 409)
        if source:
            source.status='scheduled';source.etag+=1;source.first_response_at=source.first_response_at or timezone.now();source.save(update_fields=['status','etag','first_response_at'])
            legacy_event(source,request.user,'sessions_created',message='Solicitud trasladada a sesiones de agenda; consulta tus citas.',details={'sessions':[r['id'] for r in result]})
        if followup:
            followup.resolved_session=s
            followup.save(update_fields=['resolved_session'])
        return finish(request.user,v,digest,{'results':result})

class ChangeInput(StrictSerializer):
    client_key=serializers.UUIDField()
    revision=serializers.IntegerField(min_value=1)
    action=serializers.ChoiceField(choices=['accept','cancel','attended','absent','incident','decline','reschedule'])
    reason=serializers.CharField(max_length=2000,allow_blank=True,default='')
    acceptance=Acceptance(required=False)
    direct_contact=serializers.BooleanField(required=False)
    representative_contact=RepresentativeAcceptance(required=False)
    starts=serializers.DateTimeField(required=False)
    ends=serializers.DateTimeField(required=False)
    site=serializers.IntegerField(min_value=1,required=False)
    resources=serializers.ListField(child=serializers.IntegerField(min_value=1),min_length=1,max_length=20,required=False)
    channel=serializers.ChoiceField(choices=CHANNELS,default='account')
    sessions=serializers.ListField(child=serializers.DictField(),max_length=52,required=False)
    same_day_requested=serializers.BooleanField(required=False)
    clinical_order=AppointmentOrder(required=False)
    def validate(self,v):
        if sum(bool(v.get(key)) for key in ('acceptance','direct_contact','representative_contact'))>1:
            raise ValidationError('Seleccione una sola forma de contacto.')
        return v

def finalize_replacement(s,actor):
    if s.replaces_id:
        old=CalendarSession.objects.select_for_update().get(pk=s.replaces_id)
        if old.status!='confirmed' or old.starts<=timezone.now():raise ValidationError('La cita original ya no puede reprogramarse.')
        old.status='cancelled';old.revision+=1;old.save(update_fields=['status','revision'])
        from .clinical_workflow import carry_attendance
        carry_attendance(old,s,actor)
        audit(actor,'replaced',service=old.service,person=old.person,session=old,channel=s.origin,reason='Reprogramada con nueva aceptación.',details={'replacement':str(s.public_id)})
    if s.replaces_legacy_id:
        old=AppointmentProposal.objects.select_for_update().get(pk=s.replaces_legacy_id)
        row=AppointmentRequest.objects.select_for_update().get(pk=old.request_id)
        if old.status!='accepted' or row.status!='confirmed' or old.starts<=timezone.now():raise ValidationError('La cita original ya no puede reprogramarse.')
        old.status='cancelled';old.save(update_fields=['status']);row.status='cancelled';row.etag+=1;row.save(update_fields=['status','etag'])
        legacy_event(row,actor,'cancel',channel=s.origin,message='Reprogramada con aceptación expresa.',details={'replacement':str(s.public_id)})

def cancel_alternatives(s,actor):
    for other in CalendarSession.objects.select_for_update().filter(replaces=s,status='held'):
        other.status='cancelled';other.revision+=1;other.save(update_fields=['status','revision'])
        audit(actor,'cancelled',service=s.service,person=s.person,session=other,reason='La cita original dejó de estar disponible.')

def mutate(s,v,actor,staff):
    now=timezone.now();action=v['action'];before=s.status
    if s.revision!=v['revision']:raise Conflict()
    if staff and not can_operate(actor,s.service):raise PermissionDenied('Requiere función vigente de atención y agenda.')
    if not staff and action not in ['accept','cancel','decline']:raise PermissionDenied('Acción reservada al personal.')
    if action!='accept' and not v['reason']:raise ValidationError('Indique motivo.')
    contact=change_contact(v,person_item(s.person)['name'])
    if staff and contact_required(v):
        if v['channel'] not in ['phone','in_person']:raise ValidationError('Registre el canal telefónico o presencial.')
        if not contact or contact['channel']!=v['channel']:raise ValidationError('Registre quién solicitó o aceptó la gestión y el canal.')
    if not staff and (contact or v['channel']!='account'):raise ValidationError('El portal sólo puede registrar su propia aceptación.')
    if action=='accept':
        if s.status!='held' or s.expires_at<=now:raise ValidationError('La propuesta ya no está vigente.')
        if readiness(s.service):raise ValidationError('El servicio no está disponible.')
        validate_slot(s.service,s.person,s.site_id,list(s.resources.values_list('pk',flat=True)),s.starts,s.ends,exclude=s.pk,legacy=s.replaces_legacy_id,require_hours=True) if not s.replaces_id else validate_replacement(s)
        from .clinical_coordination import coordination_guard
        coordination_guard(s.service,s.person,s.site_id,s.starts,s.ends,s.clinical_same_day_requested,order=s.clinical_order,exclude=s.replaces_id,legacy=s.replaces_legacy_id,existing_since=s.created_at)
        finalize_replacement(s,actor)
        s.status='confirmed';s.expires_at=None;s.accepted_at=now
        s.acceptance=json.loads(json.dumps(contact if staff else {'channel':'account','user':actor.pk,'contact_at':now},cls=DjangoJSONEncoder))
    elif action in ['cancel','decline']:
        if s.status not in ['confirmed','held','review','expired'] or (s.status in ['confirmed','held'] and s.starts<=now):raise ValidationError('Registre una incidencia para citas ya iniciadas.')
        s.status='review' if action=='decline' else 'cancelled';cancel_alternatives(s,actor)
    elif action in ['attended','absent']:
        if s.status not in ['confirmed','attended','absent']:raise ValidationError('La cita no está confirmada.')
        if now<(s.starts if action=='attended' else s.ends):raise ValidationError('Aún no corresponde registrar asistencia o inasistencia.')
        s.status=action;cancel_alternatives(s,actor)
    elif action=='incident':
        pass
    elif action=='reschedule':
        if s.status not in ['confirmed','expired','review'] or (s.status=='confirmed' and s.starts<=now):raise ValidationError('Seleccione una cita futura o propuesta pendiente de nueva opción.')
        original=s if s.status=='confirmed' else (s.replaces if s.replaces_id and s.replaces.status=='confirmed' and s.replaces.starts>now else None)
        old_legacy=s.replaces_legacy if s.replaces_legacy_id and s.replaces_legacy.status=='accepted' and s.replaces_legacy.starts>now else None
        if not all(k in v for k in ['starts','ends','site','resources']):raise ValidationError('Indique nuevo horario, sede y recursos.')
        if active(CalendarSession.objects.filter(replaces=s,status='held')).exists():raise ValidationError('Resuelva primero la alternativa pendiente.')
        if readiness(s.service):raise ValidationError('El servicio no está disponible.')
        resources=validate_slot(s.service,s.person,v['site'],v['resources'],v['starts'],v['ends'],exclude=original.pk if original else s.pk,legacy=old_legacy.pk if old_legacy else None)
        from .clinical_coordination import coordination_guard
        order=v.get('clinical_order', s.clinical_order)
        coordination_guard(s.service,s.person,v['site'],v['starts'],v['ends'],v.get('same_day_requested',False),order=order,
            exclude=original.pk if original else s.pk,legacy=old_legacy.pk if old_legacy else None)
        # requested acceptance is explicitly separate from contact evidence for a proposed change
        confirmed=bool(contact.get('note')) and v.get('confirm_change',False)
        n=CalendarSession.objects.create(person=s.person,service=s.service,request=s.request,series=s.series,site_id=v['site'],starts=v['starts'],ends=v['ends'],status='confirmed' if confirmed else 'held',replaces=original,replaces_legacy=old_legacy,origin=v['channel'],created_by=actor,instructions=s.instructions,clinical_same_day_requested=v.get('same_day_requested',False),clinical_order={key:str(value) for key,value in order.items()},expires_at=None if confirmed else min(now+timedelta(hours=s.service.agenda_hold_hours),v['starts']),acceptance=json.loads(json.dumps(contact,cls=DjangoJSONEncoder)) if confirmed else {},accepted_at=now if confirmed else None)
        n.resources.set(resources)
        if confirmed:finalize_replacement(n,actor)
        if before in ['expired','review']:
            s.status='cancelled';s.revision+=1;s.save(update_fields=['status','revision'])
            audit(actor,'renewed',service=s.service,person=s.person,session=s,reason=v['reason'],details={'new_session':str(n.public_id)})
        audit(actor,'rescheduled' if confirmed else 'alternative_proposed',service=s.service,person=s.person,session=n,channel=v['channel'],reason=v['reason'],details={'previous':str(s.public_id)})
        return n
    s.revision+=1;s.save()
    if action in ['attended','absent']:
        from .clinical_workflow import attendance_changed
        attendance_changed(s,actor,before)
    audit(actor,action,service=s.service,person=s.person,session=s,channel=v['channel'],reason=v['reason'],details={'before':before,'after':s.status,'contact':json.loads(json.dumps(contact,cls=DjangoJSONEncoder))})
    return s

def validate_replacement(s):
    # Exclude both the candidate and the original, without releasing either.
    old=s.replaces
    if old.status!='confirmed':raise ValidationError('La cita original ya no está confirmada.')
    resources=list(AgendaResource.objects.select_for_update().select_related('site').filter(pk__in=s.resources.values('pk')).order_by('pk'))
    if any(r.pk not in set(usable_resources(s.service).values_list('pk',flat=True)) or r.site_id!=s.site_id or not schedule_available(r,s.starts,s.ends) for r in resources):raise ValidationError('Disponibilidad modificada.')
    others=active(CalendarSession.objects.filter(starts__lt=s.ends,ends__gt=s.starts)).exclude(pk__in=[s.pk,old.pk])
    person_q=Q(person=s.person)
    if s.person.profile_id:person_q|=Q(person__profile_id=s.person.profile_id)
    if others.filter(Q(resources__in=resources)|person_q).exists():raise ValidationError('El horario ya no está disponible.')
    legacy=AppointmentProposal.objects.filter(starts__lt=s.ends,ends__gt=s.starts).filter(Q(status__in=['accepted','completed'])|Q(status='held',expires_at__gt=timezone.now()))
    q=Q(resources__in=resources)
    if s.person.profile_id:q|=Q(request__patient_id=s.person.profile_id)
    if legacy.filter(q).exists():raise ValidationError('El horario ya no está disponible.')

class SessionChangeInput(ChangeInput):
    confirm_change=serializers.BooleanField(default=False)

class SessionAction(APIView):
    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self,request,public_id):
        expiration()
        s=get_object_or_404(CalendarSession,public_id=public_id,service__in=visible_services(request.user))
        series=CalendarSession.objects.filter(series_id=s.series_id,person=s.person,service=s.service).order_by('starts') if s.series_id else CalendarSession.objects.none()
        return private({'session':session_item(s,request.user),'events':[{'action':e.action,'channel':e.channel,'reason':e.reason,'created_at':e.created_at,'actor':person_name(e.actor) if e.actor else 'Sistema'} for e in s.events.select_related('actor').order_by('pk')],'series_sessions':[session_item(x,request.user) for x in series]})
    @extend_schema(request=SessionChangeInput,responses=OpenApiTypes.OBJECT)
    def post(self,request,public_id):
        expiration();v=parse(SessionChangeInput,request)
        initial=get_object_or_404(CalendarSession,public_id=public_id,service__in=visible_services(request.user))
        with transaction.atomic():
            digest,old=operation(request.user,v,'action:'+str(public_id))
            if old is not None:return private(old)
            lock_scope(initial.person,initial.service)
            targets=[{'id':str(public_id),'revision':v['revision']}]
            if v.get('sessions'):
                if not initial.series_id:raise ValidationError('La cita no pertenece a una serie.')
                targets=v['sessions']
                if not any(str(t.get('id'))==str(public_id) for t in targets):raise ValidationError('Incluya la sesión seleccionada.')
            if len({t.get('id') for t in targets})!=len(targets):raise ValidationError('Sesiones repetidas.')
            results=[]
            for target in sorted(targets,key=lambda t:str(t.get('id'))):
                s=get_object_or_404(CalendarSession.objects.select_for_update(),public_id=target.get('id'),person=initial.person,service=initial.service)
                if s.pk!=initial.pk and (s.series_id!=initial.series_id or s.starts<initial.starts):raise ValidationError('Seleccione sólo esta sesión o las siguientes de la misma serie.')
                values={**v,'revision':target.get('revision')}
                if v['action']=='reschedule' and s.pk!=initial.pk:
                    values['starts']=s.starts+(v['starts']-initial.starts);values['ends']=values['starts']+(v['ends']-v['starts'])
                results.append(session_item(mutate(s,values,request.user,True),request.user))
            return finish(request.user,v,digest,{'results':results})

class PatientCalendar(APIView):
    http_method_names=["get","options"]
    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self,request):
        profile=patient(request.user);expiration()
        rows=CalendarSession.objects.filter(person__profile=profile).select_related('person','service__school','site','series','replaces').order_by('-starts')
        try:offset=max(0,int(request.query_params.get('offset','0')))
        except ValueError:raise ValidationError('Paginación inválida.')
        return private({'count':rows.count(),'results':[session_item(s,staff=False) for s in rows[offset:offset+30]]})
    @extend_schema(request=SessionChangeInput,responses=OpenApiTypes.OBJECT)
    def post(self,request,public_id):
        profile=patient(request.user);expiration();v=parse(SessionChangeInput,request)
        initial=get_object_or_404(CalendarSession,public_id=public_id,person__profile=profile)
        with transaction.atomic():
            digest,old=operation(request.user,v,'patient-action:'+str(public_id))
            if old is not None:return private(old)
            lock_scope(initial.person,initial.service)
            s=CalendarSession.objects.select_for_update().get(pk=initial.pk)
            result=mutate(s,v,request.user,False)
            return finish(request.user,v,digest,session_item(result,staff=False))

class PatientCalendarAction(PatientCalendar):
    http_method_names=["post","options"]


def can_manage_hours(resource, managed_ids):
    service_ids = {service.pk for service in resource.services.all()}
    return bool(service_ids) and service_ids <= managed_ids


def require_hours_management(user, resources):
    managed_ids = set(managed_services(user).values_list('pk', flat=True))
    if any(not can_manage_hours(resource, managed_ids) for resource in resources):
        raise PermissionDenied('Los horarios del recurso requieren administración de todos sus servicios.')


class CalendarFeed(APIView):
    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self,request):
        expiration();services=visible_services(request.user);all_services=list(services)
        try:
            a=datetime.fromisoformat(request.query_params['start'].replace('Z','+00:00'));b=datetime.fromisoformat(request.query_params['end'].replace('Z','+00:00'))
            if not timezone.is_aware(a) or not timezone.is_aware(b) or b<=a or b-a>timedelta(days=93):raise ValueError()
        except (KeyError,ValueError):raise ValidationError('Seleccione un intervalo válido de hasta 93 días con zona horaria.')
        for key in ['service','site','resource']:
            if request.query_params.get(key) and not request.query_params[key].isdigit():raise ValidationError('Filtro inválido.')
        if request.query_params.get('service'):services=services.filter(pk=request.query_params['service'])
        ids=list(services.values_list('pk',flat=True))
        resources=AgendaResource.objects.filter(services__in=ids).distinct().select_related('site').prefetch_related('services')
        rows=CalendarSession.objects.filter(service_id__in=ids,starts__lt=b,ends__gt=a).select_related('person','service__school','site','series','replaces')
        old=AppointmentProposal.objects.filter(request__service_id__in=ids,starts__lt=b,ends__gt=a).select_related('request__patient__user','request__service','site')
        for field,lookup in [('site','site_id'),('resource','resources__pk')]:
            if request.query_params.get(field):rows=rows.filter(**{lookup:request.query_params[field]});old=old.filter(**{lookup:request.query_params[field]})
        if request.query_params.get('q'):
            for word in request.query_params['q'].split():
                rows=rows.filter(Q(person__first_name__icontains=word)|Q(person__last_name__icontains=word)|Q(person__folio__icontains=word))
                old=old.filter(Q(request__patient__user__first_name__icontains=word)|Q(request__patient__user__last_name__icontains=word)|Q(request__public_id__icontains=word))
        rows=rows.distinct();old=old.distinct();count=rows.count()+old.count()
        if count>2000:raise ValidationError('Demasiadas citas. Reduzca el intervalo o filtre por servicio/recurso; no se muestra una agenda incompleta.')
        result=[session_item(s,request.user) for s in rows]
        for p in old:
            result.append({'id':'legacy-'+str(p.pk),'legacy':True,'request':str(p.request.public_id),'title':person_name(p.request.patient.user),'service':p.request.service_id,'service_name':p.request.service.name,'site':p.site_id,'site_name':p.site.name,'timezone':p.site.timezone,'starts':p.starts,'ends':p.ends,'status':{'accepted':'confirmed','held':'held','completed':p.request.status}.get(p.status,p.status),'resources':list(p.resources.values_list('pk',flat=True)),'can_operate':can_operate(request.user,p.request.service),'revision':p.request.etag})
        pending=AppointmentRequest.objects.filter(service_id__in=ids,status__in=['pending','information']).select_related('patient__user','service').order_by('created_at')
        from django.conf import settings
        coordination_sites={}
        if settings.CLINICAL_ENABLED:
            from .clinical_coordination import coordinated
            for service_id,site_id in coordinated().filter(service__in=all_services).values_list('service_id','site_id'):
                coordination_sites.setdefault(service_id,[]).append(site_id)
        managed_ids = set(managed_services(request.user).values_list('pk', flat=True))
        managed_resources = {r.pk for r in resources if can_manage_hours(r, managed_ids)}
        openings = list(ResourceOpening.objects.filter(resource__in=resources).values('resource_id','weekday','starts','ends'))
        blocks = list(ResourceException.objects.filter(resource__in=resources, starts__lt=b, ends__gt=a)
                      .values('id', 'resource_id', 'starts', 'ends', 'available', 'reason'))
        for block in blocks:
            if block['resource_id'] not in managed_resources:
                del block['reason']
        return private({'results':result,'count':count,'pending_count':pending.count(),'pending':[{'id':str(r.public_id),'name':person_name(r.patient.user),'service':r.service_id,'status':r.status,'created_at':r.created_at} for r in pending[:100]],
            'services':[{'id':s.pk,'name':s.name,'school':s.school_id,'can_operate':can_operate(request.user,s),'can_configure':s.pk in managed_ids,'issue':readiness(s),'clinical_coordination_sites':coordination_sites.get(s.pk,[])} for s in all_services],
            'openings':openings,'blocks':blocks,
            'resources':[{'id':r.pk,'name':r.name,'site':r.site_id,'site_name':r.site.name,'timezone':r.site.timezone,'professional':r.professional_id,'kind':r.kind,'active':r.active,'services':[s.pk for s in r.services.all()],'can_manage_hours':r.pk in managed_resources,'configured':r.resourceopening_set.exists() or r.resourceexception_set.filter(available=True).exists()} for r in resources]})

class OpeningInput(StrictSerializer):
    weekday=serializers.IntegerField(min_value=0,max_value=6)
    starts=serializers.TimeField()
    ends=serializers.TimeField()
    def validate(self,v):
        if v['ends']<=v['starts']:raise ValidationError('El cierre debe ser posterior a la apertura; divida horarios que crucen medianoche.')
        return v
class ExceptionInput(Slot):
    available=serializers.BooleanField(default=False)
    reason=serializers.CharField(max_length=500)
    def validate(self,v):
        if v['ends']<=v['starts']:raise ValidationError('Intervalo inválido.')
        return v
class HoursInput(StrictSerializer):
    client_key=serializers.UUIDField()
    revision=serializers.IntegerField(min_value=1)
    openings=OpeningInput(many=True)
    exceptions=ExceptionInput(many=True)
    reason=serializers.CharField(max_length=500)
    def validate(self,v):
        if len(v['openings'])>28 or len(v['exceptions'])>200:raise ValidationError('Demasiados intervalos.')
        return v

class Hours(APIView):
    def resource(self,request,pk):
        r=get_object_or_404(AgendaResource,pk=pk)
        require_hours_management(request.user, [r])
        return r
    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self,request,pk):
        r=self.resource(request,pk)
        return private({'revision':r.etag,'openings':list(ResourceOpening.objects.filter(resource=r).values('weekday','starts','ends')),'exceptions':list(ResourceException.objects.filter(resource=r).values('starts','ends','available','reason'))})
    @extend_schema(request=HoursInput,responses=OpenApiTypes.OBJECT)
    @transaction.atomic
    def post(self,request,pk):
        r=self.resource(request,pk);v=parse(HoursInput,request)
        digest,old=operation(request.user,v,'hours:'+str(pk))
        if old is not None:return private(old)
        School.objects.select_for_update().get(pk=r.school_id);r=AgendaResource.objects.select_for_update().get(pk=r.pk)
        self.resource(request,pk)
        if r.etag!=v['revision']:raise Conflict()
        before={'openings':list(ResourceOpening.objects.filter(resource=r).values('weekday','starts','ends')),'exceptions':list(ResourceException.objects.filter(resource=r).values('starts','ends','available','reason'))}
        ResourceOpening.objects.filter(resource=r).delete();ResourceException.objects.filter(resource=r).delete()
        for x in v['openings']:ResourceOpening.objects.create(resource=r,**x)
        for x in v['exceptions']:ResourceException.objects.create(resource=r,created_by=request.user,**x)
        bookings=list(active(CalendarSession.objects.filter(resources=r,ends__gt=timezone.now())))+list(AppointmentProposal.objects.filter(resources=r,ends__gt=timezone.now()).filter(Q(status='accepted')|Q(status='held',expires_at__gt=timezone.now())))
        if any(not schedule_available(r,s.starts,s.ends) for s in bookings):raise ValidationError('El cambio afecta citas o propuestas vigentes. Resuélvalas antes de modificar la disponibilidad.')
        r.etag+=1;r.save(update_fields=['etag'])
        for service in r.services.all():audit(request.user,'hours.changed',service=service,reason=v['reason'],details={'resource':r.pk,'previous':json.loads(json.dumps(before,cls=DjangoJSONEncoder)),'openings':json.loads(json.dumps(v['openings'],cls=DjangoJSONEncoder)),'exceptions':json.loads(json.dumps(v['exceptions'],cls=DjangoJSONEncoder))})
        return finish(request.user,v,digest,{'revision':r.etag})


class BlockInput(Slot):
    resources = serializers.ListField(child=serializers.IntegerField(min_value=1), min_length=1, max_length=20)
    reason = serializers.CharField(max_length=500)
    client_key = serializers.UUIDField()

    def validate(self, values):
        if values['ends'] <= values['starts']:
            raise ValidationError('El fin debe ser posterior al inicio.')
        values['resources'] = sorted(set(values['resources']))
        return values


def audit_block(actor, action, block, resource):
    details = {'block': block.pk, 'resource': resource.pk,
               'starts': block.starts.isoformat(), 'ends': block.ends.isoformat()}
    for service in resource.services.all():
        audit(actor, action, service=service, reason=block.reason, details=details)


class CalendarBlocks(APIView):
    @extend_schema(request=BlockInput, responses={201: OpenApiTypes.OBJECT})
    @transaction.atomic
    def post(self, request):
        values = parse(BlockInput, request)
        resources = AgendaResource.objects.filter(pk__in=values['resources']).order_by('pk')
        initial = list(resources)
        if len(initial) != len(values['resources']):
            raise ValidationError('Seleccione recursos activos de una misma sede.')
        require_hours_management(request.user, initial)
        digest, previous = operation(request.user, values, 'blocks.create')
        if previous is not None:
            return private(previous)
        now = timezone.now()
        start, end = values['starts'], values['ends']
        if end <= now or end > now + timedelta(days=366):
            raise ValidationError('El bloqueo debe terminar dentro de los próximos doce meses.')

        list(School.objects.select_for_update().filter(pk__in={r.school_id for r in initial}).order_by('pk'))
        locked = list(resources.select_for_update())
        if len(locked) != len(initial) or len({r.site_id for r in locked}) != 1 or any(not r.active for r in locked):
            raise ValidationError('Seleccione recursos activos de una misma sede.')
        require_hours_management(request.user, locked)
        if ResourceException.objects.filter(resource__in=locked, available=False, starts__lt=end, ends__gt=start).exists():
            raise ValidationError('Ya hay un bloqueo en parte de este horario para alguno de los recursos.')
        conflicts = {'resources__in': locked, 'starts__lt': end, 'ends__gt': max(start, now)}
        modern = active(CalendarSession.objects.filter(**conflicts))
        legacy = AppointmentProposal.objects.filter(**conflicts).filter(
            Q(status='accepted') | Q(status='held', expires_at__gt=now))
        if modern.exists() or legacy.exists():
            raise ValidationError('El horario afecta una cita o propuesta vigente. Resuélvala antes de bloquearlo.')
        blocks = []
        for resource in locked:
            block = ResourceException.objects.create(
                resource=resource, starts=start, ends=end, reason=values['reason'], created_by=request.user)
            resource.etag += 1
            resource.save(update_fields=['etag'])
            audit_block(request.user, 'block.created', block, resource)
            blocks.append(block.pk)
        return finish(request.user, values, digest, {'blocks': blocks})


class CalendarBlockDetail(APIView):
    @extend_schema(responses={204: None})
    @transaction.atomic
    def delete(self, request, pk):
        ensure_writable()
        initial = get_object_or_404(ResourceException.objects.select_related('resource'), pk=pk, available=False)
        require_hours_management(request.user, [initial.resource])
        School.objects.select_for_update().get(pk=initial.resource.school_id)
        resource = AgendaResource.objects.select_for_update().get(pk=initial.resource_id)
        require_hours_management(request.user, [resource])
        block = get_object_or_404(ResourceException, pk=pk, resource=resource, available=False)
        audit_block(request.user, 'block.removed', block, resource)
        block.delete()
        resource.etag += 1
        resource.save(update_fields=['etag'])
        return private(None, 204)


class AvailabilityInput(StrictSerializer):
    service=serializers.IntegerField(min_value=1)
    person=serializers.IntegerField(min_value=1,required=False)
    request=serializers.UUIDField(required=False)
    followup=serializers.UUIDField(required=False)
    site=serializers.IntegerField(min_value=1)
    resources=serializers.ListField(child=serializers.IntegerField(min_value=1),min_length=1,max_length=20)
    starts=serializers.DateTimeField()
    duration=serializers.IntegerField(min_value=1,max_value=480)
    def validate(self,v):
        if sum(key in v for key in ('person','request','followup'))!=1:raise ValidationError('Seleccione persona, solicitud o seguimiento.')
        return v
class Availability(APIView):
    @extend_schema(request=AvailabilityInput,responses=OpenApiTypes.OBJECT)
    @transaction.atomic
    def post(self,request):
        v=parse(AvailabilityInput,request);s=get_object_or_404(visible_services(request.user),pk=v['service'])
        if not can_operate(request.user,s):raise PermissionDenied()
        if not set(v['resources']).issubset(usable_resources(s).filter(site_id=v['site']).values_list('pk',flat=True)):
            raise ValidationError('Seleccione recursos activos del servicio y de la misma sede.')
        if 'request' in v:
            source=get_object_or_404(AppointmentRequest,public_id=v['request'],service=s,status__in=['pending','information'])
            p=CalendarPerson.objects.filter(school_id=s.school_id,profile_id=source.patient_id).first()
            if p is None:p=CalendarPerson(school_id=s.school_id,profile_id=source.patient_id)
        elif 'followup' in v:
            p=get_object_or_404(pending_followups().select_related('source__person'),public_id=v['followup'],source__service=s).source.person
        else:p=get_object_or_404(CalendarPerson,pk=v['person'],school_id=s.school_id)
        candidates=[]
        minimum=timezone.now()+timedelta(minutes=1)
        start=v['starts']
        if start<minimum:
            site_zone=ZoneInfo(usable_resources(s).filter(site_id=v['site']).values_list('site__timezone',flat=True).first())
            initial=minimum.astimezone(site_zone)
            start=initial.replace(second=0,microsecond=0)+timedelta(minutes=15-initial.minute%15)
        for i in range(7*24*4):
            a=start+timedelta(minutes=15*i);b=a+timedelta(minutes=v['duration'])
            try:
                validate_slot(s,p,v['site'],v['resources'],a,b,lock=False)
                from .clinical_coordination import coordination_guard
                coordination_guard(s,p,v['site'],a,b,False)
            except ValidationError:continue
            candidates.append({'starts':a,'ends':b})
            if len(candidates)==8:break
        return private({'results':candidates})

class LinkInput(StrictSerializer):
    client_key=serializers.UUIDField()
    code=serializers.CharField(max_length=100)
    reason=serializers.CharField(max_length=500)
class LinkCode(APIView):
    @extend_schema(request=None,responses=OpenApiTypes.OBJECT)
    def post(self,request):
        profile=patient(request.user);code=secrets.token_urlsafe(18)
        CalendarLinkCode.objects.create(profile=profile,digest=hashlib.sha256(code.encode()).hexdigest(),expires_at=timezone.now()+timedelta(minutes=10))
        return private({'code':code,'expires_in_minutes':10})
class LinkPerson(APIView):
    @extend_schema(request=LinkInput,responses=OpenApiTypes.OBJECT)
    @transaction.atomic
    def post(self,request,pk):
        p=get_object_or_404(CalendarPerson,pk=pk);school_access(request.user,p.school_id,True);v=parse(LinkInput,request)
        digest,old=operation(request.user,v,'link:'+str(pk))
        if old is not None:return private(old)
        code=get_object_or_404(CalendarLinkCode,digest=hashlib.sha256(v['code'].encode()).hexdigest())
        PatientProfile.objects.select_for_update().get(pk=code.profile_id);School.objects.select_for_update().get(pk=p.school_id)
        code=CalendarLinkCode.objects.select_for_update().get(pk=code.pk);p=CalendarPerson.objects.select_for_update().get(pk=p.pk)
        if code.used_at or code.expires_at<=timezone.now() or p.profile_id:raise ValidationError('Código vencido/usado o ficha ya vinculada.')
        if CalendarPerson.objects.filter(school_id=p.school_id,profile=code.profile).exists():raise ValidationError('La cuenta ya tiene ficha en esta escuela; requiere revisión, no se fusiona automáticamente.')
        # Linking must not introduce undisclosed simultaneous appointments.
        for s in active(CalendarSession.objects.filter(person=p,ends__gt=timezone.now())):
            if active(CalendarSession.objects.filter(person__profile=code.profile,starts__lt=s.ends,ends__gt=s.starts)).exists() or AppointmentProposal.objects.filter(request__patient=code.profile,status='accepted',starts__lt=s.ends,ends__gt=s.starts).exists():raise ValidationError('Hay horarios incompatibles que deben revisarse antes de vincular.')
        p.profile=code.profile;p.revision+=1;p.save(update_fields=['profile','revision']);code.used_at=timezone.now();code.save(update_fields=['used_at'])
        audit(request.user,'person.linked',person=p,reason=v['reason'],details={'profile':code.profile_id})
        return finish(request.user,v,digest,person_item(p))

class LegacyCalendarAction(APIView):
    @extend_schema(request=SessionChangeInput,responses=OpenApiTypes.OBJECT)
    def post(self,request,pk):
        v=parse(SessionChangeInput,request);expiration()
        initial=get_object_or_404(AppointmentProposal,pk=pk,request__service__in=visible_services(request.user))
        expire_requests([initial.request_id])
        with transaction.atomic():
            digest,old=operation(request.user,v,'legacy:'+str(pk))
            if old is not None:return private(old)
            source=initial.request;service=source.service
            if not can_operate(request.user,service):raise PermissionDenied('Requiere responsable de agenda.')
            PatientProfile.objects.select_for_update().get(pk=source.patient_id);School.objects.select_for_update().get(pk=service.school_id)
            source=AppointmentRequest.objects.select_for_update().get(pk=source.pk);p=AppointmentProposal.objects.select_for_update().get(pk=pk)
            if source.etag!=v['revision']:raise Conflict()
            if not v['reason']:raise ValidationError('Indique motivo.')
            contact=change_contact(v,person_name(source.patient.user))
            if contact_required(v) and (not contact or v['channel'] not in ['phone','in_person'] or contact['channel']!=v['channel']):raise ValidationError('Registre el canal y la persona que solicitó la gestión.')
            if v['action']=='reschedule':
                if p.status!='accepted' or p.starts<=timezone.now():raise ValidationError('Sólo puede reprogramar una cita futura confirmada.')
                if active(CalendarSession.objects.filter(replaces_legacy=p,status='held')).exists():raise ValidationError('Ya existe una alternativa pendiente.')
                if not all(k in v for k in ['starts','ends','site','resources']):raise ValidationError('Indique nuevo horario, sede y recursos.')
                if readiness(service):raise ValidationError('Servicio no disponible.')
                person,_=CalendarPerson.objects.get_or_create(school_id=service.school_id,profile=source.patient,defaults={'first_name':source.patient.user.first_name,'last_name':source.patient.user.last_name,'email':source.patient.email_normalized,'phone':source.patient.phone,'created_by':request.user})
                resources=validate_slot(service,person,v['site'],v['resources'],v['starts'],v['ends'],legacy=p.pk)
                from .clinical_coordination import coordination_guard
                coordination_guard(service,person,v['site'],v['starts'],v['ends'],v.get('same_day_requested',False),
                    order=v.get('clinical_order'),legacy=p.pk)
                confirmed=v['confirm_change']
                s=CalendarSession.objects.create(person=person,service=service,request=source,site_id=v['site'],starts=v['starts'],ends=v['ends'],status='confirmed' if confirmed else 'held',replaces_legacy=p,origin=v['channel'],created_by=request.user,instructions=p.instructions,clinical_same_day_requested=v.get('same_day_requested',False),clinical_order={key:str(value) for key,value in v.get('clinical_order',{}).items()},expires_at=None if confirmed else min(timezone.now()+timedelta(hours=service.agenda_hold_hours),v['starts']),acceptance=json.loads(json.dumps(contact,cls=DjangoJSONEncoder)) if confirmed else {},accepted_at=timezone.now() if confirmed else None)
                s.resources.set(resources)
                if confirmed:finalize_replacement(s,request.user)
                audit(request.user,'rescheduled' if confirmed else 'alternative_proposed',service=service,person=person,session=s,channel=v['channel'],reason=v['reason'],details={'legacy':p.pk})
                result={'results':[session_item(s,request.user)]}
            elif v['action']=='incident':
                source.etag+=1;source.save(update_fields=['etag'])
                legacy_event(source,request.user,'incident',channel=v['channel'],message=v['reason'],details={'contact':json.loads(json.dumps(contact,cls=DjangoJSONEncoder))})
                result={'legacy':True,'recorded':True}
            else:
                from .agenda import perform,AgendaActionInput
                action='accept_phone' if v['action']=='accept' else v['action']
                if action not in ['accept_phone','cancel','attended','absent']:raise ValidationError('Acción no disponible.')
                payload={'action':action,'version':v['revision'],'client_key':v['client_key'],'message':v['reason']}
                if action=='accept_phone':payload.update(proposal=p.pk,contact_at=contact['contact_at'],contact_person=contact['contact_person'],contact_result='accepted',acceptance_note=contact['note'])
                val=AgendaActionInput(data=payload);val.is_valid(raise_exception=True)
                response=perform(request,source,True,payload=val.validated_data)
                # Preserve the actual channel rather than labeling in-person as phone/account.
                e=source.events.get(actor=request.user,client_key=v['client_key']);e.channel=v['channel'];e.details={**e.details,'contact':json.loads(json.dumps(contact,cls=DjangoJSONEncoder))}
                if action=='accept_phone' and v['channel']=='in_person':e.message='Cita confirmada en persona.'
                e.save(update_fields=['channel','details','message'])
                if action=='accept_phone':p.refresh_from_db();p.acceptance_channel=v['channel'];p.save(update_fields=['acceptance_channel'])
                result={'legacy':True,'recorded':True}
            return finish(request.user,v,digest,result)
