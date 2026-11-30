from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError

from core.patient_password_reset import process_mail, recovery_enabled


class Command(BaseCommand):
    help = 'Procesa un lote acotado de correos del portal y emite solo conteos.'

    def handle(self, *args, **options):
        if not recovery_enabled():
            raise CommandError('La recuperación del portal requiere habilitación, clave y URLs HTTPS.')
        try:
            counts = process_mail()
        except ValidationError as error:
            raise CommandError('Revise la configuración SMTP institucional.') from error
        self.stdout.write(' '.join(f'{state}={count}' for state, count in counts.items()))
