from datetime import timedelta
import uuid
from django.test import TestCase,override_settings
from django.utils import timezone
from rest_framework.test import APIClient
from .test_agenda import AgendaFixture
from .models import (RoleAssignment,AppointmentRequest,AppointmentProposal,AppointmentEvent,
    SchoolMember,AcademicStudent,AcademicCycle,AcademicPlacement,AcademicPractice,Task)

@override_settings(PATIENT_PORTAL_ENABLED=True,MFA_REQUIRE_PRIVILEGED=False)
class StaffWorkspaceTests(AgendaFixture,TestCase):
    def board(self,user=None,**params):
        r=self.client_as(user or self.scheduler).get('/api/v1/staff/workspace/',params)
        self.assertEqual(r.status_code,200,r.data);return r.data
    def test_scheduler_only_own_modules_and_pending_without_sensitive_details(self):
        row=self.create();self.create(service=self.foreign_service)
        data=self.board()
        self.assertEqual([m['id'] for m in data['modules']],['pending','agenda','account'])
        self.assertEqual(data['counts']['attention'],1)
        self.assertEqual(data['results'][0]['href'],f"/solicitudes-servicio?request={row['id']}")
        for forbidden in ['patient_email','patient_phone','reason','events','internal_note']:
            self.assertNotIn(forbidden,data['results'][0])
        self.assertEqual(len(data['functions']),2)
    def test_no_roles_even_if_classified_both(self):
        SchoolMember.objects.filter(user=self.scheduler).update(account_type='both')
        self.create()
        RoleAssignment.objects.filter(user=self.scheduler).update(revoked_at=timezone.now())
        data=self.board()
        self.assertEqual([m['id'] for m in data['modules']],['pending','account'])
        self.assertEqual(data['count'],0);self.assertFalse(data['director'])
    def test_director_consults_but_does_not_inherit_scheduler_pending(self):
        self.create();data=self.board(self.director)
        self.assertTrue(data['director']);self.assertEqual(data['count'],0)
        self.assertEqual(next(m for m in data['modules'] if m['id']=='agenda')['mode'],'read')
    def test_director_school_tasks_are_not_personal_obligations(self):
        from .models import Decision
        day=timezone.localdate()
        Task.objects.create(service=self.service,owner=self.scheduler,title='Entrega ajena',state='submitted',submitted_by=self.scheduler,committed=True,deduplication_key='school-task')
        Decision.objects.create(service=self.service,requested_by=self.scheduler,title='Decisión escolar',question='Q',alternatives='A',due=day)
        self.assertEqual(self.board(self.director)['count'],0)
        RoleAssignment.objects.create(user=self.director,service=self.service,role='director',starts=day,ends=day,approved_by=self.operator)
        self.assertEqual(self.board(self.director)['count'],2)

    def test_deep_link_scoped_and_revoked(self):
        row=self.create();foreign=self.create(service=self.foreign_service)
        c=self.client_as(self.scheduler)
        url='/api/v1/staff/appointments/'
        r=c.get(url,{'request':row['id']});self.assertEqual(r.status_code,200);self.assertEqual(len(r.data['results']),1)
        self.assertEqual(c.get(url,{'request':foreign['id']}).status_code,404)
        self.assertEqual(c.get(url,{'request':'invalid'}).status_code,400)
        RoleAssignment.objects.filter(user=self.scheduler).update(revoked_at=timezone.now())
        self.assertEqual(c.get(url,{'request':row['id']}).status_code,404)
    def test_information_reply_is_once_and_moves_between_groups(self):
        row=self.action(self.create(),'request_information')
        self.assertEqual(self.board()['count'],0)
        self.assertEqual(self.board(group='waiting')['count'],1)
        self.action(row,'respond',user=self.person)
        data=self.board();self.assertEqual(data['count'],1);self.assertEqual(data['counts']['waiting'],0)
    def test_expired_proposal_becomes_pending_even_without_worker(self):
        row=self.propose(self.create())
        self.assertEqual(self.board(group='waiting')['count'],1)
        AppointmentProposal.objects.filter(request__public_id=row['id']).update(expires_at=timezone.now()-timedelta(seconds=1))
        self.assertEqual(self.board()['count'],1)
        self.assertEqual(self.board(group='waiting')['count'],0)
        self.assertEqual(AppointmentEvent.objects.filter(request__public_id=row['id'],action='expired').count(),1)
    def test_confirmed_today_then_attendance_and_done(self):
        row=self.propose(self.create());row=self.action(row,'accept',user=self.person,proposal=row['proposals'][-1]['id'])
        p=AppointmentProposal.objects.get(request__public_id=row['id'])
        p.starts=timezone.now()-timedelta(minutes=1);p.ends=timezone.now()+timedelta(minutes=30);p.save()
        data=self.board();self.assertEqual(data['results'][0]['title'],'Registrar asistencia')
        row=self.action(row,'attended');self.assertEqual(self.board()['count'],0)
    def test_resource_blocker_and_archived_service(self):
        self.create();self.resource.active=False;self.resource.save()
        self.assertEqual(self.board()['results'][0]['blocker'],'Faltan recursos de agenda')
        self.service.archived_at=timezone.now();self.service.save()
        self.assertEqual(self.board()['count'],0)
    def test_valid_and_revoked_substitution(self):
        source=RoleAssignment.objects.get(user=self.scheduler,service=self.service)
        SchoolMember.objects.create(user=self.other,school=self.school)
        RoleAssignment.objects.create(user=self.other,service=self.service,role='scheduler',starts=source.starts,ends=source.ends,approved_by=self.operator,substitutes=source)
        self.create();self.assertEqual(self.board(self.other)['count'],1)
        source.revoked_at=timezone.now();source.save()
        self.assertEqual(self.board(self.other)['count'],0)
    def test_pagination_counts_scope_and_order(self):
        from django.contrib.auth import get_user_model
        from .models import PatientProfile
        for n in range(53):
            u=get_user_model().objects.create_user(f'p{n}')
            profile=PatientProfile.objects.create(user=u,email_normalized=f'p{n}@example.invalid',phone='9991234567')
            AppointmentRequest.objects.create(service=self.service,patient=profile,client_key=uuid.uuid4(),service_slug='odontologia',site_preference='indistinta')
        data=self.board();self.assertEqual(data['count'],53);self.assertEqual(data['counts']['attention'],53)
        self.assertEqual(len(data['results']),50);self.assertEqual(len(self.board(page=2)['results']),3)
        self.assertEqual([r['created_at'] for r in data['results']],sorted(r['created_at'] for r in data['results']))
    def test_tasks_own_review_and_role_union(self):
        day=timezone.localdate();RoleAssignment.objects.create(user=self.scheduler,service=self.service,role='contributor',starts=day,ends=day,approved_by=self.operator)
        task=Task.objects.create(service=self.service,owner=self.scheduler,title='Propia',due=day-timedelta(days=1),committed=True,deduplication_key='own')
        Task.objects.create(service=self.service,owner=self.foreign,title='Ajena',committed=True,deduplication_key='foreign')
        self.create();data=self.board();self.assertEqual(data['results'][0]['id'],f'task:{task.pk}')
        self.assertEqual(data['count'],2)
        self.assertIn('tracking',[m['id'] for m in data['modules']])
    def test_supervisor_only_assigned_open_practices_and_student_identity(self):
        day=timezone.localdate();RoleAssignment.objects.create(user=self.scheduler,service=self.service,role='clinical',starts=day,ends=day,approved_by=self.operator)
        student=AcademicStudent.objects.create(user=self.person,institution=self.school.institution,school=self.school,enrollment='S01',program='CDX')
        cycle=AcademicCycle.objects.create(school=self.school,institution=self.school.institution,code='C',name='Ciclo',starts=day,ends=day,created_by=self.operator)
        p=AcademicPlacement.objects.create(student=student,cycle=cycle,service=self.service,supervisor=self.scheduler,starts=day,ends=day,created_by=self.operator)
        AcademicPractice.objects.create(placement=p,client_key=uuid.uuid4(),title='Práctica',performed_on=day,minutes=30,competency='C',evidence_reference='E')
        self.assertEqual(self.board()['count'],1)
        cycle.closed_at=timezone.now();cycle.save();self.assertEqual(self.board()['count'],0)
        self.assertEqual(self.board(self.person)['count'],0)
    def test_personal_cash_shift_not_foreign_shift(self):
        from .models import CashShift
        row=CashShift.objects.create(service=self.service,responsible=self.scheduler,assigned_by=self.operator,label='Turno',starts=timezone.now()-timedelta(hours=1),ends=timezone.now()+timedelta(hours=1),client_key=uuid.uuid4())
        CashShift.objects.create(service=self.service,responsible=self.director,assigned_by=self.operator,label='Otro turno',starts=row.starts,ends=row.ends,client_key=uuid.uuid4())
        data=self.board()
        self.assertEqual(data['count'],1);self.assertEqual(data['results'][0]['id'],f'cash:{row.pk}')
        self.assertIn('cash',[m['id'] for m in data['modules']])
        row.state='closed';row.save();self.assertEqual(self.board()['count'],0)

    def test_task_coverage_is_personal_and_disappears_with_holder(self):
        day=timezone.localdate()
        source=RoleAssignment.objects.create(user=self.scheduler,service=self.service,role='contributor',starts=day,ends=day,approved_by=self.operator)
        RoleAssignment.objects.create(user=self.other,service=self.service,role='contributor',starts=day,ends=day,approved_by=self.operator,substitutes=source)
        t=Task.objects.create(service=self.service,owner=self.scheduler,title='Cubierta',committed=True,deduplication_key='covered')
        data=self.board(self.other);self.assertEqual(data['count'],1);self.assertEqual(data['results'][0]['id'],f'task:{t.pk}')
        source.revoked_at=timezone.now();source.save()
        data=self.board(self.other);self.assertEqual(data['count'],0);self.assertEqual([m['id'] for m in data['modules']],['pending','account'])

    def test_expired_function_and_unauthenticated(self):
        RoleAssignment.objects.filter(user=self.scheduler).update(ends=timezone.localdate()-timedelta(days=1))
        self.assertEqual(self.board()['count'],0)
        self.assertIn(APIClient().get('/api/v1/staff/workspace/').status_code,[401,403])
