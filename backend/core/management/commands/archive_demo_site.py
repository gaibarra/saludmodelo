"""Retire a demonstration site without changing historical foreign keys."""
import json
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from core.models import Site, Service, AgendaResource, AppointmentProposal
from core.governance import record

class Command(BaseCommand):
    help='Retira una sede de demostración identificada explícitamente; inspección por defecto.'
    def add_arguments(self, parser):
        parser.add_argument('--site',type=int,required=True)
        parser.add_argument('--expected-name',required=True)
        parser.add_argument('--actor',required=True)
        parser.add_argument('--apply',action='store_true')
    @transaction.atomic
    def handle(self,*args,**options):
        site=Site.objects.select_for_update().select_related('campus').get(pk=options['site'])
        if site.name!=options['expected_name'] or not any(x in site.name.casefold() for x in ['demo','demostración']):
            raise CommandError('El ID y nombre deben identificar exactamente una sede de demostración.')
        actor=get_user_model().objects.filter(username=options['actor'],is_active=True,is_superuser=True).first()
        if actor is None:raise CommandError('Requiere operador institucional activo autorizado.')
        if Service.objects.filter(site=site,archived_at__isnull=True).exists() or AgendaResource.objects.filter(site=site,active=True).exists():
            raise CommandError('La sede tiene servicios o recursos activos; revise sus relaciones antes de retirarla.')
        if AppointmentProposal.objects.filter(site=site,status__in=['held','accepted']).exists():
            raise CommandError('La sede conserva propuestas o citas vigentes.')
        relations={r.get_accessor_name():r.related_model.objects.filter(**{r.field.name:site}).count() for r in Site._meta.related_objects}
        result={'site':site.pk,'name':site.name,'relations_preserved':relations,'apply':options['apply'],'already_archived':bool(site.archived_at)}
        if options['apply'] and not site.archived_at:
            site.archived_at=timezone.now();site.save(update_fields=['archived_at'])
            record(actor,site.campus.institution_id,'site.archived',site.pk,'Retiro de sede de demostración solicitado por el usuario; identificadores y relaciones históricas conservados.')
        self.stdout.write(json.dumps(result,ensure_ascii=False))
