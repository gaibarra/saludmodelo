"""Install explicitly approved clinical policy, access or device records."""
import json
from datetime import date
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.exceptions import ObjectDoesNotExist
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from core.clinical_access import validate_policy
from core.models import ClinicalDevice, ClinicalEstablishment, ClinicalGrant, ClinicalPolicy, School, SchoolMember, Service, Site


class Command(BaseCommand):
    help = 'Validate an approved clinical configuration. Use --apply to write it.'

    def add_arguments(self, parser):
        parser.add_argument('file', type=Path)
        parser.add_argument('--apply', action='store_true')

    def member(self, school, username):
        user = get_user_model().objects.get(username=username, is_active=True)
        if not SchoolMember.objects.filter(school=school, user=user).exists():
            raise CommandError('El operador y los nombrados requieren pertenencia a la Escuela de Salud.')
        return user

    @transaction.atomic
    def handle(self, *args, **options):
        try:
            data = json.loads(options['file'].read_text())
            school = School.objects.select_for_update().get(pk=data['school'], code='salud')
            approver = self.member(school, data['approved_by'])
            for item in data.get('policies', []):
                self.policy(school, approver, item)
            for item in data.get('devices', []):
                self.device(school, approver, item)
        except CommandError:
            raise
        except (KeyError, TypeError, ValueError, OSError, LookupError, ObjectDoesNotExist, ValidationError) as error:
            raise CommandError('Configuración clínica inválida.') from error
        if not options['apply']:
            transaction.set_rollback(True)
        self.stdout.write('Configuración aplicada.' if options['apply'] else 'Configuración verificada y revertida.')

    def policy(self, school, approver, item):
        service = Service.objects.get(pk=item['service'], school=school, archived_at__isnull=True)
        site = Site.objects.get(pk=item['site'], campus__institution=school.institution, archived_at__isnull=True)
        specialty = item['specialty']
        if specialty not in {'physiotherapy','readaptation','coordination'}:
            raise CommandError('Tipo de servicio clínico inválido.')
        if specialty != 'coordination':
            expected = {'physiotherapy': ('fisioterapia','modelo-clinica-fisioterapia'),
                'readaptation': ('ciencias-del-deporte','modelo-readaptacion-deportiva')}[specialty]
            actual_code = getattr(getattr(service,'institutional_information',None),'code',None)
            if service.public_slug != expected[0] and actual_code != expected[1]:
                raise CommandError('Seleccione el servicio confirmado para la especialidad.')
        establishment, _ = ClinicalEstablishment.objects.get_or_create(school=school, code=item['establishment']['code'],
            defaults={'name': item['establishment']['name'], 'address': item['establishment']['address']})
        defaults = {'establishment': establishment, 'specialty': specialty, 'documents':item.get('documents',{}),
            'rules':item.get('rules',{}), 'coordination':item.get('coordination',False)}
        policy, _ = ClinicalPolicy.objects.get_or_create(service=service, site=site, version=item['version'],
            defaults={**defaults,'approved_by':approver,'approved_at':timezone.now()})
        if any(getattr(policy,key) != value for key,value in defaults.items()):
            raise CommandError('La política existente es inmutable. Registre una versión nueva.')
        if item.get('enabled',False):
            if not service.confirmed:
                raise CommandError('Confirme institucionalmente el servicio antes de habilitar su política clínica.')
            conflicting = ClinicalPolicy.objects.filter(service=service, site=site, enabled=True).exclude(pk=policy.pk)
            if conflicting.exists():
                raise CommandError('Deshabilite expresamente la versión vigente antes de activar otra.')
            policy.enabled = True
            validate_policy(policy, clinical=specialty != 'coordination')
            policy.save(update_fields=['enabled'])
        elif 'enabled' in item:
            policy.enabled = False
            policy.save(update_fields=['enabled'])
        for row in item.get('grants', []):
            user = self.member(school,row['user'])
            role = row['role']
            starts, ends = date.fromisoformat(row['starts']), date.fromisoformat(row['ends'])
            if user == approver or starts > ends or role not in dict(ClinicalGrant._meta.get_field('role').choices):
                raise CommandError('Nombramiento clínico inválido.')
            grant = ClinicalGrant.objects.filter(policy=policy,user=user,role=role,starts=starts,ends=ends,revoked_at__isnull=True).first()
            if row.get('revoke'):
                if grant:
                    grant.revoked_at = timezone.now()
                    grant.save(update_fields=['revoked_at'])
            elif not grant:
                ClinicalGrant.objects.create(policy=policy,user=user,role=role,starts=starts,ends=ends,approved_by=approver)

    def device(self, school, approver, item):
        user = self.member(school,item['user'])
        if user == approver or item['platform'] not in {'ios','android'} or item['ownership'] not in {'institutional','personal'}:
            raise CommandError('Inscripción de dispositivo inválida.')
        existing = ClinicalDevice.objects.filter(school=school,external_id=item['external_id']).first()
        if existing:
            if existing.user != user or existing.platform != item['platform'] or existing.ownership != item['ownership']:
                raise CommandError('La inscripción corresponde a otro dispositivo o usuario.')
            if item.get('revoke') and not existing.revoked_at:
                existing.revoked_at = timezone.now()
                existing.save(update_fields=['revoked_at'])
        elif not item.get('revoke'):
            existing = ClinicalDevice.objects.create(school=school,user=user,external_id=item['external_id'],
                platform=item['platform'],ownership=item['ownership'],approved_by=approver)
        if existing:
            self.stdout.write(f'Inscripción: {existing.public_id}')
