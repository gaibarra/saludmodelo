from datetime import timedelta
from django.test import TestCase, override_settings
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APIClient
from .models import Institution, InstitutionMember, School, SchoolMember, Campus, Site, Service, RoleAssignment

@override_settings(MFA_REQUIRE_PRIVILEGED=False)
class ServiceDelegateTests(TestCase):
    def setUp(self):
        self.today=timezone.localdate();U=get_user_model()
        self.actor=U.objects.create_user('delegate');self.approver=U.objects.create_user('approver')
        self.person=U.objects.create_user('colleague');self.other=U.objects.create_user('other-school')
        self.institution=Institution.objects.create(name='Institución de ensayo')
        self.school=School.objects.create(institution=self.institution,code='salud',name='Salud')
        other_school=School.objects.create(institution=self.institution,code='odontologia',name='Odontología')
        for user,school in [(self.actor,self.school),(self.person,self.school),(self.other,other_school)]:
            InstitutionMember.objects.create(institution=self.institution,user=user)
            SchoolMember.objects.create(school=school,user=user)
        site=Site.objects.create(campus=Campus.objects.create(institution=self.institution,name='Campus'),name='Sede')
        self.service=Service.objects.create(site=site,school=self.school,name='Fisioterapia')
        self.other_service=Service.objects.create(site=site,school=self.school,name='Nutrición')
        self.role=RoleAssignment.objects.create(user=self.actor,service=self.service,role='director',starts=self.today,ends=self.today+timedelta(days=30),approved_by=self.approver)
        self.client=APIClient();self.client.force_authenticate(self.actor)
    def test_setup_lists_own_school_people_without_institutional_authority(self):
        r=self.client.get('/api/v1/administration/setup/')
        self.assertEqual(r.status_code,200)
        self.assertEqual({u['id'] for u in r.data['users']},{self.actor.pk,self.person.pk})
        self.assertEqual([s['id'] for s in r.data['services']],[self.service.pk])
        self.assertEqual(r.data['institutions'],[])
        self.assertEqual(r.data['sites'],[])
    def test_grants_are_limited_to_own_service_and_school(self):
        payload={'user':self.person.pk,'service':self.service.pk,'role':'health_advisor','starts':str(self.today),'ends':str(self.today+timedelta(days=10)),'rationale':'Nombramiento de ensayo'}
        url='/api/v1/administration/assignments/'
        self.assertEqual(self.client.post(url,payload,format='json').status_code,201)
        self.assertEqual(self.client.post(url,{**payload,'service':self.other_service.pk},format='json').status_code,404)
        self.assertEqual(self.client.post(url,{**payload,'user':self.other.pk},format='json').status_code,400)
    def test_revoked_and_expired_delegation_removes_people(self):
        self.role.ends=self.today-timedelta(days=1);self.role.starts=self.today-timedelta(days=2);self.role.save()
        self.assertEqual(self.client.get('/api/v1/administration/setup/').data['users'],[])
        self.role.ends=self.today;self.role.revoked_at=timezone.now();self.role.save()
        self.assertEqual(self.client.get('/api/v1/administration/setup/').data['users'],[])
