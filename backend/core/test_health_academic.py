from datetime import timedelta
from django.test import TestCase, override_settings
from django.utils import timezone
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from .test_academic import AcademicTests
from .models import School, SchoolMember, RoleAssignment, AcademicPlacement, Service, InstitutionalService
from .health_academic import services, student_roles
from .academic import can_review, placements
from .staff_workspace import capabilities
from .student_workspace import context

@override_settings(MFA_REQUIRE_PRIVILEGED=False)
class HealthAcademicTests(TestCase):
    def setUp(self):
        AcademicTests.setUp(self)
        self.school=School.objects.create(institution=self.inst,code='salud',name='Escuela de Salud')
        for model in (self.dental,self.physio,self.cycle,self.student,self.other):
            model.school=self.school;model.save()
        for user in (self.director,self.supervisor,self.student_user,self.other_user):SchoolMember.objects.create(user=user,school=self.school)
        self.assignment.role='health_advisor';self.assignment.save()
        self.coordinator=get_user_model().objects.create_user('health-coord')
        SchoolMember.objects.create(user=self.coordinator,school=self.school)
        self.coord=RoleAssignment.objects.create(user=self.coordinator,service=self.dental,role='health_coordinator',starts=self.start,ends=self.end,approved_by=self.director)
    def api(self,user):
        c=APIClient();c.force_authenticate(user);return c
    def test_advisor_reviews_only_assigned_students_and_no_clinical_scope(self):
        from .access import scopes
        self.assertTrue(can_review(self.supervisor,self.placement))
        self.assertNotIn(self.dental.pk,scopes(self.supervisor,{'clinical','scheduler'}))
        other=AcademicPlacement.objects.create(student=self.other,cycle=self.cycle,service=self.dental,supervisor=self.director,group='Other',starts=self.start,ends=self.end,created_by=self.director)
        self.assertNotIn(other.pk,placements(self.supervisor).values_list('pk',flat=True))
        self.assignment.revoked_at=timezone.now();self.assignment.save()
        self.assertFalse(can_review(self.supervisor,self.placement))
    def test_coordinator_limited_service_and_cannot_evaluate(self):
        c=self.api(self.coordinator)
        options=c.get('/api/v1/academic/options/').data
        self.assertEqual([s['id'] for s in options['services']],[self.dental.pk])
        payload={'student':self.other.pk,'cycle':self.cycle.pk,'service':self.dental.pk,'supervisor':self.supervisor.pk,'group':'G2','starts':str(self.start),'ends':str(self.end)}
        self.assertEqual(c.post('/api/v1/academic/placements/',payload,format='json').status_code,201)
        self.assertEqual(c.post('/api/v1/academic/placements/',{**payload,'service':self.physio.pk},format='json').status_code,403)
        self.assertFalse(can_review(self.coordinator,self.placement))
        from .models import AcademicPractice
        import uuid
        practice=AcademicPractice.objects.create(placement=self.placement,client_key=uuid.uuid4(),title='Ensayo',performed_on=self.today,minutes=30,competency='Ensayo',evidence_reference='Bitácora')
        for action in ['validate','void']:
            self.assertEqual(c.post(f'/api/v1/academic/practices/{practice.pk}/review/',{'action':action,'version':1,'rationale':'No corresponde al Coordinador'},format='json').status_code,403)
        self.assertEqual(c.post('/api/v1/academic/cycles/',{'institution':self.inst.pk,'school':self.school.pk,'code':'X','name':'X','starts':str(self.start),'ends':str(self.end)},format='json').status_code,403)
        self.coord.revoked_at=timezone.now();self.coord.save()
        self.assertEqual(c.get('/api/v1/academic/placements/').data['count'],0)
    def test_health_roles_do_not_grant_foreign_school_or_nonacademic_modules(self):
        modules={m['id'] for m in capabilities(self.coordinator)['modules']}
        self.assertEqual(modules,{'pending','academic','assessment','account'})
        school=School.objects.create(institution=self.inst,code='odontologia',name='Odontología')
        self.dental.school=school;self.dental.save()
        self.assertFalse(services(self.coordinator,'health_coordinator').exists())
        self.assertFalse(can_review(self.supervisor,self.placement))
    def test_student_stage_preserves_own_workspace_and_cannot_review(self):
        RoleAssignment.objects.create(user=self.student_user,service=self.dental,role='health_intern',starts=self.start,ends=self.end,approved_by=self.director)
        self.assertEqual(student_roles(self.student_user),['Pasante'])
        self.assertFalse(context(self.student_user)['can_work'])
        self.assertFalse(can_review(self.student_user,self.placement))
        self.assertEqual(self.api(self.student_user).get('/api/v1/academic/students/').data['count'],1)
    def test_role_creation_validates_school_student_and_overlapping_stage(self):
        c=self.api(self.director)
        payload={'user':self.student_user.pk,'service':self.dental.pk,'role':'health_trainee','starts':str(self.start),'ends':str(self.end),'rationale':'Asignación institucional de ensayo'}
        url='/api/v1/administration/assignments/'
        self.assertEqual(c.post(url,payload,format='json').status_code,201)
        self.assertEqual(c.post(url,{**payload,'role':'health_intern'},format='json').status_code,400)
        self.assertEqual(c.post(url,{**payload,'user':self.supervisor.pk},format='json').status_code,400)
        self.dental.school=School.objects.create(institution=self.inst,code='odontologia',name='Odontología');self.dental.save()
        SchoolMember.objects.create(user=self.student_user,school=self.dental.school)
        self.assertEqual(c.post(url,{**payload,'role':'health_advisor'},format='json').status_code,400)
    def test_revoked_parent_and_expired_advisor_cannot_review(self):
        self.assignment.ends=self.today-timedelta(days=1);self.assignment.save()
        self.assertFalse(can_review(self.supervisor,self.placement))
        self.assignment.ends=self.end;self.assignment.save()
        parent=RoleAssignment.objects.create(user=self.director,service=self.dental,role='health_advisor',starts=self.start,ends=self.end,approved_by=self.approver,revoked_at=timezone.now())
        self.assignment.substitutes=parent;self.assignment.save()
        self.assertFalse(can_review(self.supervisor,self.placement))
    def test_catalog_dry_run_idempotence_and_preservation(self):
        from django.core.management import call_command
        from io import StringIO
        from .management.commands.configure_health_units import COMMUNITY,PHYSIO,EXTERNAL
        for code,service in [('modelo-clinica-fisioterapia',self.physio),('modelo-usc-casita',self.dental),('modelo-atencion-comunitaria-casita',Service.objects.create(name='Atención Comunitaria · La Casita',school=self.school,site=self.dental.site))]:
            InstitutionalService.objects.create(code=code,service=service,public_name=service.name,description='Original',audience='general',source_url='https://example.invalid',source_checked_on=self.today,source_sha256='a'*64)
        site=self.dental.site;site.name='La Casita';site.save()
        options={'school':self.school.pk,'campus':site.campus_id,'actor':self.director.username,'stdout':StringIO()}
        call_command('configure_health_units',**options)
        self.physio.refresh_from_db();self.assertEqual(self.physio.name,'Fisioterapia')
        original_assignments=RoleAssignment.objects.count()
        call_command('configure_health_units',apply=True,**options)
        count=Service.objects.count();call_command('configure_health_units',apply=True,**options)
        self.assertEqual(Service.objects.count(),count)
        self.assertEqual(RoleAssignment.objects.count(),original_assignments)
        self.physio.refresh_from_db();self.assertEqual(self.physio.name,PHYSIO);self.assertTrue(self.physio.confirmed)
        self.assertEqual(Service.objects.filter(name__in=EXTERNAL,kind='academic',confirmed=False).count(),2)
        self.assertTrue(Service.objects.filter(name='Nutrición · '+COMMUNITY,confirmed=False,public_slug='nutricion').exists())
