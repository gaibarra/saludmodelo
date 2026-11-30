"""Personal staff work, derived from current operational authorization, never classification."""
from datetime import datetime, time
from zoneinfo import ZoneInfo
from django.conf import settings
from django.db.models import Q
from django.utils import timezone
from rest_framework.response import Response
from rest_framework.exceptions import ValidationError, PermissionDenied
from rest_framework.permissions import IsAuthenticated
from drf_spectacular.utils import extend_schema
from drf_spectacular.types import OpenApiTypes
from .academic import AcademicView, placements, can_review, SUPERVISE
from .access import scopes, READ, REVIEW
from .governance import managed_institutions, managed_services, EDIT_HELP
from .school_access import managed_schools
from .person_names import person_name
from .models import (RoleAssignment, School, Service, AppointmentRequest, AcademicPractice,
                     Task, Decision, BaselineChange, Answer)
from . import agenda
from .coverage import covering
from .tracking.workflow import WORK, EDIT, today as service_today

from .health_academic import ROLES as HEALTH_ROLES, services as health_services, supervisor_services

ROLES={'director':'Dirección de servicio','coordinator':'Coordinación del plan',
       'manager':'Responsable de servicio','scheduler':'Responsable de atención y agenda',
       'contributor':'Colaborador','compliance':'Validador de cumplimiento o jurídico',
       'clinical':'Validador clínico','developer':'Desarrollador','technical':'Administrador técnico',
       'auditor':'Auditor de consulta',**HEALTH_ROLES}


def capabilities(user):
    from .cash import services as cash_services, shifts
    from .school_views import manageable
    from .consultations import CONSULT_ROLES
    inst=managed_institutions(user); schools=managed_schools(user)
    director=inst.exists() or schools.exists()
    read=scopes(user,READ)
    academic=director or health_services(user,'health_coordinator').exists() or health_services(user,'health_advisor').exists() or placements(user).filter(supervisor=user,revoked_at__isnull=True,
        service_id__in=supervisor_services(user)).exists()
    modules=[{'id':'pending','label':'Mis pendientes','href':'/personal?seccion=pendientes','mode':'operate'},
             {'id':'account','label':'Mi cuenta','href':'/seguridad','mode':'operate'}]
    def add(key,label,href,allowed,operate=False):
        if allowed:modules.insert(-1,{'id':key,'label':label,'href':href,'mode':'operate' if operate else 'read'})
    add('direction','Panel de Dirección','/personal',director,True)
    agenda_services=list(agenda.service_rows(user)) if settings.PATIENT_PORTAL_ENABLED else []
    add('agenda','Atención y agenda','/calendario',bool(agenda_services) or managed_services(user).exists(),any(agenda.can_operate(user,s) for s in agenda_services))
    if settings.PATIENT_PORTAL_ENABLED:
        from .calendar_followups import active_room_grants
        add('room_followup','Citas desde sala','/agenda-sala',active_room_grants(user).exists(),True)
    add('agenda_config','Configurar agenda',f'/agenda?school={schools.first()}',schools.exists(),True)
    if settings.CLINICAL_ENABLED:
        from .clinical_access import grants, patient_assignments
        add('clinical','Expediente clínico','/expediente',grants(user,{'professional','archive','reviewer','coordinator'}).exists() or patient_assignments(user).exists(),True)
    add('academic','Alumnos y prácticas','/academico',academic,director or health_services(user,'health_coordinator').exists() or placements(user).filter(supervisor=user,revoked_at__isnull=True,service_id__in=supervisor_services(user)).exists())
    add('assessment','Evaluación e informes','/academico/evaluaciones',academic,director or health_services(user,'health_advisor').exists() or placements(user).filter(supervisor=user,service_id__in=supervisor_services(user)).exists())
    add('schools','Mis escuelas','/escuelas',manageable(user).exists(),True)
    add('cash','Caja','/caja',cash_services(user).exists(),shifts(user).filter(responsible=user,state__in=['planned','open']).exists() or director)
    add('tracking','Tareas y seguimiento','/seguimiento',read.exists(),scopes(user,WORK|{'director'}).exists())
    add('plan','Plan y cuestionarios','/personal/plan',read.exists(),scopes(user,EDIT_HELP|REVIEW).exists())
    add('administration','Administración y cuestionarios','/administracion',managed_services(user).exists() or scopes(user,EDIT_HELP|REVIEW).exists(),True)
    add('consultations','Consultas','/consultas',scopes(user,CONSULT_ROLES).exists(),True)
    add('compliance','Cumplimiento','/cumplimiento',read.exists(),scopes(user,{'manager','compliance','clinical'}).exists())
    add('reports','Informes semanales','/reportes',read.exists(),scopes(user,{'manager','coordinator','director'}).exists())
    add('decisions','Decisiones','/decisiones',read.exists(),managed_services(user).exists() or scopes(user,WORK).exists())
    add('capacity','Capacidad y ausencias','/capacidad',inst.exists(),True)
    day=timezone.localdate()
    assignments=RoleAssignment.objects.filter(user=user,revoked_at__isnull=True,starts__lte=day,ends__gte=day,
        service__archived_at__isnull=True).select_related('service__school')
    functions=[]
    for a in assignments:
        if a.service_id not in scopes(user,{a.role}):continue
        if a.role=='scheduler' and not agenda.can_operate(user,a.service):continue
        if a.substitutes_id and not covering(user,a.service_id,a.substitutes.user_id,{a.role}):continue
        functions.append({'id':a.pk,'role':ROLES[a.role],'service':a.service_id,'service_name':a.service.name,
            'school':a.service.school_id,'school_name':a.service.school.name if a.service.school_id else '',
            'starts':a.starts,'ends':a.ends,'substitute':bool(a.substitutes_id)})
    return {'name':person_name(user),'director':director,'modules':modules,'functions':functions,
            'schools':list(School.objects.filter(Q(pk__in=schools)|Q(institution_id__in=inst)|Q(pk__in=[f['school'] for f in functions])).distinct().order_by('name').values('id','name'))}


def explicit_services(user,roles):
    """A school mandate alone is oversight, not a personal service assignment."""
    day=timezone.localdate()
    rows=RoleAssignment.objects.filter(user=user,role__in=roles,revoked_at__isnull=True,starts__lte=day,ends__gte=day)
    return set(rows.filter(service_id__in=scopes(user,roles)).values_list('service_id',flat=True))


def work_items(user):
    now=timezone.now();result=[]
    def add(key,kind,title,service,href,created=None,due=None,group='attention',action='Revisar',blocker=''):
        zone=ZoneInfo(service.site.timezone);day=timezone.localdate(now,zone)
        due_day=timezone.localdate(due,zone) if isinstance(due,datetime) else due
        priority=0 if due_day and due_day<day else 1 if due_day==day else 2
        order=created or now
        if not isinstance(order,datetime):order=timezone.make_aware(datetime.combine(order,time.min),zone)
        result.append({'id':key,'kind':kind,'title':title,'school':service.school_id,
            'school_name':service.school.name if service.school_id else 'Sin escuela asignada',
            'service':service.pk,'service_name':service.name,'href':href,'action':action,'group':group,
            'created_at':order,'date_label':'Inicio previsto' if kind=='task' else 'Registrado','due':due,'priority':priority,'blocker':blocker})
    if settings.PATIENT_PORTAL_ENABLED:
        services=[s for s in agenda.service_rows(user).select_related('school','site') if agenda.can_operate(user,s)]
        rows=AppointmentRequest.objects.filter(service__in=services)
        agenda.expire_requests(rows.values('pk'))
        rows=rows.filter(status__in=agenda.OPEN).select_related('service__school','service__site').prefetch_related('proposals','events')
        for row in rows:
            events=[e for e in row.events.all() if e.action in ['message','respond','reply']]
            last=max(events,key=lambda e:e.pk) if events else None
            reply=bool(last and last.action in ['message','respond'])
            proposals=list(row.proposals.all());p=max(proposals,key=lambda p:p.pk) if proposals else None
            href=f'/solicitudes-servicio?request={row.public_id}'
            group='attention';due=None;created=row.created_at
            if reply:title='Solicitud con mensaje por responder';created=last.created_at
            elif row.status=='pending':title='Solicitud por responder'
            elif row.status=='information':title='En espera de información del usuario';group='waiting'
            elif row.status=='proposed':title='En espera de aceptación del usuario';group='waiting';due=p.expires_at if p else None
            elif row.status=='confirmed':
                if not p:title='Cita histórica pendiente de revisión'
                elif p.starts<=now:title='Registrar asistencia' if p.ends>now else 'Registrar asistencia o inasistencia';due=p.ends
                elif timezone.localdate(p.starts,ZoneInfo(p.site.timezone))==timezone.localdate(now,ZoneInfo(p.site.timezone)):
                    title='Cita confirmada de hoy';group='today';due=p.starts
                else:continue
            else:continue
            add(f'appointment:{row.pk}','appointment',title,row.service,href,created,due,group,'Revisar solicitud',agenda.readiness(row.service))
    if settings.PATIENT_PORTAL_ENABLED:
        from .calendar_api import expiration
        from .calendar_followups import desk_followups
        from .models import CalendarSession
        expiration()
        for followup in desk_followups(user).select_related('source__service__school','source__service__site'):
            add(f'followup:{followup.pk}','appointment','Próxima cita sugerida en sala',followup.source.service,
                f'/calendario?seguimiento={followup.public_id}',followup.submitted_at,followup.starts,action='Revisar siguiente cita')
        for s in CalendarSession.objects.filter(service__in=services,status__in=['held','confirmed','expired','review']).select_related('service__school','service__site','site'):
            day=timezone.localdate(now,ZoneInfo(s.site.timezone))
            if s.status=='held':title='En espera de aceptación';group='waiting';due=s.expires_at
            elif s.status in ['expired','review']:title='Revisar otra opción de cita';group='attention';due=s.expires_at
            elif s.starts<=now:title='Registrar asistencia o inasistencia';group='attention';due=s.ends
            elif timezone.localdate(s.starts,ZoneInfo(s.site.timezone))==day:title='Cita confirmada de hoy';group='today';due=s.starts
            else:continue
            add(f'calendar:{s.pk}','appointment',title,s.service,f'/calendario?session={s.public_id}',s.created_at,due,group,'Revisar cita',agenda.readiness(s.service))
    ps=placements(user).filter(supervisor=user,revoked_at__isnull=True,cycle__closed_at__isnull=True)
    for practice in AcademicPractice.objects.filter(placement__in=ps,status='submitted').select_related('placement__student','placement__service__site','placement__service__school','placement__cycle'):
        if can_review(user,practice.placement):
            add(f'practice:{practice.pk}','practice','Práctica por revisar',practice.placement.service,
                '/academico',practice.created_at,action='Revisar prácticas')
    from .academic_assessment import latest_rubrics, evaluation_state
    for p in ps.select_related('student','service__school','service__site','cycle'):
        if not can_review(user,p):continue
        rubrics=latest_rubrics().filter(competency__cycle=p.cycle,competency__service=p.service,competency__program__in=['',p.student.program])
        pm={v.pk:v for v in p.practices.all()}
        pending=any(evaluation_state(r,p.evaluations.filter(competency=r.competency).order_by('-version').first(),pm) in ['not_evaluated','needs_review'] for r in rubrics if r.required)
        if pending:add(f'evaluation:{p.pk}','evaluation','Evaluación académica pendiente',p.service,'/academico/evaluaciones',p.created_at,action='Revisar evaluaciones')
    work=set(scopes(user,WORK|{'director'}));review=explicit_services(user,{'manager','director'})
    for t in Task.objects.filter(service_id__in=work,committed=True).exclude(state__in=['accepted','cancelled']).select_related('service__school','service__site'):
        mine=user.pk in {t.owner_id,t.substitute_id} or covering(user,t.service_id,t.owner_id)
        if t.starts>service_today(t.service):continue
        if t.state=='submitted':
            if mine or t.submitted_by_id==user.pk or t.service_id not in review:continue
            title='Entrega por revisar'
        elif mine:title='Tarea pendiente'
        else:continue
        add(f'task:{t.pk}','task',title+': '+t.title,t.service,'/seguimiento',t.starts,t.due,action='Revisar tarea')
    from .consultations import visible
    for c in visible(user).exclude(state='resolved').select_related('instance__service__school','instance__service__site'):
        if not ((c.assigned_to_id==user.pk and c.state=='open') or (c.opened_by_id==user.pk and c.state=='answered')):continue
        add(f'consultation:{c.pk}','consultation','Consulta pendiente',c.instance.service,'/consultas',c.created_at,c.due)
    read=set(scopes(user,READ));managed=set(managed_services(user).values_list('pk',flat=True)) & explicit_services(user,{'director'})
    for d in Decision.objects.filter(service_id__in=read & managed,state='pending').exclude(requested_by=user).select_related('service__school','service__site'):
        add(f'decision:{d.pk}','decision','Decisión por resolver: '+d.title,d.service,'/decisiones',d.created_at,d.due)
    for b in BaselineChange.objects.filter(task__service_id__in=read & managed,state='pending').exclude(requested_by=user).select_related('task__service__school','task__service__site'):
        add(f'baseline:{b.pk}','baseline','Cambio de tarea por revisar',b.task.service,'/seguimiento',b.created_at)
    for answer in Answer.objects.filter(instance__service_id__in=scopes(user,REVIEW),instance__published=True,state__in=['submitted','in_review']).select_related('instance__service__school','instance__service__site'):
        current=answer.revisions.filter(version=answer.version).first()
        if current and current.author_id!=user.pk and current.help_revision_id==answer.instance.published_help_id:
            add(f'answer:{answer.pk}','answer','Respuesta de cuestionario por revisar',answer.instance.service,'/personal/plan',current.created_at)
    from .cash import shifts
    for shift in shifts(user).filter(responsible=user,state__in=['planned','open'],starts__lte=now).select_related('service__school','service__site'):
        title='Turno de caja pendiente de apertura' if shift.state=='planned' else 'Turno de caja pendiente de cierre' if shift.ends<=now else 'Turno de caja abierto'
        add(f'cash:{shift.pk}','cash',title,shift.service,'/caja',shift.created_at,shift.starts if shift.state=='planned' else shift.ends,action='Revisar turno')
    return sorted(result,key=lambda r:(r['priority'],str(r['due']) if r['priority']<2 else '',r['created_at'],r['id']))


class StaffWorkspace(AcademicView):
    permission_classes=[IsAuthenticated]
    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self,request):
        if not request.user.is_active:raise PermissionDenied('Cuenta inactiva.')
        group=request.query_params.get('group','attention')
        if group not in ['attention','today','waiting']:raise ValidationError('Grupo inválido.')
        meta=capabilities(request.user)
        if request.query_params.get('context')=='1':return Response(meta)
        rows=work_items(request.user)
        counts={g:sum(r['group']==g for r in rows) for g in ['attention','today','waiting']}
        response=self.page(request,[r for r in rows if r['group']==group],lambda r:r)
        response.data.update(meta,counts=counts,group=group,updated_at=timezone.now())
        return response
