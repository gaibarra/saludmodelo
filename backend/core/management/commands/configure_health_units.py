"""Official names supplied by School of Health, 2026-11-09; dry-run by default."""
import json
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.contrib.auth import get_user_model
from core.models import School, Campus, Site, Service, InstitutionalService
from core.school_access import require_owner
from core.governance import record

PHYSIO='Unidad de atención en Fisioterapia y Rehabilitación'
COMMUNITY='Unidad de Servicios Comunitarios'
EXTERNAL=[('Unidad de atención, enseñanza e investigación Hospital Corea-México'),
          ('Unidad de Atención, enseñanza e investigación HRAE · Hospital Regional de Alta Especialidad')]
class Command(BaseCommand):
    help='Prepara nombres oficiales y ámbitos externos de Salud sin asignaciones ni habilitación de solicitudes.'
    def add_arguments(self,p):
        p.add_argument('--school',type=int,required=True)
        p.add_argument('--campus',type=int,required=True,help='Agrupación administrativa propietaria; no declara ubicación física del hospital.')
        p.add_argument('--actor',required=True)
        p.add_argument('--apply',action='store_true')
    @transaction.atomic
    def handle(self,*args,**o):
        school=School.objects.select_for_update().get(pk=o['school'],code='salud')
        actor=get_user_model().objects.get(username=o['actor'],is_active=True)
        require_owner(actor,school.institution_id,school.pk)
        campus=Campus.objects.get(pk=o['campus'],institution_id=school.institution_id)
        changes=[]
        for code,name in [('modelo-clinica-fisioterapia',PHYSIO),('modelo-usc-casita','Psicología · '+COMMUNITY),('modelo-atencion-comunitaria-casita','Atención Comunitaria · '+COMMUNITY)]:
            row=InstitutionalService.objects.select_for_update().select_related('service__site').filter(code=code,service__school=school).first()
            if not row:raise CommandError('Falta ficha inequívoca: '+code)
            service=Service.objects.select_for_update().get(pk=row.service_id)
            before={'service_name':service.name,'public_name':row.public_name}
            if service.name!=name or row.public_name!=name:
                service.name=name;service.etag+=1;service.save(update_fields=['name','etag'])
                row.public_name=name
                row.notes=(row.notes+'\nDenominación actualizada por instrucción de la Escuela de Salud, 09/11/2026.').strip()
                row.save(update_fields=['public_name','notes'])
                changes.append({'id':service.pk,'before':before,'name':name})
            if code=='modelo-usc-casita':community=service.site
        if community.name not in ('La Casita',COMMUNITY):raise CommandError('La sede comunitaria fue personalizada; revisar antes de cambiarla.')
        if Service.objects.filter(site=community).exclude(school=school).exists():raise CommandError('Sede compartida con otra escuela: requiere revisión específica.')
        if community.name!=COMMUNITY:
            changes.append({'site':community.pk,'before':community.name,'name':COMMUNITY})
            community.name=COMMUNITY;community.save(update_fields=['name'])
        for name,site,kind in [('Nutrición · '+COMMUNITY,community,'service')]+[(n,None,'academic') for n in EXTERNAL]:
            rows=Service.objects.filter(school=school,name=name)
            if rows.count()>1:raise CommandError('Nombre duplicado; resolver antes de aplicar: '+name)
            if rows.exists():continue
            if site is None:site,_=Site.objects.get_or_create(campus=campus,name=name)
            if kind=='service' and Service.objects.filter(public_slug='nutricion').exists():raise CommandError('El identificador público nutricion está ocupado; revisar sin duplicar.')
            service=Service.objects.create(name=name,site=site,school=school,kind=kind,confirmed=False,public_slug='nutricion' if kind=='service' else None)
            changes.append({'created':service.pk,'name':name,'confirmed':False,'kind':kind})
        if changes:
            record(actor,school.institution_id,'school.health.units.updated',school.pk,json.dumps(changes,ensure_ascii=False))
        self.stdout.write(json.dumps({'apply':o['apply'],'changes':changes,'assignments_created':0},ensure_ascii=False))
        if not o['apply']:transaction.set_rollback(True)
