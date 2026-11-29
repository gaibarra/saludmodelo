from datetime import date

from django.core.management.base import BaseCommand, CommandError
from django.utils.timezone import localdate

from core.clinical_evaluation import summarize
from core.models import ClinicalPolicy


class Command(BaseCommand):
    help = 'Emit aggregate clinical pilot indicators by policy and date range.'

    def add_arguments(self, parser):
        parser.add_argument('policy', type=int)
        parser.add_argument('--from', dest='start', required=True, type=date.fromisoformat)
        parser.add_argument('--through', dest='end', required=True, type=date.fromisoformat)

    def handle(self,*args,**options):
        import json

        first,last=options['start'],options['end']
        if first > last or (last-first).days > 90 or last > localdate():
            raise CommandError('Indique un intervalo de hasta 91 días hasta la fecha actual.')
        policy = ClinicalPolicy.objects.filter(
            pk=options['policy'], service__school__code='salud', specialty__in=['physiotherapy','readaptation'],
        ).select_related('site','service').first()
        if not policy:
            raise CommandError('Seleccione una política clínica de Salud.')
        self.stdout.write(json.dumps(summarize(policy,first,last),ensure_ascii=False,indent=2))
