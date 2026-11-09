from django.test import TestCase,override_settings
from django.utils import timezone
from rest_framework.test import APIClient
from . import test_academic as fixtures
import uuid
from .models import School,SchoolMember,RoleAssignment,AcademicStudent,AcademicCycleReport
from .academic_assessment import build_snapshot,digest

@override_settings(MFA_REQUIRE_PRIVILEGED=False)
class StudentWorkspaceTests(TestCase):
    setUp=fixtures.AcademicTests.setUp
    payload=fixtures.AcademicTests.payload
    create=fixtures.AcademicTests.create
    def get(self,path):return self.client.get('/api/v1/academic/'+path)
    def test_identity_school_and_profile_do_not_grant_work(self):
        school=School.objects.create(institution=self.inst,code='odontologia',name='Escuela de Odontología')
        self.student.school=school;self.student.save();SchoolMember.objects.create(user=self.student_user,school=school,account_type='both',mobile='+529991234567')
        r=self.get('workspace/');self.assertEqual(r.status_code,200);self.assertFalse(r.data['can_work']);self.assertEqual(r.data['student']['school_name'],school.name)
        r=self.get('me/');self.assertEqual(r.data['student']['mobile'],'+529991234567');self.assertEqual(r.data['student']['enrollment'],'A001');self.assertEqual(r['Cache-Control'],'private, no-store')
    def test_own_records_even_with_management_and_foreign_filters(self):
        row=self.create();self.client.force_authenticate(self.director)
        AcademicStudent.objects.create(user=self.director,institution=self.inst,enrollment='DIR-01',program='Salud')
        self.assertTrue(self.get('workspace/').data['can_work']);self.assertEqual(self.get('me/practices/').data['results'],[])
        self.client.force_authenticate(self.other_user);self.assertEqual(self.get('me/practices/?student='+str(self.student.pk)).data['results'],[])
        self.client.force_authenticate(self.student_user);r=self.get('me/practices/');self.assertEqual(r.data['results'][0]['id'],row['id']);self.assertFalse(r.data['results'][0]['can_review'])
    def test_actual_work_permission_and_revocation(self):
        a=RoleAssignment.objects.create(user=self.student_user,service=self.dental,role='scheduler',starts=self.start,ends=self.end,approved_by=self.director)
        self.assertTrue(self.get('workspace/').data['can_work']);a.revoked_at=timezone.now();a.save();self.assertFalse(self.get('workspace/').data['can_work'])
    def test_empty_student_and_non_student(self):
        self.client.force_authenticate(self.other_user);r=self.get('me/');self.assertEqual(r.data['placements'],[]);self.assertEqual(r.data['states'],[])
        self.client.force_authenticate(self.stranger);self.assertIsNone(self.get('workspace/').data['student']);self.assertEqual(self.get('me/').status_code,404)
    def test_feedback_totals_and_closed_capture(self):
        row=self.create();self.client.force_authenticate(self.supervisor)
        response=self.client.post(f"/api/v1/academic/practices/{row['id']}/review/",{'version':1,'action':'return','rationale':'Precisa tu participación.'},format='json');self.assertEqual(response.status_code,200)
        self.client.force_authenticate(self.student_user);r=self.get('me/practices/?status=returned');self.assertEqual(r.data['results'][0]['feedback'],'Precisa tu participación.');self.assertEqual(self.get('me/').data['placements'][0]['validated_minutes'],0);self.assertEqual(self.get('me/').data['pending_corrections'],1)
        self.cycle.closed_at=timezone.now();self.cycle.save();self.assertFalse(self.get('me/').data['placements'][0]['can_submit']);self.assertEqual(self.get('me/').data['pending_corrections'],0)
    def test_only_closed_personal_reports(self):
        snapshot=build_snapshot(self.cycle)
        row=AcademicCycleReport.objects.create(cycle=self.cycle,client_key=uuid.uuid4(),sequence=1,source_revision=self.cycle.revision,snapshot=snapshot,digest=digest(snapshot),created_by=self.director)
        self.assertEqual(self.get('me/reports/').data['results'],[])
        row.closed_at=timezone.now();row.closed_by=self.director;row.save()
        r=self.get('me/reports/');self.assertEqual(len(r.data['results']),1);self.assertEqual(r.data['results'][0]['kind'],'individual');self.assertFalse(r.data['results'][0]['can_close'])
        self.client.force_authenticate(self.other_user);self.assertEqual(self.get('me/reports/').data['results'],[])
    def test_pagination_does_not_mix_students(self):
        from .models import AcademicPractice,AcademicPlacement
        other_placement=AcademicPlacement.objects.create(student=self.other,cycle=self.cycle,service=self.dental,supervisor=self.supervisor,group='G2',starts=self.start,ends=self.end,created_by=self.director)
        common=dict(performed_on=self.today,minutes=1,competency='Prueba',evidence_reference='Referencia')
        AcademicPractice.objects.bulk_create([AcademicPractice(placement=self.placement,client_key=uuid.uuid4(),title=str(i),**common) for i in range(55)]+[AcademicPractice(placement=other_placement,client_key=uuid.uuid4(),title='Ajeno',**common)])
        first=self.get('me/practices/');self.assertEqual(first.data['count'],55);self.assertEqual(len(first.data['results']),50)
        second=self.get('me/practices/?page=2');self.assertEqual(len(second.data['results']),5)
        self.assertTrue(all(r['student']==self.student.pk for r in first.data['results']+second.data['results']))
