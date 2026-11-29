from django.test import TestCase, override_settings
from rest_framework.test import APIClient
from .test_academic import AcademicTests
from .models import School, Service, Site, Campus
from .agenda import readiness

@override_settings(MFA_REQUIRE_PRIVILEGED=False)
class HealthProgramsTests(TestCase):
    def setUp(self):
        AcademicTests.setUp(self)
        self.school=School.objects.create(institution=self.inst,code='salud',name='Escuela de Salud')
        self.client=APIClient();self.client.force_authenticate(self.director)
        self.url=f'/api/v1/schools/{self.school.pk}/services/'

    def test_program_existing_site_stays_out_of_public_intake(self):
        response=self.client.post(self.url,{'name':'Programa académico de ensayo','kind':'academic','site':self.dental.site_id},format='json')
        self.assertEqual(response.status_code,201,response.data)
        service=Service.objects.get(pk=response.data['id'])
        self.assertFalse(service.confirmed)
        self.assertIn('no recibe solicitudes',readiness(service))
        self.assertEqual(service.school,self.school)

    def test_external_space_and_atomic_invalid_request(self):
        response=self.client.post(self.url,{'name':'Práctica de ensayo','kind':'academic','external_site':'Institución externa de ensayo'},format='json')
        self.assertEqual(response.status_code,201,response.data)
        service=Service.objects.get(pk=response.data['id'])
        self.assertEqual(service.site.name,'Institución externa de ensayo')
        self.assertEqual(service.site.campus.institution_id,self.inst.pk)
        count=Site.objects.count()
        for payload in [dict(name='Inválido',kind='service',external_site='No crear'),dict(name='Inválido',kind='academic'),dict(name='Inválido',kind='academic',site=self.dental.site_id,external_site='No crear')]:
            self.assertEqual(self.client.post(self.url,payload,format='json').status_code,400)
        self.assertEqual(Site.objects.count(),count)

    def test_unauthorized_school_and_foreign_site(self):
        foreign_site=Site.objects.create(campus=Campus.objects.create(institution=self.foreign,name='Ajeno'),name='Ajena')
        self.assertEqual(self.client.post(self.url,{'name':'No crear','site':foreign_site.pk},format='json').status_code,404)
        self.client.force_authenticate(self.supervisor)
        self.assertEqual(self.client.post(self.url,{'name':'No crear','kind':'academic','external_site':'No crear'},format='json').status_code,404)

    def test_other_school_rejects_academic_creation_without_partial_site(self):
        school=School.objects.create(institution=self.inst,code='odontologia',name='Odontología')
        counts=(Site.objects.count(),Campus.objects.count(),Service.objects.count())
        response=self.client.post(f'/api/v1/schools/{school.pk}/services/',{'name':'No crear','kind':'academic','external_site':'No crear'},format='json')
        self.assertEqual(response.status_code,400)
        self.assertEqual(counts,(Site.objects.count(),Campus.objects.count(),Service.objects.count()))
