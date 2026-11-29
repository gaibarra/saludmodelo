import json
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from core.agenda import readiness, usable_resources
from core.clinical_access import allows_feature, grants, validate_policy
from core.clinical_storage import StorageError, cipher
from core.models import ClinicalGrant, ClinicalPolicy, MFADevice, ResourceOpening


class Command(BaseCommand):
    help = 'Verify readiness of a real-case clinical policy without writes or patient data.'

    def add_arguments(self, parser):
        parser.add_argument('policy', type=int)

    def handle(self,*args,**options):
        policy = ClinicalPolicy.objects.filter(
            pk=options['policy'],service__school__code='salud',
        ).select_related('establishment','site__campus','service__school').first()
        if not policy or policy.specialty == 'coordination':
            raise CommandError('Seleccione una política clínica de Salud.')
        failures = []
        if not settings.CLINICAL_ENABLED or not settings.CLINICAL_REAL_CASES_ENABLED:
            failures.append('Activación del entorno para casos reales pendiente.')
        try:
            validate_policy(policy)
        except ValidationError as error:
            failures.extend(str(item) for item in error.detail)
        if policy.rules.get('signature') != 'paper_original':
            failures.append('Seleccione el procedimiento institucional de original firmado.')
        school_id=policy.service.school_id
        if (policy.establishment.school_id!=school_id or policy.site.campus.institution_id!=policy.service.school.institution_id
                or policy.service.archived_at or policy.site.archived_at):
            failures.append('Revise establecimiento, sede y alcance escolar.')
        agenda_issue=readiness(policy.service)
        if agenda_issue:
            failures.append(agenda_issue)
        if settings.AGENDA_READ_ONLY:
            failures.append('La agenda está en modo de sólo lectura.')
        if policy.rules.get('signature') == 'paper_original':
            mobile = allows_feature(policy,'mobile_capture')
            archive = allows_feature(policy,'paper_import')
            if mobile or archive:
                try:
                    cipher()
                except StorageError:
                    failures.append('Configure la clave de almacenamiento clínico de los adjuntos.')
                if not settings.DOCUMENT_SIGNATURES or not Path(settings.DOCUMENT_SIGNATURES).is_dir():
                    failures.append('Configure la fuente privada de firmas del escáner.')
            if mobile:
                if not settings.CLINICAL_DEVICE_PROOF_KEY or not settings.CLINICAL_DEVICE_GATEWAY_KEY:
                    failures.append('Configure la pasarela de celulares gestionados.')
                if not Path('/usr/bin/ffprobe').is_file():
                    failures.append('Falta el inspector de video del worker.')

        openings=ResourceOpening.objects.filter(
            resource__in=usable_resources(policy.service).filter(site=policy.site),
        ).exists()
        if not openings:
            failures.append('Falta un recurso de agenda con horario configurado para esta sede.')
        today=timezone.localdate()
        users = ClinicalGrant.objects.filter(policy=policy,role='professional',starts__lte=today,ends__gte=today,
            revoked_at__isnull=True,user__is_active=True).select_related('user')
        professionals={row.user_id for row in users if grants(row.user,{'professional'}).filter(pk=row.pk).exists()}
        if not MFADevice.objects.filter(user_id__in=professionals,enabled=True,recovery_required=False).exists():
            failures.append('Falta un profesional con asignación vigente y MFA habilitado.')
        self.stdout.write(json.dumps({
            'service':policy.service.name,'site':policy.site.name,'policy':policy.version,
            'ready':not failures,'pending':failures,
        },ensure_ascii=False,indent=2))
        if failures:
            raise CommandError('Piloto real pendiente de las verificaciones indicadas.')
