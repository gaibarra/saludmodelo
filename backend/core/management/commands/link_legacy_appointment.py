"""Explicit institutional review only; never infers acceptance or rewrites history."""
import json
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand,CommandError
from django.db import transaction
from core.models import Service,AppointmentRequest,AppointmentEvent,PatientProfile
from core.governance import managed_institutions
from core.agenda import OPEN
class Command(BaseCommand):
    help='Vincula una solicitud histórica a un servicio tras revisión institucional; simulación por defecto.'
    def add_arguments(self,p):
        p.add_argument('--request',required=True);p.add_argument('--service',type=int,required=True)
        p.add_argument('--actor',required=True);p.add_argument('--reason',required=True);p.add_argument('--apply',action='store_true')
    @transaction.atomic
    def handle(self,*args,**v):
        actor=get_user_model().objects.filter(username=v['actor'],is_active=True,is_superuser=True).first()
        if not actor:raise CommandError('Requiere operador institucional activo.')
        service=Service.objects.filter(pk=v['service'],school__isnull=False,archived_at__isnull=True).first()
        if not service or service.site.campus.institution_id not in managed_institutions(actor):raise CommandError('Servicio fuera del mandato institucional del operador.')
        if len(v['reason'].strip())<10:raise CommandError('Documente el fundamento de la vinculación.')
        initial=AppointmentRequest.objects.get(public_id=v['request'])
        PatientProfile.objects.select_for_update().get(pk=initial.patient_id)
        row=AppointmentRequest.objects.select_for_update().get(pk=initial.pk)
        if row.service_id:raise CommandError('La solicitud ya está vinculada; no se traslada entre escuelas.')
        if row.status in OPEN and AppointmentRequest.objects.filter(patient_id=row.patient_id,service=service,status__in=OPEN).exists():raise CommandError('Existe otra solicitud abierta; requiere resolver el conflicto primero.')
        if v['apply']:
            row.service=service;row.etag+=1;row.save(update_fields=['service','etag'])
            AppointmentEvent.objects.create(request=row,actor=actor,action='legacy_linked',internal_note=v['reason'],details={'service':service.pk})
        self.stdout.write(json.dumps({'request':str(row.public_id),'service':service.pk,'applied':v['apply'],'acceptance_inferred':False}))
