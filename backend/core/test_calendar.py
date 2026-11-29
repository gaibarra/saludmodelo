import uuid
from datetime import timedelta, datetime,time
from zoneinfo import ZoneInfo
from django.test import TestCase,override_settings
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APIClient
from .models import (Institution,Campus,Site,School,SchoolMember,InstitutionMember,Service,RoleAssignment,AgendaResource,CalendarPerson,CalendarSession,CalendarEvent,ResourceOpening,ResourceException,PatientProfile,AppointmentRequest,AppointmentProposal)

@override_settings(MFA_REQUIRE_PRIVILEGED=False,PATIENT_PORTAL_ENABLED=True)
class CalendarTests(TestCase):
    def setUp(self):
        U=get_user_model();self.staff=U.objects.create_user('calendar-staff');self.approver=U.objects.create_user('calendar-approver');self.visitor=U.objects.create_user('calendar-patient')
        self.inst=Institution.objects.create(name='Institución de ensayo')
        self.school=School.objects.create(institution=self.inst,code='salud',name='Salud')
        self.other=School.objects.create(institution=self.inst,code='odontologia',name='Odontología')
        self.site=Site.objects.create(campus=Campus.objects.create(institution=self.inst,name='Campus'),name='Consultorio',timezone='America/Merida')
        self.service=Service.objects.create(school=self.school,site=self.site,name='Fisioterapia',confirmed=True)
        self.foreign=Service.objects.create(school=self.other,site=self.site,name='Dental',confirmed=True)
        SchoolMember.objects.create(user=self.staff,school=self.school);InstitutionMember.objects.create(user=self.staff,institution=self.inst)
        for role in ['scheduler','director']:RoleAssignment.objects.create(user=self.staff,service=self.service,role=role,starts=timezone.localdate()-timedelta(days=1),ends=timezone.localdate()+timedelta(days=365),approved_by=self.approver)
        self.resource=AgendaResource.objects.create(school=self.school,site=self.site,name='Consultorio 1',kind='room');self.resource.services.add(self.service)
        for day in range(7):ResourceOpening.objects.create(resource=self.resource,weekday=day,starts=time(8),ends=time(18))
        self.person=CalendarPerson.objects.create(school=self.school,first_name='María',last_name='Pérez',no_contact=True,created_by=self.staff)
        self.start=datetime.combine(timezone.localdate()+timedelta(days=2),time(10),tzinfo=ZoneInfo('America/Merida'))
        self.client=APIClient();self.client.force_authenticate(self.staff)
    def acceptance(self):return {'channel':'phone','contact_at':timezone.now().isoformat(),'contact_person':'María Pérez','note':'Aceptó el horario indicado.'}
    def payload(self,confirmed=True,slots=None):
        return {'person':self.person.pk,'service':self.service.pk,'site':self.site.pk,'resources':[self.resource.pk],'slots':slots or [{'starts':self.start.isoformat(),'ends':(self.start+timedelta(hours=1)).isoformat()}],'origin':'phone','client_key':str(uuid.uuid4()),**({'acceptance':self.acceptance()} if confirmed else {})}
    def book(self,confirmed=True):
        r=self.client.post('/api/v1/staff/calendar/bookings/',self.payload(confirmed),format='json');self.assertEqual(r.status_code,201,r.data);return CalendarSession.objects.get(public_id=r.data['results'][0]['id'])
    def change(self,s,action,**values):
        return self.client.post(f'/api/v1/staff/calendar/sessions/{s.public_id}/',{'action':action,'revision':s.revision,'client_key':str(uuid.uuid4()),'reason':'Gestión de ensayo','channel':'phone','acceptance':self.acceptance(),**values},format='json')
    def test_read_only_preserves_sessions_and_rejects_writes(self):
        session=self.book()
        with override_settings(AGENDA_READ_ONLY=True):
            self.assertEqual(self.change(session,'cancel').status_code,403)
            self.assertEqual(self.client.post('/api/v1/staff/calendar/bookings/',self.payload(),format='json').status_code,403)
            self.assertEqual(self.client.get(f'/api/v1/staff/calendar/sessions/{session.public_id}/').status_code,200)
        session.refresh_from_db();self.assertEqual(session.status,'confirmed')
    def test_batch_future_cancel_is_atomic_on_stale_revision(self):
        p=self.payload(slots=[{'starts':(self.start+timedelta(days=i)).isoformat(),'ends':(self.start+timedelta(days=i,hours=1)).isoformat()} for i in range(2)])
        self.assertEqual(self.client.post('/api/v1/staff/calendar/bookings/',p,format='json').status_code,201)
        rows=list(CalendarSession.objects.order_by('starts'))
        targets=[{'id':str(x.public_id),'revision':x.revision} for x in rows];targets[1]['revision']+=1
        self.assertEqual(self.change(rows[0],'cancel',sessions=targets).status_code,409)
        self.assertEqual(CalendarSession.objects.filter(status='confirmed').count(),2)
        targets[1]['revision']-=1
        self.assertEqual(self.change(rows[0],'cancel',sessions=targets).status_code,201)
        self.assertEqual(CalendarSession.objects.filter(status='cancelled').count(),2)
    def test_person_without_account_or_contact(self):
        count=get_user_model().objects.count()
        r=self.client.post('/api/v1/staff/calendar/people/',{'school':self.school.pk,'first_name':'Ana','last_name':'López','no_contact':True,'client_key':str(uuid.uuid4())},format='json')
        self.assertEqual(r.status_code,201,r.data);self.assertFalse(r.data['linked']);self.assertEqual(get_user_model().objects.count(),count)
    def test_confirmed_series_and_idempotent_retry(self):
        p=self.payload(slots=[{'starts':(self.start+timedelta(days=i)).isoformat(),'ends':(self.start+timedelta(days=i,hours=1)).isoformat()} for i in range(3)])
        for _ in range(2):
            r=self.client.post('/api/v1/staff/calendar/bookings/',p,format='json');self.assertIn(r.status_code,[200,201],r.data)
        self.assertEqual(CalendarSession.objects.count(),3);self.assertTrue(all(s.status=='confirmed' and s.series_id for s in CalendarSession.objects.all()))
    def test_preview_rolls_back_and_series_conflict_atomic(self):
        p=self.payload();p['preview']=True
        self.assertEqual(self.client.post('/api/v1/staff/calendar/bookings/',p,format='json').status_code,200);self.assertEqual(CalendarSession.objects.count(),0)
        self.book();p=self.payload(slots=[{'starts':(self.start+timedelta(days=1)).isoformat(),'ends':(self.start+timedelta(days=1,hours=1)).isoformat()},{'starts':self.start.isoformat(),'ends':(self.start+timedelta(hours=1)).isoformat()}])
        r=self.client.post('/api/v1/staff/calendar/bookings/',p,format='json');self.assertEqual(r.status_code,409);self.assertEqual(CalendarSession.objects.count(),1)
    def test_reschedule_preserves_original_until_acceptance(self):
        old=self.book();r=self.change(old,'reschedule',starts=(self.start+timedelta(days=1)).isoformat(),ends=(self.start+timedelta(days=1,hours=1)).isoformat(),site=self.site.pk,resources=[self.resource.pk])
        self.assertEqual(r.status_code,201,r.data);old.refresh_from_db();self.assertEqual(old.status,'confirmed')
        new=CalendarSession.objects.get(public_id=r.data['results'][0]['id']);self.assertEqual(new.status,'held')
        r=self.change(new,'accept');self.assertEqual(r.status_code,201,r.data);old.refresh_from_db();new.refresh_from_db();self.assertEqual(old.status,'cancelled');self.assertEqual(new.status,'confirmed')
    def test_reschedule_overlap_own_original_allowed(self):
        old=self.book();r=self.change(old,'reschedule',starts=(self.start+timedelta(minutes=15)).isoformat(),ends=(self.start+timedelta(minutes=75)).isoformat(),site=self.site.pk,resources=[self.resource.pk],confirm_change=True)
        self.assertEqual(r.status_code,201,r.data);old.refresh_from_db();self.assertEqual(old.status,'cancelled')
    def test_expired_alternative_cannot_accept_original_preserved(self):
        old=self.book();r=self.change(old,'reschedule',starts=(self.start+timedelta(days=1)).isoformat(),ends=(self.start+timedelta(days=1,hours=1)).isoformat(),site=self.site.pk,resources=[self.resource.pk])
        self.assertEqual(r.status_code,201,r.data);s=CalendarSession.objects.get(public_id=r.data['results'][0]['id']);s.expires_at=timezone.now()-timedelta(seconds=1);s.save()
        self.assertIn(self.change(s,'accept').status_code,[400,409]);old.refresh_from_db();s.refresh_from_db();self.assertEqual(old.status,'confirmed');self.assertEqual(s.status,'expired')
    def test_no_hours_or_closed_block_booking(self):
        ResourceOpening.objects.all().delete();self.assertEqual(self.client.post('/api/v1/staff/calendar/bookings/',self.payload(),format='json').status_code,409)
        ResourceException.objects.create(resource=self.resource,starts=self.start-timedelta(hours=1),ends=self.start+timedelta(hours=2),available=True,reason='Apertura',created_by=self.staff)
        self.book()
    def test_cancel_and_late_incident_keep_history(self):
        s=self.book();self.assertEqual(self.change(s,'cancel').status_code,201);s.refresh_from_db();self.assertEqual(s.status,'cancelled')
        s.status='confirmed';s.starts=timezone.now()-timedelta(hours=2);s.ends=timezone.now()-timedelta(hours=1);s.save()
        self.assertEqual(self.change(s,'cancel').status_code,400)
        self.assertEqual(self.change(s,'incident').status_code,201);s.refresh_from_db();self.assertEqual(s.status,'confirmed')
        self.assertEqual(self.change(s,'absent').status_code,201);s.refresh_from_db();self.assertEqual(self.change(s,'attended').status_code,201)
        self.assertTrue(s.events.filter(action='attended',details__before='absent').exists())
    def test_representative_requires_authorization(self):
        p=self.payload();p['acceptance']['representative']=True
        self.assertEqual(self.client.post('/api/v1/staff/calendar/bookings/',p,format='json').status_code,400)
        p['acceptance'].update(relationship='Hija',authorization='Autorización comprobada con la persona')
        self.assertEqual(self.client.post('/api/v1/staff/calendar/bookings/',p,format='json').status_code,201)
    def test_scope_and_revocation(self):
        p=self.payload();p['service']=self.foreign.pk
        self.assertEqual(self.client.post('/api/v1/staff/calendar/bookings/',p,format='json').status_code,404)
        RoleAssignment.objects.filter(user=self.staff,role='scheduler').update(revoked_at=timezone.now())
        self.assertEqual(self.client.post('/api/v1/staff/calendar/bookings/',self.payload(),format='json').status_code,403)
    def test_shared_resource_requires_all_services_for_hours(self):
        self.resource.services.add(self.foreign)
        self.assertEqual(self.client.get(f'/api/v1/staff/calendar/resources/{self.resource.pk}/hours/').status_code,403)
    def test_schedule_change_conflict_rolls_back(self):
        self.book();r=self.client.post(f'/api/v1/staff/calendar/resources/{self.resource.pk}/hours/',{'client_key':str(uuid.uuid4()),'revision':self.resource.etag,'openings':[],'exceptions':[],'reason':'Cambio de apertura'},format='json')
        self.assertEqual(r.status_code,400);self.assertEqual(ResourceOpening.objects.count(),7)
    def test_patient_can_only_see_own_sessions_and_accept(self):
        profile=PatientProfile.objects.create(user=self.visitor,email_normalized='calendar@example.test',phone='')
        self.person.profile=profile;self.person.save();s=self.book(False)
        self.client.force_authenticate(self.visitor)
        self.assertEqual(self.client.get('/api/v1/public/calendar/').data['count'],1)
        r=self.client.post(f'/api/v1/public/calendar/{s.public_id}/',{'action':'accept','revision':s.revision,'client_key':str(uuid.uuid4()),'channel':'account'},format='json');self.assertEqual(r.status_code,201,r.data)
        s.refresh_from_db();self.assertEqual(s.acceptance['channel'],'account')
    def test_legacy_proposal_and_new_reservations_share_conflicts(self):
        profile=PatientProfile.objects.create(user=self.visitor,email_normalized='calendar@example.test',phone='')
        r=AppointmentRequest.objects.create(patient=profile,service=self.service,service_slug='fisioterapia',site_preference='indistinta',client_key=uuid.uuid4(),status='confirmed')
        p=AppointmentProposal.objects.create(request=r,site=self.site,starts=self.start,ends=self.start+timedelta(hours=1),expires_at=self.start,status='accepted',created_by=self.staff);p.resources.add(self.resource)
        result=self.client.post('/api/v1/staff/calendar/bookings/',self.payload(),format='json');self.assertEqual(result.status_code,409)
    def test_assisted_request_converts_to_sessions_without_fake_acceptance(self):
        profile=PatientProfile.objects.create(user=self.visitor,email_normalized='calendar@example.test',phone='')
        row=AppointmentRequest.objects.create(patient=profile,service=self.service,service_slug='fisioterapia',site_preference='indistinta',client_key=uuid.uuid4())
        p=self.payload(False);p.pop('person');p['request']=str(row.public_id)
        r=self.client.post('/api/v1/staff/calendar/bookings/',p,format='json');self.assertEqual(r.status_code,201,r.data);row.refresh_from_db();self.assertEqual(row.status,'scheduled');self.assertFalse(CalendarSession.objects.get().acceptance)
    def test_declined_proposal_can_be_replaced_and_pending_resolved(self):
        profile=PatientProfile.objects.create(user=self.visitor,email_normalized='calendar@example.test',phone='');self.person.profile=profile;self.person.save();s=self.book(False)
        self.client.force_authenticate(self.visitor)
        r=self.client.post(f'/api/v1/public/calendar/{s.public_id}/',{'action':'decline','revision':s.revision,'client_key':str(uuid.uuid4()),'reason':'Prefiero otro día'},format='json');self.assertEqual(r.status_code,201,r.data)
        s.refresh_from_db();self.assertEqual(s.status,'review');self.client.force_authenticate(self.staff)
        r=self.change(s,'reschedule',starts=(self.start+timedelta(days=1)).isoformat(),ends=(self.start+timedelta(days=1,hours=1)).isoformat(),site=self.site.pk,resources=[self.resource.pk],confirm_change=True)
        self.assertEqual(r.status_code,201,r.data);s.refresh_from_db();self.assertEqual(s.status,'cancelled')
    def test_link_code_requires_account_and_is_single_use(self):
        profile=PatientProfile.objects.create(user=self.visitor,email_normalized='calendar@example.test',phone='');s=self.book()
        self.client.force_authenticate(self.visitor);code=self.client.post('/api/v1/public/calendar/link-code/',{},format='json').data['code']
        self.client.force_authenticate(self.staff)
        payload={'code':code,'reason':'Folio e identidad comprobados con la persona','client_key':str(uuid.uuid4())}
        r=self.client.post(f'/api/v1/staff/calendar/people/{self.person.pk}/link/',payload,format='json');self.assertEqual(r.status_code,201,r.data)
        self.person.refresh_from_db();self.assertEqual(self.person.profile,profile)
        p2=CalendarPerson.objects.create(school=self.school,first_name='Otra',last_name='Persona',no_contact=True,created_by=self.staff)
        r=self.client.post(f'/api/v1/staff/calendar/people/{p2.pk}/link/',{**payload,'client_key':str(uuid.uuid4())},format='json');self.assertEqual(r.status_code,400)
    def test_csrf_required_for_staff_mutations(self):
        c=APIClient(enforce_csrf_checks=True);c.force_login(self.staff)
        r=c.post('/api/v1/staff/calendar/bookings/',self.payload(),format='json')
        self.assertEqual(r.status_code,403)
    def test_stale_revision_and_series_atomicity(self):
        s=self.book();self.assertEqual(self.change(s,'incident').status_code,201)
        self.assertEqual(self.change(s,'cancel').status_code,409);s.refresh_from_db();self.assertEqual(s.status,'confirmed')
    def test_legacy_reschedule_preserves_original_and_accepts_new(self):
        profile=PatientProfile.objects.create(user=self.visitor,email_normalized='calendar@example.test',phone='')
        row=AppointmentRequest.objects.create(patient=profile,service=self.service,service_slug='fisioterapia',site_preference='indistinta',client_key=uuid.uuid4(),status='confirmed')
        p=AppointmentProposal.objects.create(request=row,site=self.site,starts=self.start,ends=self.start+timedelta(hours=1),expires_at=self.start,status='accepted',created_by=self.staff);p.resources.add(self.resource)
        r=self.client.post(f'/api/v1/staff/calendar/legacy/{p.pk}/',{'action':'reschedule','revision':row.etag,'client_key':str(uuid.uuid4()),'reason':'Cambio solicitado','channel':'phone','acceptance':self.acceptance(),'starts':(self.start+timedelta(days=1)).isoformat(),'ends':(self.start+timedelta(days=1,hours=1)).isoformat(),'site':self.site.pk,'resources':[self.resource.pk]},format='json')
        self.assertEqual(r.status_code,201,r.data);p.refresh_from_db();self.assertEqual(p.status,'accepted')
        s=CalendarSession.objects.get();self.assertEqual(self.change(s,'accept').status_code,201);p.refresh_from_db();row.refresh_from_db();self.assertEqual(p.status,'cancelled');self.assertEqual(row.status,'cancelled')

from django.test import TransactionTestCase
from django.db import connections
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
@override_settings(MFA_REQUIRE_PRIVILEGED=False,PATIENT_PORTAL_ENABLED=True)
class CalendarConcurrencyTests(TransactionTestCase):
    setUp=CalendarTests.setUp
    acceptance=CalendarTests.acceptance
    payload=CalendarTests.payload
    def test_two_operators_cannot_double_book(self):
        user=get_user_model().objects.create_user('substitute');SchoolMember.objects.create(user=user,school=self.school)
        titular=RoleAssignment.objects.get(user=self.staff,role='scheduler')
        RoleAssignment.objects.create(user=user,service=self.service,role='scheduler',starts=titular.starts,ends=titular.ends,substitutes=titular,approved_by=self.approver)
        barrier=Barrier(2)
        def submit(uid):
            try:
                c=APIClient();c.force_authenticate(get_user_model().objects.get(pk=uid));payload=self.payload();barrier.wait(timeout=10)
                return c.post('/api/v1/staff/calendar/bookings/',payload,format='json').status_code
            finally:connections.close_all()
        with ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(submit,[self.staff.pk,user.pk]))
        self.assertEqual(sorted(results),[201,409]);self.assertEqual(CalendarSession.objects.count(),1)
