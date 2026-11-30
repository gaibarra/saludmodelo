import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.db import connections
from django.test import TestCase,TransactionTestCase,override_settings
from django.utils import timezone
from rest_framework.test import APIClient
from .models import *
from .access import scopes
from .agenda import expire_requests,readiness

class AgendaFixture:
    def setUp(self):
        U=get_user_model();self.now=timezone.now();today=timezone.localdate()
        self.operator=U.objects.create_user('operator')
        self.director=U.objects.create_user('director')
        self.scheduler=U.objects.create_user('scheduler')
        self.foreign=U.objects.create_user('foreign')
        self.person=U.objects.create_user('patient')
        self.other=U.objects.create_user('other-patient')
        self.patient=PatientProfile.objects.create(user=self.person,email_normalized='one@example.invalid',phone='9991234567')
        self.patient2=PatientProfile.objects.create(user=self.other,email_normalized='two@example.invalid',phone='9991234568')
        inst=Institution.objects.create(name='Isolated institution');campus=Campus.objects.create(institution=inst,name='Campus')
        self.site=Site.objects.create(campus=campus,name='Sede')
        self.school=School.objects.create(institution=inst,code='dental',name='Odontología')
        self.health=School.objects.create(institution=inst,code='health',name='Salud')
        self.service=Service.objects.create(site=self.site,school=self.school,name='Dental real test',confirmed=True,public_slug='odontologia')
        self.foreign_service=Service.objects.create(site=self.site,school=self.health,name='Salud real test',confirmed=True,public_slug='psicologia')
        self.same_service=Service.objects.create(site=self.site,school=self.school,name='Segundo servicio',confirmed=True)
        for u,school in [(self.scheduler,self.school),(self.foreign,self.health),(self.director,self.school)]:
            SchoolMember.objects.create(school=school,user=u);InstitutionMember.objects.create(institution=inst,user=u)
        SchoolMandate.objects.create(school=self.school,user=self.director,approved_by=self.operator,starts=today-timedelta(days=1),ends=today+timedelta(days=30),rationale='Isolated')
        for u,s in [(self.scheduler,self.service),(self.scheduler,self.same_service),(self.foreign,self.foreign_service)]:
            RoleAssignment.objects.create(user=u,service=s,role='scheduler',starts=today-timedelta(days=1),ends=today+timedelta(days=30),approved_by=self.operator)
        self.resource=AgendaResource.objects.create(school=self.school,site=self.site,name='Sillón',kind='chair');self.resource.services.set([self.service,self.same_service])
        self.foreign_resource=AgendaResource.objects.create(school=self.health,site=self.site,name='Consultorio',kind='room');self.foreign_resource.services.add(self.foreign_service)
        from .models import ResourceException
        for resource in [self.resource,self.foreign_resource]:
            ResourceException.objects.create(resource=resource,starts=self.now-timedelta(days=1),ends=self.now+timedelta(days=365),available=True,reason='Disponibilidad exclusiva del ensayo',created_by=self.operator)
    def client_as(self,user):
        c=APIClient();c.force_authenticate(user);return c
    def create(self,user=None,service=None):
        r=self.client_as(user or self.person).post('/api/v1/public/appointments/',{'service_id':(service or self.service).pk,'client_key':str(uuid.uuid4()),'reason':'Orientación','availability':'Tardes'},format='json')
        self.assertEqual(r.status_code,201,r.data);return r.data
    def action(self,row,action,user=None,status=200,**extra):
        user=user or self.scheduler;staff=user not in [self.person,self.other]
        payload={'version':row['etag'],'client_key':str(uuid.uuid4()),'action':action,'message':'Mensaje de prueba',**extra}
        r=self.client_as(user).post(f"/api/v1/{'staff' if staff else 'public'}/appointments/{row['id']}/{'decision' if staff else 'actions'}/",payload,format='json')
        self.assertEqual(r.status_code,status,r.data);return r.data
    def propose(self,row,**extra):
        return self.action(row,'propose',starts=(self.now+timedelta(days=2)).isoformat(),ends=(self.now+timedelta(days=2,hours=1)).isoformat(),site=self.site.pk,resources=[self.resource.pk],**extra)

@override_settings(PATIENT_PORTAL_ENABLED=True,MFA_REQUIRE_PRIVILEGED=False)
class AgendaTests(AgendaFixture,TestCase):
    def test_account_acceptance_phone_and_retry(self):
        row=self.propose(self.create());p=row['proposals'][-1]
        self.assertEqual(row['status'],'proposed');self.assertEqual(p['acceptance_channel'],'')
        key=str(uuid.uuid4());row=self.action(row,'accept',self.person,proposal=p['id'],client_key=key)
        self.assertEqual(row['status'],'confirmed');self.assertEqual(row['proposals'][-1]['acceptance_channel'],'account')
        self.assertEqual(AppointmentEvent.objects.filter(action='accept').count(),1)
        row=self.action(row,'cancel',self.person)
        row=self.action(row,'reopen',self.person);row=self.propose(row);p=row['proposals'][-1]
        row=self.action(row,'accept_phone',proposal=p['id'],contact_at=timezone.now().isoformat(),contact_person='Usuario titular',contact_result='accepted',acceptance_note='Confirmó fecha y sede')
        self.assertEqual(row['proposals'][-1]['acceptance_channel'],'phone')
        self.assertEqual(len(row['proposals']),2);self.assertEqual(row['proposals'][-1]['previous'],row['proposals'][0]['id'])
        stored=AppointmentProposal.objects.get(pk=p['id']);self.assertEqual(stored.accepted_by,self.scheduler)
        self.assertEqual(stored.acceptance_note, 'Confirmó fecha y sede')

    def test_phone_acceptance_records_current_server_time_once(self):
        row = self.propose(self.create())
        proposal = row['proposals'][-1]['id']
        contact = {'proposal': proposal, 'contact_person': 'Usuario titular', 'message': ''}
        self.action(row, 'accept_phone', status=400, **contact)
        self.action(row, 'accept_phone', status=400, proposal=proposal, contact_result='accepted', message='')
        self.action(
            row, 'accept_phone', status=400, contact_result='accepted',
            contact_at=(timezone.now() + timedelta(hours=1)).isoformat(), **contact,
        )

        accepted_at = timezone.now()
        payload = {**contact, 'client_key': str(uuid.uuid4()), 'contact_result': 'accepted'}
        with patch('core.agenda.timezone.now', return_value=accepted_at):
            confirmed = self.action(row, 'accept_phone', **payload)
        with patch('core.agenda.timezone.now', return_value=accepted_at + timedelta(minutes=1)):
            self.assertEqual(self.action(row, 'accept_phone', **payload)['etag'], confirmed['etag'])

        stored = AppointmentProposal.objects.get(pk=proposal)
        self.assertEqual(confirmed['status'], 'confirmed')
        self.assertEqual(stored.acceptance_channel, 'phone')
        self.assertEqual(stored.contact_at, accepted_at)
        self.assertEqual(stored.accepted_at, accepted_at)
        self.assertEqual(stored.contact_person, contact['contact_person'])
        self.assertEqual(stored.acceptance_note, '')
        self.assertEqual(AppointmentEvent.objects.filter(action='accept_phone').count(), 1)

    def test_information_notes_and_contact_privacy(self):
        row=self.create();row=self.action(row,'request_information');self.assertEqual(row['status'],'information')
        row=self.action(row,'respond',self.person);self.assertEqual(row['status'],'pending')
        row=self.action(row,'note',message='Confidencial interno')
        row=self.action(row,'contact',contact_at=timezone.now().isoformat(),contact_person='Titular',contact_result='no_answer')
        self.assertEqual(row['status'],'pending')
        public=self.client_as(self.person).get('/api/v1/public/appointments/').data['results'][0]
        self.assertNotIn('Confidencial interno',str(public));self.assertNotIn('internal_note',str(public))
    def test_expiry_without_worker_then_new_proposal(self):
        row=self.propose(self.create());pk=row['proposals'][-1]['id']
        AppointmentProposal.objects.filter(pk=pk).update(expires_at=timezone.now()-timedelta(seconds=1))
        self.action(row,'accept',self.person,status=409,proposal=pk)
        current=self.client_as(self.person).get('/api/v1/public/appointments/').data['results'][0]
        self.assertEqual(current['status'],'pending');self.assertEqual(AppointmentProposal.objects.get(pk=pk).status,'expired')
        self.propose(current)
        expire_requests();self.assertEqual(AppointmentEvent.objects.filter(action='expired').count(),1)
    def test_permissions_and_shared_account_separate_schools(self):
        row=self.create();foreign=self.create(service=self.foreign_service)
        self.assertEqual(len(self.client_as(self.person).get('/api/v1/public/appointments/').data['results']),2)
        self.assertEqual([r['id'] for r in self.client_as(self.scheduler).get('/api/v1/staff/appointments/').data['results']],[row['id']])
        self.action(foreign,'decline',status=404)
        self.action(row,'decline',self.director,status=403)
        self.assertFalse(scopes(self.scheduler).exists())
        self.assertEqual(self.client_as(self.scheduler).get(f'/api/v1/tracking/services/{self.service.pk}/').status_code,404)
        self.action(row,'withdraw',self.other,status=404)
        SchoolMember.objects.filter(user=self.scheduler).delete()
        self.assertEqual(self.client_as(self.scheduler).get('/api/v1/staff/appointments/').data['results'],[])
    def test_missing_coverage_archived_resource_and_old_role_do_not_enable(self):
        self.assertFalse(readiness(self.service))
        RoleAssignment.objects.filter(service=self.service).update(role='manager')
        self.assertTrue(readiness(self.service))
        self.service.archived_at=timezone.now();self.service.save()
        self.assertNotIn(self.service.pk,[r['id'] for r in self.client_as(self.person).get('/api/v1/public/services/').data['real_services']])
        result=self.client_as(self.person).post('/api/v1/public/appointments/',{'service_id':self.service.pk,'client_key':str(uuid.uuid4())},format='json')
        self.assertEqual(result.status_code,400)
    def test_conflicts_across_services_and_adjacent_allowed(self):
        self.propose(self.create())
        row=self.create(user=self.other,service=self.same_service)
        self.propose(row,status=400)
        self.action(row,'propose',starts=(self.now+timedelta(days=2,hours=1)).isoformat(),ends=(self.now+timedelta(days=2,hours=2)).isoformat(),site=self.site.pk,resources=[self.resource.pk])
    def test_foreign_resource_and_bad_phone_rejected(self):
        row=self.create()
        self.action(row,'propose',status=400,starts=(self.now+timedelta(days=2)).isoformat(),ends=(self.now+timedelta(days=2,hours=1)).isoformat(),site=self.site.pk,resources=[self.foreign_resource.pk])
        row=self.propose(row)
        self.action(row,'accept_phone',status=400,proposal=row['proposals'][-1]['id'],contact_result='no_answer')
        self.action(row,'accept',status=400,proposal=row['proposals'][-1]['id'])
    def test_revoked_scheduler_director_readonly_and_substitute(self):
        row=self.create();assignment=RoleAssignment.objects.get(service=self.service,user=self.scheduler)
        substitute=get_user_model().objects.create_user('substitute');SchoolMember.objects.create(school=self.school,user=substitute)
        RoleAssignment.objects.create(user=substitute,service=self.service,role='scheduler',substitutes=assignment,starts=assignment.starts,ends=assignment.ends,approved_by=self.operator)
        row=self.action(row,'request_information',substitute)
        assignment.revoked_at=timezone.now();assignment.save()
        self.action(row,'decline',substitute,status=404)
        self.assertEqual(len(self.client_as(self.director).get('/api/v1/staff/appointments/').data['results']),1)
    def test_attendance_correction_and_time_limits(self):
        row=self.propose(self.create());row=self.action(row,'accept',self.person,proposal=row['proposals'][-1]['id'])
        self.action(row,'attended',status=400)
        with patch('core.agenda.timezone.now',return_value=self.now+timedelta(days=3)):
            row=self.action(row,'absent');self.assertEqual(row['status'],'absent')
            self.action(row,'attended',status=400,message='')
            row=self.action(row,'attended',message='Corrección de recepción');self.assertEqual(row['status'],'attended')
        self.assertEqual(AppointmentEvent.objects.filter(action__in=['attended','absent']).count(),2)
    def test_configuration_scoped_and_live_resource_immutable(self):
        c=self.client_as(self.director);url=f'/api/v1/agenda/schools/{self.school.pk}/'
        self.assertEqual(c.get(url).status_code,200)
        self.assertEqual(c.get(f'/api/v1/agenda/schools/{self.health.pk}/').status_code,404)
        self.assertEqual(self.client_as(self.scheduler).get(url).status_code,404)
        self.propose(self.create())
        data={'action':'resource','id':self.resource.pk,'version':self.resource.etag,'name':'Nuevo','kind':'chair','site':self.site.pk,'services':[self.service.pk],'active':False}
        self.assertEqual(c.post(url,data,format='json').status_code,400)
        self.assertEqual(c.post(url,{'action':'hold_hours','service':self.service.pk,'hours':48},format='json').status_code,200)
    def test_action_retry_and_csrf(self):
        row=self.create();key=str(uuid.uuid4())
        a=self.action(row,'request_information',client_key=key)
        b=self.action(row,'request_information',client_key=key)
        self.assertEqual(a['etag'],b['etag']);self.assertEqual(AppointmentEvent.objects.filter(action='request_information').count(),1)
        self.action(row,'request_information',client_key=key,message='Cambió',status=400)
        self.person.set_password('Isolated-password-123');self.person.save()
        c=APIClient(enforce_csrf_checks=True);c.login(username='patient',password='Isolated-password-123')
        self.assertEqual(c.post(f"/api/v1/public/appointments/{row['id']}/actions/",{'version':a['etag'],'action':'respond','client_key':str(uuid.uuid4()),'message':'Respuesta'},format='json').status_code,403)
    def test_near_start_caps_hold_and_other_option_releases(self):
        row=self.create();start=timezone.now()+timedelta(hours=2)
        row=self.action(row,'propose',starts=start.isoformat(),ends=(start+timedelta(hours=1)).isoformat(),site=self.site.pk,resources=[self.resource.pk])
        self.assertEqual(row['proposals'][-1]['expires_at'],start)
        row=self.action(row,'another_option',self.person);self.assertEqual(row['status'],'pending')
        self.assertEqual(row['proposals'][-1]['status'],'released')

    def test_only_one_titular_and_foreign_school_assignment_rejected(self):
        url='/api/v1/administration/assignments/'
        payload={'service':self.service.pk,'user':self.director.pk,'role':'scheduler','starts':str(timezone.localdate()),'ends':str(timezone.localdate()+timedelta(days=5)),'rationale':'Nombramiento de prueba'}
        c=self.client_as(self.director)
        self.assertEqual(c.post(url,payload,format='json').status_code,400)
        payload['user']=self.foreign.pk
        self.assertEqual(c.post(url,payload,format='json').status_code,400)
        titular=RoleAssignment.objects.get(service=self.service,user=self.scheduler)
        sub=get_user_model().objects.create_user('authorized-sub');SchoolMember.objects.create(school=self.school,user=sub);InstitutionMember.objects.create(institution=self.school.institution,user=sub)
        payload.update(user=sub.pk,substitutes=titular.pk)
        r=c.post(url,payload,format='json');self.assertEqual(r.status_code,201,r.data)
        self.assertEqual(c.post(f"/api/v1/administration/assignments/{titular.pk}/revoke/",{'rationale':'Fin de cobertura'},format='json').status_code,200)
        self.assertIsNotNone(RoleAssignment.objects.get(pk=r.data['id']).revoked_at)

    def test_legacy_mapping_is_explicit_and_does_not_invent_acceptance(self):
        import importlib
        from django.apps import apps
        migration=importlib.import_module('core.migrations.0049_link_legacy_appointments')
        old=AppointmentRequest.objects.create(patient=self.patient,service_slug='odontologia',site_preference='cholul',client_key=uuid.uuid4(),status='confirmed',confirmed_start=self.now+timedelta(days=4))
        unknown=AppointmentRequest.objects.create(patient=self.patient,service_slug='unknown',site_preference='indistinta',client_key=uuid.uuid4())
        migration.link(apps,None);old.refresh_from_db();unknown.refresh_from_db()
        self.assertEqual(old.service,self.service);self.assertIsNone(unknown.service_id)
        self.assertEqual(old.status,'confirmed');self.assertFalse(old.proposals.exists())
        data=self.client_as(self.person).get('/api/v1/public/appointments/').data
        self.assertTrue(all(r['legacy_review'] for r in data['results']))

    def test_loss_of_coverage_retains_confirmed_cite_and_patient_can_cancel(self):
        row=self.propose(self.create());row=self.action(row,'accept',self.person,proposal=row['proposals'][-1]['id'])
        RoleAssignment.objects.filter(service=self.service).update(revoked_at=timezone.now())
        self.assertEqual(AppointmentProposal.objects.get().status,'accepted')
        director=self.client_as(self.director).get('/api/v1/staff/appointments/').data['results'][0]
        self.assertTrue(director['coverage_issue']);self.assertFalse(director['can_operate'])
        row=self.action(row,'cancel',self.person);self.assertEqual(row['status'],'cancelled')

    def test_two_resources_and_disabled_professional(self):
        professional=AgendaResource.objects.create(school=self.school,site=self.site,name='Profesional',kind='professional',professional=self.scheduler);professional.services.add(self.service)
        from .models import ResourceException
        ResourceException.objects.create(resource=professional,starts=self.now-timedelta(days=1),ends=self.now+timedelta(days=365),available=True,reason='Horario de ensayo profesional',created_by=self.operator)
        row=self.create();row=self.action(row,'propose',starts=(self.now+timedelta(days=2)).isoformat(),ends=(self.now+timedelta(days=2,hours=1)).isoformat(),site=self.site.pk,resources=[self.resource.pk,professional.pk])
        self.assertEqual(AppointmentProposal.objects.get().resources.count(),2)
        self.scheduler.is_active=False;self.scheduler.save()
        self.action(row,'accept',self.person,status=400,proposal=row['proposals'][-1]['id'])

@override_settings(PATIENT_PORTAL_ENABLED=True,MFA_REQUIRE_PRIVILEGED=False)
class AgendaConcurrencyTests(AgendaFixture,TransactionTestCase):
    def test_competing_holds_only_one_wins(self):
        a=self.create();b=self.create(user=self.other,service=self.same_service)
        def attempt(row):
            try:
                c=APIClient();c.force_authenticate(get_user_model().objects.get(pk=self.scheduler.pk))
                return c.post(f"/api/v1/staff/appointments/{row['id']}/decision/",{'version':1,'action':'propose','client_key':str(uuid.uuid4()),'starts':(self.now+timedelta(days=2)).isoformat(),'ends':(self.now+timedelta(days=2,hours=1)).isoformat(),'site':self.site.pk,'resources':[self.resource.pk]},format='json').status_code
            finally:connections.close_all()
        with ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(attempt,[a,b]))
        self.assertEqual(sorted(results),[200,400]);self.assertEqual(AppointmentProposal.objects.filter(status='held').count(),1)
