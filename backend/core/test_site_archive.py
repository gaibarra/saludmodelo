import io
from django.core.management import call_command, CommandError
from django.test import TestCase, override_settings
from django.utils import timezone
from . import test_schools
from .models import Site, Service, GovernanceEvent

@override_settings(MFA_REQUIRE_PRIVILEGED=False)
class SiteArchiveTests(TestCase):
    setUp=test_schools.SchoolTests.setUp
    client_for=test_schools.SchoolTests.client_for
    def prepare(self):
        self.approver.is_superuser=True;self.approver.save()
        self.site=Site.objects.create(campus=self.dental.site.campus,name='Sede de demostración')
        self.old=Service.objects.create(site=self.site,school=self.dent,name='Odontología · DEMO',archived_at=timezone.now())
    def archive(self,apply=True):
        call_command('archive_demo_site',site=self.site.pk,expected_name=self.site.name,actor=self.approver.username,apply=apply,stdout=io.StringIO())
    def test_preserves_history_and_idempotency(self):
        self.prepare();services=list(Service.objects.order_by('pk').values())
        self.archive(False);self.site.refresh_from_db();self.assertIsNone(self.site.archived_at)
        self.archive();self.site.refresh_from_db();self.assertIsNotNone(self.site.archived_at)
        self.archive();self.assertEqual(GovernanceEvent.objects.filter(action='site.archived').count(),1)
        self.assertEqual(services,list(Service.objects.order_by('pk').values()))
    def test_hidden_and_cannot_create_service_at_archived_site(self):
        self.prepare();self.archive();c=self.client_for(self.director)
        data=c.get(f'/api/v1/schools/{self.dent.pk}/management/').data
        self.assertNotIn(self.site.pk,[s['id'] for s in data['sites']])
        self.assertIn(self.dental.site_id,[s['id'] for s in data['sites']])
        response=c.post(f'/api/v1/schools/{self.dent.pk}/services/',{'name':'Invalid','site':self.site.pk},format='json')
        self.assertEqual(response.status_code,404)
    def test_real_site_cannot_be_retired(self):
        self.prepare();self.site.name='La Casita';self.site.save()
        with self.assertRaises(CommandError):self.archive()
    def test_active_service_blocks_retirement(self):
        self.prepare();self.old.archived_at=None;self.old.save()
        with self.assertRaises(CommandError):self.archive()
    def test_actor_must_be_authorized(self):
        self.prepare();self.approver.is_superuser=False;self.approver.save()
        with self.assertRaises(CommandError):self.archive()
