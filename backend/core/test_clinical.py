import tempfile
import uuid
from datetime import datetime, time, timedelta
from pathlib import Path
from unittest.mock import patch
from zoneinfo import ZoneInfo

from cryptography.fernet import Fernet
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core import signing
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from . import clinical_storage
from .clinical_devices import SALT
from .clinical_workflow import attendance_changed
from .models import (
    AgendaResource, CalendarPerson, CalendarSession, Campus, ClinicalAttendance, ClinicalAudit, ClinicalDevice,
    ClinicalEpisode, ClinicalEstablishment, ClinicalFile, ClinicalGrant, ClinicalPolicy, Institution,
    MFADevice, ResourceOpening, RoleAssignment, School, SchoolMember, Service, Site,
)


@override_settings(CLINICAL_ENABLED=True, PATIENT_PORTAL_ENABLED=True, MFA_REQUIRE_PRIVILEGED=False,
    CLINICAL_STORAGE_KEY=Fernet.generate_key().decode(), CLINICAL_DEVICE_PROOF_KEY='synthetic-proof')
class ClinicalTests(TestCase):
    def setUp(self):
        self.now = timezone.now()
        self.today = timezone.localdate()
        self.start = self.today - timedelta(days=1)
        self.end = self.today + timedelta(days=30)
        self.institution = Institution.objects.create(name='Universidad sintética')
        self.school = School.objects.create(institution=self.institution, code='salud', name='Salud')
        self.dental = School.objects.create(institution=self.institution, code='odontologia', name='Odontología')
        campus = Campus.objects.create(institution=self.institution, name='Campus sintético')
        self.site = Site.objects.create(campus=campus, name='Sede sintética')
        self.service = Service.objects.create(site=self.site, school=self.school, name='Fisioterapia', confirmed=True)
        self.sport = Service.objects.create(site=self.site, school=self.school, name='Readaptación Deportiva', confirmed=True)
        self.foreign = Service.objects.create(site=self.site, school=self.dental, name='Dental', confirmed=True)
        self.supervisor = self.make_user('supervisor')
        self.trainee = self.make_user('trainee')
        self.administrator = self.make_user('archive')
        self.reviewer = self.make_user('reviewer')
        self.scheduler = self.make_user('scheduler')
        self.approver = self.make_user('approver')
        self.establishment = ClinicalEstablishment.objects.create(school=self.school, code='sintetico', name='Clínica', address='Domicilio ficticio')
        self.policy = self.create_policy(self.service, 'physiotherapy')
        self.sport_policy = self.create_policy(self.sport, 'readaptation')
        self.foreign_policy = self.create_policy(self.foreign, 'coordination')
        self.trainee_grant = self.grant(self.trainee, self.policy, 'trainee')
        self.grant(self.supervisor, self.policy, 'professional')
        self.grant(self.supervisor, self.sport_policy, 'professional')
        self.grant(self.administrator, self.policy, 'archive')
        self.grant(self.reviewer, self.policy, 'reviewer')
        self.resource = AgendaResource.objects.create(school=self.school, site=self.site, name='Camilla', kind='room')
        self.resource.services.add(self.service,self.sport)
        for service in [self.service,self.sport]:
            RoleAssignment.objects.create(user=self.scheduler, approved_by=self.approver,
                service=service, role='scheduler', starts=self.start, ends=self.end)
        for day in range(7):
            ResourceOpening.objects.create(resource=self.resource, weekday=day, starts=time(8), ends=time(18))
        self.person = CalendarPerson.objects.create(school=self.school, first_name='Paciente', last_name='Sintético',
            no_contact=True, created_by=self.scheduler)
        private = tempfile.TemporaryDirectory(prefix='clinical-test-')
        self.addCleanup(private.cleanup)
        setting = override_settings(CLINICAL_STORAGE=Path(private.name))
        setting.enable()
        self.addCleanup(setting.disable)
        self.client = self.as_user(self.supervisor)

    def make_user(self, name):
        user = get_user_model().objects.create_user(name)
        SchoolMember.objects.create(school=self.school,user=user)
        MFADevice.objects.create(user=user,enabled=True)
        return user

    def as_user(self, user, verified=True):
        client = APIClient()
        client.force_login(user)
        if verified:
            session = client.session
            session['mfa_verified_at'] = timezone.now().timestamp()
            session['mfa_generation'] = 0
            session.save()
        return client

    def create_policy(self, service, specialty):
        return ClinicalPolicy.objects.create(establishment=self.establishment, service=service, site=self.site,
            specialty=specialty, version='test-1', approved_by=self.approver, approved_at=self.now,
            enabled=True, coordination=True,
            documents={key:{'version':'test-1','text':f'Texto sintético {key}'} for key in
                ['rules','privacy','treatment','media','teaching']},
            rules={'signature':'supervised_pilot','absence_threshold':3,'travel_minutes':{str(self.site.pk):{str(self.site.pk):15}}})

    def grant(self, user, policy, role):
        return ClinicalGrant.objects.create(policy=policy,user=user,role=role,starts=self.start,ends=self.end,approved_by=self.approver)

    def response(self, client, method, path, data=None, code=200, **headers):
        call = getattr(client, method)
        response = call('/api/v1/' + path, data, format='json', **headers) if data is not None else call('/api/v1/' + path, **headers)
        self.assertEqual(response.status_code, code, getattr(response,'data', str(response)))
        return response

    def appointment(self, service=None, starts=None, status='attended', person=None):
        start = starts or self.now - timedelta(hours=2)
        session = CalendarSession.objects.create(person=person or self.person, service=service or self.service, site=self.site,
            starts=start, ends=start+timedelta(hours=1), status=status, origin='in_person', created_by=self.scheduler)
        return session

    def open_case(self, service=None):
        appointment = self.appointment(service)
        data = {'session': str(appointment.public_id), 'request_key': str(uuid.uuid4())}
        episode = self.response(self.client, 'post', 'clinical/episodes/', data, 201).data
        repeated = self.response(self.client, 'post', 'clinical/episodes/', data).data
        self.assertEqual(episode['id'], repeated['id'])
        return f'clinical/episodes/{episode["id"]}/', episode, appointment

    def intake(self, path, age=24):
        identity = {'age': age, 'sex':'Registrado', 'address':'Domicilio sintético', 'informant':'Paciente'}
        current = self.response(self.client, 'get', path).data
        return self.response(self.client, 'patch', path, {'revision':current['revision'],'identity_revision':current['identity_revision'],'identity':identity,'intake':{
            'complaint':'Limitación sintética','pain':'no','pain_details':'Se descarta el detalle','screening':'continue',
        }})

    def authorization(self, path, purpose, decision='accepted'):
        row = self.response(self.client,'get',path).data
        self.response(self.client,'post',path+'authorizations/',{'purpose':purpose,'decision':decision,
            'document_version':'test-1','signed_by':'Paciente Sintético','capacity':'patient','evidence':'Formato de ensayo',
            'revision':row['revision']},201)

    def note(self, path, client=None, **changes):
        content = {'subjective':'S','objective':'O','analysis':'A','plan':'P','prognosis':'Pronóstico',
            'goals':'Meta','protocol':'Protocolo','progression':'Criterio',
            'measurements':[{'scale':'Rango','version':'1','unit':'grados','value':'0'}]}
        value = {'care_at':self.now.isoformat(),'kind':'assessment','request_key':str(uuid.uuid4()),'data':content}
        value.update(changes)
        return self.response(client or self.client,'post',path+'notes/',value,201).data

    def supervise(self, path, note, author=None):
        review = path + f'notes/{note["id"]}/review/'
        submitted = self.response(author or self.client,'post',review,{'revision':note['revision'],'action':'submit'}).data
        return self.response(self.client,'post',review,{'revision':submitted['revision'],'action':'sign'}).data

    def test_staff_assigns_trainee_validates_two_service_notes_and_preserves_original(self):
        path, episode, session = self.open_case()
        self.intake(path)
        self.assertEqual(self.response(self.client,'get',path).data['intake']['pain_details'],'')
        for purpose in ('rules','privacy','treatment'):
            self.authorization(path,purpose)
        trainee = self.as_user(self.trainee)
        self.response(trainee,'get',path,code=404)
        self.response(self.client,'post',path+'team/',{'grant':self.trainee_grant.pk,'action':'assign'})
        draft = self.note(path,trainee,session=str(session.public_id))
        signed = self.supervise(path,draft,trainee)
        self.assertEqual(signed['signer'],'supervisor')
        self.assertEqual(signed['snapshot']['author']['name'],'trainee')
        self.response(trainee,'patch',path+f'notes/{draft["id"]}/',{'revision':signed['revision'],'data':{}},403)
        adendum = self.note(path,kind='amendment',amendment_of=draft['id'])
        self.assertEqual(self.supervise(path,adendum)['status'],'signed')
        sport_path, sport, _ = self.open_case(self.sport)
        self.assertEqual(sport['folio'],episode['folio'])
        self.intake(sport_path)
        for purpose in ('rules','privacy','treatment'):
            self.authorization(sport_path,purpose)
        second = self.note(sport_path)
        self.supervise(sport_path,second)
        other = self.response(trainee,'get',path+'coordination/').data
        self.assertEqual(other['services'],[{'service':self.sport.name,'active':True,'appointments':[]}])
        self.trainee_grant.revoked_at = timezone.now()
        self.trainee_grant.save()
        self.response(trainee,'get',path+'coordination/',code=404)

    def test_privileges_mfa_and_minors(self):
        path, _, _ = self.open_case()
        self.response(self.as_user(self.scheduler),'get',path,code=404)
        self.response(self.as_user(self.supervisor,False),'get',path,code=403)
        self.response(self.client,'patch',path,{'revision':1,'identity_revision':1,'identity':{'age':15,'sex':'Registrado',
            'address':'Domicilio','informant':'Tutor'}},400)
        self.response(self.client,'patch',path,{'revision':1,'identity_revision':1,'identity':{'age':15,'sex':'Registrado',
            'address':'Domicilio','informant':'Tutor','representative':'Tutor Sintético','representation_evidence':'Cotejada'}},200)
        self.response(self.client,'post',path+'authorizations/',{'purpose':'rules','decision':'accepted','document_version':'test-1',
            'signed_by':'Paciente','capacity':'patient','evidence':'Documento','revision':2},400)

    def send_file(self, client, base, item, raw, headers=None):
        headers = headers or {}
        upload = lambda: SimpleUploadedFile('bloque',raw)
        for _ in range(2):
            reply = client.put('/api/v1/' + base + f'{item["id"]}/chunks/0/',{'chunk':upload()},format='multipart',**headers)
            self.assertEqual(reply.status_code,200,reply.data)
        response = self.response(client,'post',base+f'{item["id"]}/finish/',{},**headers)
        self.assertEqual(response.data['status'],'quarantine')
        return response.data

    def test_graphic_attachment_managed_chunk_quarantine_review_and_revocation(self):
        path, _, _ = self.open_case()
        self.intake(path)
        self.authorization(path,'media')
        draft = self.note(path)
        base = path+'files/'
        raw = b'\xff\xd8\xff' + b'test only'
        parameters = {'category':'photo','request_key':str(uuid.uuid4()),'name':'foto.jpg','description':'Progreso funcional',
            'size':len(raw),'note':draft['id']}
        self.response(self.client,'post',base,parameters,403)
        enrolled = ClinicalDevice.objects.create(user=self.supervisor,school=self.school,external_id='synthetic',
            platform='ios',ownership='personal',approved_by=self.approver)
        proof = signing.dumps({'device':str(enrolled.public_id),'user':self.supervisor.pk,'school':self.school.pk},
            key='synthetic-proof',salt=SALT)
        header = {'HTTP_X_CLINICAL_DEVICE_PROOF':proof}
        item = self.response(self.client,'post',base,parameters,201,**header).data
        self.send_file(self.client,base,item,raw,header)
        row = ClinicalFile.objects.get(public_id=item['id'])
        self.assertNotIn(raw,(clinical_storage.attachment_dir(row)/'0').read_bytes())
        url = base+f'{item["id"]}/content/'
        self.response(self.client,'get',url,code=404)
        with patch('core.management.commands.inspect_clinical_files.inspect',return_value={'status':'review','format':'jpg'}):
            call_command('inspect_clinical_files')
        self.response(self.client,'post',base+f'{item["id"]}/review/',{'action':'approve'})
        stream = self.response(self.client,'get',url,code=206,HTTP_RANGE='bytes=1-4')
        self.assertEqual(b''.join(stream.streaming_content),raw[1:5])
        self.assertIn('no-store',stream['Cache-Control'])
        self.response(self.as_user(self.scheduler),'get',url,code=404)
        enrolled.revoked_at = timezone.now()
        enrolled.save()
        self.response(self.client,'post',base,{**parameters,'request_key':str(uuid.uuid4())},403,**header)

    def test_paper_requires_second_reviewer_and_full_index(self):
        archive, reviewer = self.as_user(self.administrator), self.as_user(self.reviewer)
        item = self.response(archive,'post','clinical/episodes/',{'source':'paper','person':self.person.pk,
            'policy':self.policy.pk,'request_key':str(uuid.uuid4())},201).data
        path = f'clinical/episodes/{item["id"]}/'
        self.response(archive,'patch',path,{'revision':1,'identity_revision':1,'identity':{'age':60,'sex':'Registrado',
            'address':'Domicilio','informant':'Datos del legajo'}})
        raw = b'%PDF-1.4\nsynthetic'
        base = path+'files/'
        item = self.response(archive,'post',base,{'category':'paper','request_key':str(uuid.uuid4()),'name':'legajo.pdf',
            'description':'Volumen original','size':len(raw),'legacy':{'legacy_folio':'antiguo-1','series':'serie 1',
                'location':'Archivo','volume':'1','expected_pages':2,'active_case':True,'batch':'archivo-prueba'}},201).data
        self.send_file(archive,base,item,raw)
        with patch('core.management.commands.inspect_clinical_files.inspect',return_value={'status':'review','format':'pdf','pages':2}):
            call_command('inspect_clinical_files')
        review = base+item['id']+'/review/'
        one = {'first_page':1,'last_page':1,'kind':'Valoración','signature':'visible'}
        self.response(archive,'post',review,{'action':'approve','index':[one]},404)
        self.response(reviewer,'post',review,{'action':'approve','index':[one]},400)
        self.response(reviewer,'post',review,{'action':'approve','index':[one,{**one,'first_page':2,'last_page':2}]})
        self.assertEqual(self.response(reviewer,'get',path).data['status'],'archived')
        manifest = self.response(reviewer,'get','clinical/archive/manifest/?batch=archivo-prueba').data
        self.assertEqual((manifest['records'],manifest['observed_pages'],manifest['approved_volumes']),(1,2,1))
        digital, _, _ = self.open_case()
        details = self.response(self.client,'get',digital).data
        self.assertEqual([file['id'] for file in details['historical_files']],[item['id']])
        self.response(self.client,'post',digital+'historical-continuity/',{'revision':details['revision'],
            'document':item['id'],'page':1,'assessment':'Referencia funcional','precautions':'Sin dato asentado',
            'plan':'Plan registrado','progress':'Mejoría referida','scope':'Constancia conservada'})
        self.assertEqual(self.response(self.client,'get',digital).data['historical_continuity'][0]['page'],1)

    def test_schedule_day_priority_and_redacted_school_access(self):
        path, _, _ = self.open_case()
        zone = ZoneInfo(self.site.timezone)
        other = datetime.combine(self.today+timedelta(days=3),time(10),zone)
        self.appointment(self.sport, other,'confirmed')
        self.appointment(self.foreign, other+timedelta(days=1),'confirmed',
            person=CalendarPerson.objects.create(school=self.dental,first_name='Otra',last_name='Persona',created_by=self.approver))
        url = f'clinical/coordination/people/{self.person.pk}/services/{self.service.pk}/sites/{self.site.pk}/'
        scheduler = self.as_user(self.scheduler)
        read = self.response(scheduler,'get',url).data
        self.assertEqual(read['services'],[])
        self.assertEqual(len(read['busy']),1)
        identified = self.response(self.client,'get',path+'coordination/').data
        self.assertEqual(identified['services'][0]['service'],self.sport.name)
        data = {'resources':[self.resource.pk],'starting_on':other.date().isoformat(),'duration':45}
        proposals = self.response(scheduler,'post',url+'suggestions/',data).data['results']
        self.assertTrue(proposals)
        self.assertTrue(all(slot['starts'].astimezone(zone).date() > other.date() for slot in proposals))
        candidate=other+timedelta(hours=2)
        booking = {'service':self.service.pk,'person':self.person.pk,'site':self.site.pk,'resources':[self.resource.pk],
            'client_key':str(uuid.uuid4()),'origin':'in_person','slots':[{'starts':candidate.isoformat(),
                'ends':(candidate+timedelta(minutes=45)).isoformat()}]}
        self.response(scheduler,'post','staff/calendar/bookings/',booking,409)
        self.response(scheduler,'post','staff/calendar/bookings/',{**booking,'same_day_requested':True},201)

        anchor = CalendarSession.objects.get(service=self.sport,status='confirmed')
        earlier = other - timedelta(hours=2)
        request = {**booking,'client_key':str(uuid.uuid4()),'same_day_requested':True,
            'clinical_order':{'after':str(anchor.public_id)},
            'slots':[{'starts':earlier.isoformat(),'ends':(earlier+timedelta(minutes=45)).isoformat()}]}
        self.response(scheduler,'post','staff/calendar/bookings/',request,409)

    def test_third_absence_records_one_administrative_discharge_and_correction(self):
        path, episode, _ = self.open_case()
        model = ClinicalEpisode.objects.get(public_id=episode['id'])
        model.status = 'active'
        model.save()
        for _ in range(3):
            appointment = self.appointment(status='confirmed')
            ClinicalAttendance.objects.create(episode=model,session=appointment)
            appointment.status = 'absent'
            appointment.save()
            attendance_changed(appointment,self.scheduler,'confirmed')
        model.refresh_from_db()
        self.assertEqual(model.status,'administrative')
        self.assertEqual(ClinicalAudit.objects.filter(episode=model,action='attendance.administrative_discharge').count(),1)
        appointment.status = 'attended'
        appointment.save()
        attendance_changed(appointment,self.scheduler,'absent')
        self.assertTrue(ClinicalAudit.objects.filter(episode=model,action='attendance.discharge_review_required').exists())

    def test_real_policy_requires_approvals_and_original_from_current_version(self):
        from io import StringIO

        from core.clinical_access import LIVE_APPROVALS
        from core.clinical_workflow import content_digest, paper_content
        from .models import ClinicalNote

        original = self.appointment()
        ready = 'clinical/appointments/ready/'
        post = {'session':str(original.public_id),'request_key':str(uuid.uuid4())}
        other = self.appointment(service=self.foreign)
        self.assertEqual([row['id'] for row in self.response(self.client,'get',ready).data['results']],[str(original.public_id)])
        self.assertEqual(self.response(self.as_user(self.scheduler),'get',ready).data['results'],[])
        with override_settings(CLINICAL_REAL_CASES_ENABLED=True):
            self.response(self.client,'post','clinical/episodes/',post,404)
            self.policy.rules={**self.policy.rules,'signature':'paper_original'}
            self.policy.save(update_fields=['rules'])
            self.response(self.client,'post','clinical/episodes/',post,400)
            self.policy.rules['live_approvals']={item:f'Acta sintética {item}' for item in LIVE_APPROVALS}
            self.policy.save(update_fields=['rules'])
        self.response(self.client,'post','clinical/episodes/',post,400)
        with override_settings(CLINICAL_REAL_CASES_ENABLED=True):
            self.response(self.client,'post','clinical/episodes/',{**post,'session':str(other.public_id)},404)
            result = self.response(self.client,'post','clinical/episodes/',post,201).data
            path = f'clinical/episodes/{result["id"]}/'
            self.assertEqual(self.response(self.client,'get',ready).data['results'],[])
            self.intake(path)
            for purpose in ('rules','privacy','treatment'):
                self.authorization(path,purpose)
            note = self.note(path,session=str(original.public_id))
            base = path+f'notes/{note["id"]}/'
            review = self.response(self.client,'post',base+'review/',{'revision':note['revision'],'action':'submit'}).data
            confirm = {'revision':review['revision'],'action':'sign'}
            self.response(self.client,'post',base+'review/',confirm,400)
            row = ClinicalNote.objects.get(public_id=note['id'])
            code = content_digest(paper_content(row,self.supervisor))[:12]
            sheet = self.response(self.client,'get',base+'paper/')
            self.assertContains(sheet,code.upper())
            self.assertIn('no-store',sheet['Cache-Control'])
            self.response(self.as_user(self.scheduler),'get',base+'paper/',code=404)
            evidence = {'paper_reference':'Original sintético bajo custodia', 'paper_signed_on':self.today.isoformat(),
                'paper_compared':True}
            self.response(self.client,'post',base+'review/',{**confirm,**evidence,'paper_code':'000000000000'},400)
            details = self.response(self.client,'get',path).data
            self.response(self.client,'patch',path,{'revision':details['revision'],
                'intake':{**details['intake'],'functional_goal':'Meta con ajuste antes de firmar'}})
            self.response(self.client,'post',base+'review/',{**confirm,**evidence,'paper_code':code},400)
            row.refresh_from_db()
            code = content_digest(paper_content(row,self.supervisor))[:12]
            signed = self.response(self.client,'post',base+'review/',{**confirm,**evidence,'paper_code':code}).data
            self.assertEqual(signed['snapshot']['signature_method'],'paper_original')
            self.assertEqual(signed['snapshot']['paper']['reference'],evidence['paper_reference'])
            self.assertEqual(self.response(self.client,'get',path).data['status'],'active')
            output = StringIO()
            call_command('check_clinical_pilot',self.policy.pk,stdout=output)
            self.assertIn('"ready": true',output.getvalue())
            output = StringIO()
            call_command('clinical_pilot_summary',self.policy.pk,'--from',self.today.isoformat(),
                '--through',self.today.isoformat(),stdout=output)
            import json
            metrics=json.loads(output.getvalue())
            self.assertEqual((metrics['cases_opened'],metrics['intakes_completed'],metrics['paper_originals_compared']),(1,1,1))
            self.assertNotIn('Paciente Sintético',output.getvalue())
