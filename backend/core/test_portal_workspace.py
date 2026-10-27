import uuid
from datetime import timedelta
from concurrent.futures import ThreadPoolExecutor
from django.contrib.auth import get_user_model
from django.db import connections
from django.test import TestCase,TransactionTestCase,override_settings
from django.utils import timezone
from rest_framework.test import APIClient
from .test_agenda import AgendaFixture
from .models import AppointmentProposal,AppointmentRequest,AppointmentEvent,SecurityEvent,PatientProfile,Site,RoleAssignment

@override_settings(PATIENT_PORTAL_ENABLED=True,MFA_REQUIRE_PRIVILEGED=False)
class PortalWorkspaceTests(AgendaFixture,TestCase):
    def test_summary_and_detail_are_private_and_backward_compatible(self):
        own=self.create();other=self.create(user=self.other,service=self.foreign_service)
        c=self.client_as(self.person)
        self.assertEqual(c.get(f"/api/v1/public/appointments/{other['id']}/").status_code,404)
        response=c.get('/api/v1/public/appointments/?view=summary&group=tracking')
        self.assertEqual(response.status_code,200,response.data)
        self.assertEqual(response.data['count'],1)
        row=response.data['results'][0]
        self.assertEqual(row['school'],self.school.pk);self.assertEqual(row['events'],[])
        self.assertIn('message',row['allowed_actions']);self.assertIn('no-store',response['Cache-Control'])
        self.assertEqual(len(c.get('/api/v1/public/appointments/').data['results']),1)
        self.assertTrue(c.get(f"/api/v1/public/appointments/{own['id']}/").data['events'])
        self.assertEqual(c.get('/api/v1/public/appointments/?view=summary&group=tracking&school='+str(self.health.pk)).data['count'],0)
        for query in ['page=-1','school=bad','group=bad','status=bad','page=999']:
            self.assertEqual(c.get('/api/v1/public/appointments/?view=summary&'+query).status_code,400)
    def test_profile_contact_version_validation_and_reserved_fields(self):
        c=self.client_as(self.person);url='/api/v1/public/profile/'
        old=c.get(url).data
        r=c.patch(url,{'phone':'999 123-4568','version':old['version']},format='json')
        self.assertEqual(r.status_code,200,r.data);self.assertEqual(r.data['phone'],'+529991234568')
        self.assertEqual(SecurityEvent.objects.filter(user=self.person,action='patient.phone.changed').count(),1)
        self.assertEqual(c.patch(url,{'phone':'9991234569','version':old['version']},format='json').status_code,409)
        for payload in [{'email':'new@example.invalid'},{'phone':'123'},{'user':self.other.pk}]:
            self.assertEqual(c.patch(url,{'version':r.data['version'],**payload},format='json').status_code,400)
        self.assertEqual(self.client_as(self.scheduler).get(url).status_code,403)
        self.patient2.refresh_from_db();self.assertEqual(self.patient2.phone,'9991234568')
    def test_messages_preserve_state_have_direction_and_close_pending(self):
        row=self.create();key=str(uuid.uuid4())
        row=self.action(row,'message',self.person,message='Aclaración del titular',client_key=key)
        self.assertEqual(row['status'],'pending');self.assertTrue(row['pending_reply']);self.assertEqual(row['events'][-1]['sender'],'Tú')
        retry=self.action({**row,'etag':1},'message',self.person,message='Aclaración del titular',client_key=key)
        self.assertEqual(retry['etag'],row['etag']);self.assertEqual(AppointmentEvent.objects.filter(action='message').count(),1)
        self.action(row,'reply',self.person,status=403)
        self.action(row,'message',self.scheduler,status=403)
        self.action(row,'message',self.person,internal_note='Forbidden',status=400)
        self.action(row,'reply',self.foreign,status=404)
        row=self.action(row,'reply',message='Respuesta visible')
        self.assertFalse(row['pending_reply']);self.assertEqual(row['status'],'pending')
        row=self.action(row,'note',message='NOTA INTERNA SECRETA')
        public=self.client_as(self.person).get(f"/api/v1/public/appointments/{row['id']}/").data
        self.assertNotIn('NOTA INTERNA',str(public));self.assertNotIn('internal_note',str(public));self.assertEqual(public['events'][-1]['sender'],'Equipo del servicio')
        summary=self.client_as(self.person).get('/api/v1/public/appointments/?view=summary&group=tracking').data['results'][0]
        self.assertEqual(summary['latest_message']['message'],'Respuesta visible');self.assertNotIn('NOTA INTERNA',str(summary))
        row=self.action(row,'withdraw',self.person)
        self.action(row,'message',self.person,status=400)
        self.assertFalse(row['pending_reply'])
    def test_conflicts_between_schools_account_and_phone_do_not_leak(self):
        a=self.propose(self.create())
        b=self.create(service=self.foreign_service)
        b=self.action(b,'propose',self.foreign,starts=(self.now+timedelta(days=2)).isoformat(),ends=(self.now+timedelta(days=2,hours=1)).isoformat(),site=self.site.pk,resources=[self.foreign_resource.pk])
        a=self.action(a,'accept',self.person,proposal=a['proposals'][-1]['id'])
        error=self.action(b,'accept',self.person,proposal=b['proposals'][-1]['id'],status=400)
        self.assertEqual(str(error['conflicting_request']),a['id'])
        error=self.action(b,'accept_phone',self.foreign,proposal=b['proposals'][-1]['id'],contact_at=timezone.now().isoformat(),contact_person='Titular',contact_result='accepted',acceptance_note='Acepta',status=400)
        self.assertNotIn(a['id'],str(error));self.assertNotIn(self.service.name,str(error))
        self.assertEqual(AppointmentProposal.objects.filter(status='accepted').count(),1)
    def test_adjacent_times_and_same_hours_different_patient_allowed(self):
        a=self.propose(self.create());self.action(a,'accept',self.person,proposal=a['proposals'][-1]['id'])
        b=self.create(service=self.foreign_service)
        b=self.action(b,'propose',self.foreign,starts=(self.now+timedelta(days=2,hours=1)).isoformat(),ends=(self.now+timedelta(days=2,hours=2)).isoformat(),site=self.site.pk,resources=[self.foreign_resource.pk])
        self.action(b,'accept',self.person,proposal=b['proposals'][-1]['id'])
        other=self.create(self.other,self.foreign_service)
        other=self.action(other,'propose',self.foreign,starts=(self.now+timedelta(days=2)).isoformat(),ends=(self.now+timedelta(days=2,hours=1)).isoformat(),site=self.site.pk,resources=[self.foreign_resource.pk])
        self.action(other,'accept',self.other,proposal=other['proposals'][-1]['id'])
    def test_expired_actions_and_finished_appointments(self):
        row=self.propose(self.create());p=AppointmentProposal.objects.get(pk=row['proposals'][-1]['id'])
        p.expires_at=self.now-timedelta(seconds=1);p.save()
        c=self.client_as(self.person);detail=c.get(f"/api/v1/public/appointments/{row['id']}/").data
        self.assertEqual(detail['status'],'pending');self.assertNotIn('accept',detail['allowed_actions'])
        row=self.propose(detail);row=self.action(row,'accept',self.person,proposal=row['proposals'][-1]['id'])
        p=AppointmentProposal.objects.get(pk=row['proposals'][-1]['id']);p.starts=self.now-timedelta(hours=2);p.ends=self.now-timedelta(hours=1);p.save()
        detail=c.get(f"/api/v1/public/appointments/{row['id']}/").data
        self.assertTrue(detail['schedule_finished']);self.assertNotIn('cancel',detail['allowed_actions'])
        self.assertEqual(c.get('/api/v1/public/appointments/?view=summary&group=tracking').data['count'],1)
        self.assertEqual(c.get('/api/v1/public/appointments/?view=summary&group=upcoming').data['count'],0)
    def test_coverage_loss_and_archived_site_cannot_receive_new_requests(self):
        self.site.archived_at=timezone.now();self.site.save()
        response=self.client_as(self.person).post('/api/v1/public/appointments/',{'service_id':self.service.pk,'client_key':str(uuid.uuid4())},format='json')
        self.assertEqual(response.status_code,400);self.assertNotIn('recursos',str(response.data))
    def test_selection_grants_no_internal_access_and_phone_csrf_success(self):
        c=self.client_as(self.person);self.create()
        self.assertEqual(c.get('/api/v1/staff/appointments/').data['results'],[])
        self.assertEqual(c.get('/api/v1/services/').data['results'],[])
        self.assertEqual(c.get(f'/api/v1/schools/{self.school.pk}/management/').status_code,404)
        self.assertEqual(c.get(f'/api/v1/agenda/schools/{self.school.pk}/').status_code,404)
        secure=APIClient(enforce_csrf_checks=True);secure.force_login(self.person)
        profile=secure.get('/api/v1/public/profile/').data;token=secure.get('/api/v1/public/session/').data['csrf']
        response=secure.patch('/api/v1/public/profile/',{'phone':'+1 202-555-0123','version':profile['version']},format='json',HTTP_X_CSRFTOKEN=token)
        self.assertEqual(response.status_code,200,response.data);self.assertEqual(response.data['phone'],'+12025550123')
    def test_attendance_does_not_release_remaining_time_and_other_open_prevents_reopen(self):
        a=self.create();a=self.action(a,'propose',starts=(self.now+timedelta(minutes=1)).isoformat(),ends=(self.now+timedelta(hours=1)).isoformat(),site=self.site.pk,resources=[self.resource.pk])
        a=self.action(a,'accept',self.person,proposal=a['proposals'][-1]['id'])
        p=AppointmentProposal.objects.get(pk=a['proposals'][-1]['id']);p.starts=self.now-timedelta(minutes=1);p.save(update_fields=['starts'])
        a=self.action(a,'attended')
        b=self.create(service=self.foreign_service)
        b=self.action(b,'propose',self.foreign,starts=(self.now+timedelta(minutes=20)).isoformat(),ends=(self.now+timedelta(minutes=40)).isoformat(),site=self.site.pk,resources=[self.foreign_resource.pk])
        self.action(b,'accept',self.person,proposal=b['proposals'][-1]['id'],status=400)
        c=self.create();c=self.propose(c);c=self.action(c,'accept',self.person,proposal=c['proposals'][-1]['id']);c=self.action(c,'cancel',self.person)
        self.create()
        detail=self.client_as(self.person).get(f"/api/v1/public/appointments/{c['id']}/").data
        self.assertNotIn('reopen',detail['allowed_actions'])
    def test_pagination_keeps_all_history(self):
        for _ in range(23):AppointmentRequest.objects.create(patient=self.patient,service=self.service,service_slug='odontologia',status='withdrawn',site_preference='indistinta',client_key=uuid.uuid4())
        c=self.client_as(self.person)
        a=c.get('/api/v1/public/appointments/?view=summary&group=history').data
        b=c.get('/api/v1/public/appointments/?view=summary&group=history&page=2').data
        self.assertEqual((a['count'],len(a['results']),len(b['results'])),(23,20,3))
        self.assertFalse(set(r['id'] for r in a['results'])&set(r['id'] for r in b['results']))
    def test_csrf_and_password_change_from_patient_session(self):
        self.person.set_password('Original-test-password-82!');self.person.save()
        c=APIClient(enforce_csrf_checks=True);c.force_login(self.person)
        old=c.get('/api/v1/public/profile/').data
        self.assertEqual(c.patch('/api/v1/public/profile/',{'phone':'9991234569','version':old['version']},format='json').status_code,403)
        token=c.get('/api/v1/public/session/').data['csrf']
        r=c.post('/api/v1/security/password/',{'current_password':'Original-test-password-82!','new_password':'New-test-password-85!','confirm_password':'New-test-password-85!'},format='json',HTTP_X_CSRFTOKEN=token)
        self.assertEqual(r.status_code,200,r.data);self.assertTrue(c.get('/api/v1/public/session/').data['authenticated'])

@override_settings(PATIENT_PORTAL_ENABLED=True,MFA_REQUIRE_PRIVILEGED=False)
class PatientAcceptanceConcurrencyTests(AgendaFixture,TransactionTestCase):
    def test_only_one_overlapping_acceptance_can_commit(self):
        a=self.propose(self.create());b=self.create(service=self.foreign_service)
        b=self.action(b,'propose',self.foreign,starts=(self.now+timedelta(days=2)).isoformat(),ends=(self.now+timedelta(days=2,hours=1)).isoformat(),site=self.site.pk,resources=[self.foreign_resource.pk])
        def attempt(row):
            try:
                c=APIClient();c.force_authenticate(get_user_model().objects.get(pk=self.person.pk))
                return c.post(f"/api/v1/public/appointments/{row['id']}/actions/",{'action':'accept','version':row['etag'],'client_key':str(uuid.uuid4()),'proposal':row['proposals'][-1]['id']},format='json').status_code
            finally:connections.close_all()
        with ThreadPoolExecutor(max_workers=2) as pool:statuses=list(pool.map(attempt,[a,b]))
        self.assertEqual(sorted(statuses),[200,400]);self.assertEqual(AppointmentProposal.objects.filter(status='accepted').count(),1)
