"""Grant or revoke the room's limited follow-up permission in a specified service and site."""
from datetime import date

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from core.agenda import usable_resources
from core.governance import managed_services
from core.models import CalendarRoomGrant, School, SchoolMember, Service


class Command(BaseCommand):
    help = 'Prepare or apply a named, site-scoped room follow-up permission.'

    def add_arguments(self, parser):
        parser.add_argument('mode', choices=['grant', 'revoke'])
        parser.add_argument('--user', required=True)
        parser.add_argument('--actor', required=True)
        parser.add_argument('--service', required=True, type=int)
        parser.add_argument('--site', required=True, type=int)
        parser.add_argument('--starts', type=date.fromisoformat)
        parser.add_argument('--ends', type=date.fromisoformat)
        parser.add_argument('--apply', action='store_true')

    @transaction.atomic
    def handle(self, mode, user, actor, service, site, starts, ends, apply, **kwargs):
        users = get_user_model().objects.filter(is_active=True)
        target = users.filter(username=user).first()
        approver = users.filter(username=actor).first()
        service = Service.objects.filter(pk=service, archived_at__isnull=True, school__isnull=False).first()
        if not (target and approver and service) or target.pk == approver.pk:
            raise CommandError('Indique persona, autorizador distinto y servicio disponibles.')
        if not (approver.is_superuser or managed_services(approver).filter(pk=service.pk).exists()):
            raise CommandError('El autorizador requiere atribución vigente sobre el servicio.')
        if mode == 'grant' and (
            not starts or not ends or ends < starts
            or not SchoolMember.objects.filter(user=target, school_id=service.school_id).exists()
            or not usable_resources(service).filter(site_id=site, site__campus__institution_id=service.school.institution_id).exists()
        ):
            raise CommandError('Verifique vigencia, membresía y recursos activos de la sede.')

        if not apply:
            self.stdout.write('Configuración verificada. Use --apply con la autorización correspondiente.')
            return
        School.objects.select_for_update().get(pk=service.school_id)
        active = CalendarRoomGrant.objects.filter(user=target, service=service, site_id=site, revoked_at__isnull=True)
        if mode == 'revoke':
            changed = active.update(revoked_at=timezone.now())
        else:
            _, changed = active.get_or_create(starts=starts, ends=ends, defaults={'approved_by': approver})
        self.stdout.write(f'Registros afectados: {int(changed)}')
