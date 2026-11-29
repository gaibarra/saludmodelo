from datetime import timedelta
from shutil import rmtree

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from core.clinical_access import audit
from core.clinical_storage import attachment_dir, inspect
from core.models import ClinicalFile


class Command(BaseCommand):
    help = 'Inspect quarantined private clinical files and expire incomplete uploads.'

    def add_arguments(self, parser):
        parser.add_argument('--limit', type=int, default=10)

    def handle(self, *args, **options):
        remaining = max(1, min(options['limit'], 50))
        now = timezone.now()
        expired = now - timedelta(days=1)
        for _ in range(remaining):
            with transaction.atomic():
                file = ClinicalFile.objects.select_for_update(skip_locked=True).filter(
                    status='uploading', updated_at__lt=expired).order_by('updated_at').first()
                if not file:
                    break
                rmtree(attachment_dir(file), ignore_errors=True)
                file.status = 'expired'
                file.save(update_fields=['status','updated_at'])
                audit(file.episode, None, 'file.expired', file.public_id)
        for _ in range(remaining):
            with transaction.atomic():
                file = ClinicalFile.objects.select_for_update(skip_locked=True).filter(
                    status='quarantine', updated_at__lt=now).order_by('updated_at').first()
                if not file:
                    break
                report = inspect(file)
                file.status = report['status']
                file.format = report.get('format', '')
                file.pages = report.get('pages')
                file.review_message = report.get('reason', '')
                file.save(update_fields=['status','format','pages','review_message','updated_at'])
                if file.status != 'quarantine':
                    audit(file.episode, None, f'file.{file.status}', file.public_id)
