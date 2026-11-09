"""Authorized Excel import; run inside Django with CONFIG. No deployment or role grants."""
import json,unicodedata
from collections import Counter
from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import identify_hasher
from django.core.validators import validate_email
from django.db import transaction,connection
from core.models import School,SchoolMember,InstitutionMember,AcademicStudent,RoleAssignment,GovernanceEvent
from core.school_account_profile import mobile
from core.governance import record

def norm(s):return ' '.join(''.join(c for c in unicodedata.normalize('NFKD',s.casefold()) if not unicodedata.combining(c)).split())

def execute(config):
    assert config['authorization']=='2026-10-28:clave-pago-matricula;contacto-pendiente;password-provisional'
    User=get_user_model();actor=User.objects.get(email='gibarra@modelo.edu.mx',is_active=True,is_superuser=True)
    rows=config['rows'];assert len(rows)==1258 and len({r['username'] for r in rows})==1258
    assert Counter(r['school'] for r in rows)=={'salud':717,'odontologia':541}
    created=[];skipped=[]
    with transaction.atomic():
        with connection.cursor() as c:c.execute('SELECT pg_advisory_xact_lock(430028)')
        schools={s.code:s for s in School.objects.select_for_update().filter(institution_id=1,code__in=['salud','odontologia']).order_by('id')};assert len(schools)==2
        original={u['id']:u for u in User.objects.values()};original_members=list(SchoolMember.objects.order_by('id').values());original_students=list(AcademicStudent.objects.order_by('id').values())
        planned=[]
        for r in rows:
            assert r['username']==r['enrollment'] and r['username'].isdigit() and len(r['username'])<=60
            assert r['first_name'] and r['last_name'] and len(r['first_name'])<=150 and len(r['last_name'])<=150
            assert r['program'] and len(r['program'])<=160
            if r['email']:validate_email(r['email'])
            assert mobile(r['mobile'])==r['mobile']
            identify_hasher(r['password_hash'])
            school=schools[r['school']]
            match=User.objects.filter(username__iexact=r['username']).first()
            enrollment=AcademicStudent.objects.filter(institution_id=1,enrollment=r['enrollment']).first()
            if match:
                assert match.username==r['username'] and enrollment and enrollment.user_id==match.pk and enrollment.school_id==school.pk,'Existing identity mismatch'
                assert GovernanceEvent.objects.filter(action='school.student.imported',object_id=str(match.pk),rationale__contains=config['source_sha256']).exists(),'Existing identity needs review'
                assert SchoolMember.objects.filter(user=match,school=school,account_type='student').exists()
                skipped.append({'username':r['username'],'id':match.pk,'school':school.code});continue
            assert enrollment is None,'Enrollment collision'
            name=norm(r['last_name']+' '+r['first_name'])
            assert not any(name in (norm(u['last_name']+' '+u['first_name']),norm(u['first_name']+' '+u['last_name'])) for u in original.values()),'Existing name needs review'
            planned.append((r,school))
        if config.get('apply'):
            for r,school in planned:
                u=User.objects.create(username=r['username'],first_name=r['first_name'],last_name=r['last_name'],email=r['email'],password=r['password_hash'],is_active=True,is_staff=False,is_superuser=False)
                InstitutionMember.objects.create(user=u,institution_id=school.institution_id)
                SchoolMember.objects.create(user=u,school=school,account_type='student',mobile=r['mobile'])
                student=AcademicStudent.objects.create(user=u,school=school,institution_id=school.institution_id,enrollment=r['enrollment'],program=r['program'])
                evidence={'source':'Alumnos.xlsx','sha256':config['source_sha256'],'source_row':r['source_row'],'context':r['context'],'pending_contact':r['pending_contact'],'authorization':'Alta solicitada 28/10/2026. Clave Pago = matrícula = usuario. Excepción puntual de contacto incompleto. Sin permisos ni asignaciones automáticas.'}
                record(actor,school.institution_id,'school.student.imported',u.pk,json.dumps(evidence,ensure_ascii=False))
                created.append({'id':u.pk,'student_id':student.pk,'username':u.username,'school':school.code,'pending_contact':r['pending_contact']})
                if config.get('fail_after') and len(created)==config['fail_after']:raise RuntimeError('Intentional isolated rollback test')
        assert {u['id']:u for u in User.objects.filter(pk__in=original).values()}==original,'Original accounts changed'
        assert list(SchoolMember.objects.filter(pk__in=[r['id'] for r in original_members]).order_by('id').values())==original_members
        assert list(AcademicStudent.objects.filter(pk__in=[r['id'] for r in original_students]).order_by('id').values())==original_students
        ids=[r['id'] for r in created]
        assert not RoleAssignment.objects.filter(user_id__in=ids).exists()
        assert SchoolMember.objects.filter(user_id__in=ids).count()==len(ids)
    return {'applied':bool(config.get('apply')),'planned':len(planned),'created':created,'skipped':skipped,'original_accounts_preserved':len(original),'roles_granted':0}

if 'CONFIG' in globals():
    RESULT=execute(CONFIG)
    print(json.dumps(RESULT,ensure_ascii=False))
