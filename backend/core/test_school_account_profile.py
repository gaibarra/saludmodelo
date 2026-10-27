from django.contrib.auth import get_user_model
from .test_school_users import SchoolAccountTests
from .models import SchoolMember,AcademicStudent,RoleAssignment,School

class SchoolProfileTests(SchoolAccountTests):
    def payload(self,**extra):
        return dict(institution=self.inst.pk,username='new-student',first_name='Ána',last_name='Álvarez',password='Cuenta-prueba-987!',account_type='student',email='ana@example.invalid',mobile='999 123-4567',enrollment='s001',program='Salud')|extra
    def create(self,**extra):
        return self.client.post(f'/api/v1/schools/{self.school.pk}/users/',self.payload(**extra),format='json')
    def test_atomic_student_and_both(self):
        for kind in ['student','both']:
            r=self.create(username=kind,enrollment=kind,account_type=kind)
            self.assertEqual(r.status_code,201,r.data)
            m=SchoolMember.objects.get(user_id=r.data['id']);self.assertEqual(m.account_type,kind);self.assertEqual(m.mobile,'+529991234567')
            s=AcademicStudent.objects.get(user_id=m.user_id);self.assertEqual(s.school,self.school)
            self.assertFalse(RoleAssignment.objects.filter(user_id=m.user_id).exists())
            self.assertFalse(m.user.is_staff)
    def test_collaborator_without_contact(self):
        r=self.create(account_type='collaborator',email='',mobile='',enrollment='',program='');self.assertEqual(r.status_code,201,r.data)
        self.assertFalse(AcademicStudent.objects.filter(user_id=r.data['id']).exists())
    def test_failures_leave_no_account(self):
        for fields in [{'email':''},{'mobile':''},{'enrollment':''},{'program':''},{'mobile':'abc'},{'email':'invalid'},{'account_type':'root'}]:
            with self.subTest(fields=fields):
                r=self.create(**fields);self.assertEqual(r.status_code,400,r.data);self.assertFalse(get_user_model().objects.filter(username='new-student').exists())
        self.create(username='occupied')
        r=self.create();self.assertEqual(r.status_code,400,r.data);self.assertFalse(get_user_model().objects.filter(username='new-student').exists())
        self.assertEqual(self.create(username='OCCUPIED',enrollment='different').status_code,400)
    def test_edit_add_student_and_cannot_remove(self):
        payload=self.edit(account_type='both',mobile='+34 612-345-678',enrollment='e01',program='Salud')
        r=self.client.patch(self.url,payload,format='json');self.assertEqual(r.status_code,200,r.data)
        self.assertEqual(r.data['mobile'],'+34612345678');self.assertTrue(r.data['has_student'])
        self.assertEqual(self.client.patch(self.url,payload,format='json').status_code,409)
        self.assertEqual(self.client.patch(self.url,self.edit(account_type='collaborator'),format='json').status_code,400)
        self.assertEqual(self.client.patch(self.url,self.edit(mobile=''),format='json').status_code,400)
        self.assertEqual(self.client.patch(self.url,self.edit(account_type='student'),format='json').status_code,200)
    def test_membership_change_invalidates_revision(self):
        payload=self.edit();SchoolMember.objects.filter(user=self.user).update(mobile='+529991234567')
        self.assertEqual(self.client.patch(self.url,payload,format='json').status_code,409)
    def test_existing_incomplete_student_name_and_deactivation(self):
        AcademicStudent.objects.create(user=self.user,school=self.school,institution=self.inst,enrollment='existing',program='Salud')
        SchoolMember.objects.filter(user=self.user).update(account_type='student')
        self.assertEqual(self.client.patch(self.url,self.edit(first_name='Corregido'),format='json').status_code,200)
        r=self.client.delete(self.url,{'version':self.value()['version'],'rationale':'Baja solicitada'},format='json');self.assertEqual(r.status_code,200)
    def test_academic_registration_updates_contact_and_both(self):
        SchoolMember.objects.filter(user=self.user).update(account_type='collaborator')
        p=dict(institution=self.inst.pk,school=self.school.pk,user=self.user.pk,enrollment='A01',program='Salud',email='new@example.invalid',mobile='9991234567',account_version=self.value()['version'])
        self.assertEqual(self.client.post('/api/v1/academic/students/',{**p,'account_version':'stale'},format='json').status_code,409)
        r=self.client.post('/api/v1/academic/students/',p,format='json');self.assertEqual(r.status_code,201,r.data)
        self.assertEqual(self.value()['account_type'],'both');self.assertEqual(self.value()['email'],'new@example.invalid')
        self.assertEqual(self.client.post('/api/v1/academic/students/',p,format='json').status_code,409)
    def test_shared_account_cannot_be_changed_by_academic_route(self):
        SchoolMember.objects.create(user=self.user,school=self.other)
        p=dict(institution=self.inst.pk,school=self.school.pk,user=self.user.pk,enrollment='A01',program='Salud',email='new@example.invalid',mobile='9991234567')
        self.assertEqual(self.client.post('/api/v1/academic/students/',p,format='json').status_code,403)
        self.assertFalse(AcademicStudent.objects.filter(user=self.user).exists())
    def test_type_filter_and_contact_not_unique(self):
        self.create();self.assertEqual(self.create(username='second',enrollment='s002').status_code,201)
        r=self.client.get(self.base,{'account_type':'student'});self.assertEqual(r.data['count'],2)
        self.assertEqual(self.client.get(self.base,{'account_type':'unclassified'}).data['count'],1)
    def test_migration_classifies_only_matching_school(self):
        import importlib
        from django.apps import apps
        fn=importlib.import_module('core.migrations.0050_school_account_profile').classify_students
        AcademicStudent.objects.create(user=self.user,school=self.school,institution=self.inst,enrollment='m001',program='Salud')
        SchoolMember.objects.create(user=self.user,school=self.other)
        fn(apps,None)
        self.assertEqual(SchoolMember.objects.get(user=self.user,school=self.school).account_type,'student')
        self.assertEqual(SchoolMember.objects.get(user=self.user,school=self.other).account_type,'unclassified')
