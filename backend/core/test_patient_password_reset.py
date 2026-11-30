from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from cryptography.fernet import Fernet
from django.contrib.auth import get_user_model
from django.core import mail
from django.core.cache import cache
from django.db import connections
from django.test import Client, TestCase, TransactionTestCase, override_settings
from django.utils import timezone
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

from .models import Institution, InstitutionMember, PatientPasswordMail, PatientProfile, SecurityEvent
from .patient_password_reset import PatientResetTokenGenerator, process_mail, token_generator
from .patient_password_reset_views import REQUEST_MESSAGE

SESSION = '/api/v1/public/session/'
REQUEST = '/api/v1/public/password-reset/request/'
CONFIRM = '/api/v1/public/password-reset/confirm/'
OLD_PASSWORD = 'vieja-ensayo-puerta-504'
NEW_PASSWORD = 'nueva-ensayo-rama-138'
RECOVERY = override_settings(
    PATIENT_PORTAL_ENABLED=True,
    PATIENT_PASSWORD_RESET_ENABLED=True,
    PATIENT_PASSWORD_RESET_KEY=Fernet.generate_key().decode(),
    PATIENT_PASSWORD_RESET_ORIGIN='https://portal.example.invalid',
    PATIENT_PASSWORD_RESET_SUPPORT_URL='https://soporte.example.invalid/',
    PATIENT_PASSWORD_RESET_PROXY_HOPS=0,
    EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend',
    PATIENT_PASSWORD_SMTP_HOST='smtp.example.invalid',
    PATIENT_PASSWORD_SMTP_USER='buzon',
    PATIENT_PASSWORD_SMTP_PASSWORD='solo-ensayo',
    PATIENT_PASSWORD_SMTP_FROM='portal@example.invalid',
)


def patient():
    user = get_user_model().objects.create_user(
        'paciente_ensayo', email='cuenta@example.invalid', password=OLD_PASSWORD,
    )
    return PatientProfile.objects.create(user=user, email_normalized=user.email, phone='9990000000')


def payload(user, token):
    return {
        'uid': urlsafe_base64_encode(force_bytes(user.pk)), 'token': token,
        'new_password': NEW_PASSWORD, 'confirm_password': NEW_PASSWORD,
    }


@RECOVERY
class PatientPasswordResetTests(TestCase):
    def setUp(self):
        cache.clear()
        self.profile = patient()
        self.client = Client(enforce_csrf_checks=True)

    def post(self, path, values, client=None, **headers):
        client = client or self.client
        if 'csrftoken' not in client.cookies:
            self.assertEqual(client.get(SESSION).status_code, 200)
        return client.post(path, values, content_type='application/json',
                           HTTP_X_CSRFTOKEN=client.cookies['csrftoken'].value, **headers)

    def test_delivery_reset_replay_sessions_and_separate_staff_account(self):
        staff = get_user_model().objects.create_user(
            'personal_ensayo', email=self.profile.email_normalized, password=OLD_PASSWORD, is_staff=True,
        )
        other = Client(enforce_csrf_checks=True)
        credentials = {'email': self.profile.email_normalized, 'password': OLD_PASSWORD}
        self.assertEqual(self.post(SESSION, credentials, other).status_code, 200)

        for address in [self.profile.email_normalized.upper(), 'ausente@example.invalid']:
            response = self.post(REQUEST, {'email': address})
            self.assertEqual(response.status_code, 202)
            self.assertEqual(response.json(), {'detail': REQUEST_MESSAGE})
            self.assertEqual(response['Cache-Control'], 'no-store')
        self.assertFalse(mail.outbox)
        self.assertEqual(process_mail()['sent'], 1)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [self.profile.email_normalized])
        link = urlsplit(mail.outbox[0].body.splitlines()[2])
        self.assertEqual((link.scheme, link.netloc, link.path, link.query),
                         ('https', 'portal.example.invalid', '/portal/cuenta/recuperar', ''))
        params = {key: value[0] for key, value in parse_qs(link.fragment).items()}
        values = {**params, 'new_password': NEW_PASSWORD, 'confirm_password': NEW_PASSWORD}
        self.assertEqual(self.post(CONFIRM, values).status_code, 200)
        self.assertFalse(other.get(SESSION).json()['authenticated'])
        self.assertFalse(self.client.get(SESSION).json()['authenticated'])
        self.assertEqual(self.post(CONFIRM, values).json()['code'], 'invalid_reset_link')
        self.assertEqual(self.post(SESSION, credentials).status_code, 400)
        self.assertEqual(self.post(SESSION, {**credentials, 'password': NEW_PASSWORD}).status_code, 200)
        staff.refresh_from_db()
        self.assertTrue(staff.check_password(OLD_PASSWORD))
        self.assertEqual(SecurityEvent.objects.get(action='patient.password.reset').user_id, self.profile.user_id)
        self.assertEqual(process_mail()['sent'], 1)
        self.assertIn('Se cambió tu contraseña', mail.outbox[1].subject)
        self.assertNotIn(NEW_PASSWORD, mail.outbox[1].body)
        self.assertEqual(set(PatientPasswordMail.objects.values_list('encrypted_address', flat=True)), {b''})

    def test_institutional_membership_prevents_delivery_and_confirmation(self):
        first_token = token_generator().make_token(self.profile.user)
        InstitutionMember.objects.create(
            institution=Institution.objects.create(name='Institución sintética'), user=self.profile.user,
        )
        response = self.post(REQUEST, {'email': self.profile.email_normalized})
        self.assertEqual(response.json(), {'detail': REQUEST_MESSAGE})
        self.assertEqual(process_mail()['skipped'], 1)
        self.assertEqual(self.post(CONFIRM, payload(self.profile.user, first_token)).json()['code'], 'invalid_reset_link')
        self.assertFalse(mail.outbox)

    def test_disabled_csrf_bad_configuration_and_bad_payload(self):
        self.assertEqual(self.client.post(REQUEST, {'email': self.profile.email_normalized},
                                          content_type='application/json').status_code, 403)
        self.assertEqual(self.post(REQUEST, [{}]).status_code, 400)
        for settings in [
            {'PATIENT_PASSWORD_RESET_ENABLED': False}, {'PATIENT_PORTAL_ENABLED': False},
            {'PATIENT_PASSWORD_RESET_KEY': 'incorrecta'}, {'PATIENT_PASSWORD_RESET_ORIGIN': 'http://portal.example.invalid'},
        ]:
            with override_settings(**settings):
                self.assertFalse(self.client.get(SESSION).json()['password_reset_enabled'])
                self.assertEqual(self.post(REQUEST, {'email': self.profile.email_normalized}).status_code, 403)
        self.assertFalse(PatientPasswordMail.objects.exists())

    def test_expiry_and_validation_do_not_change_password(self):
        generator = token_generator()
        with patch.object(PatientResetTokenGenerator, '_now', return_value=generator._now() - timedelta(minutes=31)):
            expired = generator.make_token(self.profile.user)
        response = self.post(CONFIRM, payload(self.profile.user, expired))
        self.assertEqual(response.json()['code'], 'invalid_reset_link')
        current = payload(self.profile.user, generator.make_token(self.profile.user))
        response = self.post(CONFIRM, {**current, 'confirm_password': OLD_PASSWORD})
        self.assertIn('confirm_password', response.json())
        long_numeric = '123456789123456789'
        response = self.post(CONFIRM, {**current, 'new_password': long_numeric, 'confirm_password': long_numeric})
        self.assertIn('new_password', response.json())
        self.profile.user.refresh_from_db()
        self.assertTrue(self.profile.user.check_password(OLD_PASSWORD))
        self.assertFalse(SecurityEvent.objects.filter(action='patient.password.reset').exists())
        self.assertEqual(self.post(CONFIRM, current).status_code, 200)

    def test_durable_limits_and_bounded_smtp_failure(self):
        for attempt in range(4):
            email = self.profile.email_normalized.upper() if attempt % 2 else self.profile.email_normalized
            result = self.post(REQUEST, {'email': email}, REMOTE_ADDR=f'192.0.2.{attempt + 1}')
            self.assertEqual(result.json(), {'detail': REQUEST_MESSAGE})
        self.assertEqual(PatientPasswordMail.objects.count(), 3)
        self.assertTrue(all(
            self.profile.email_normalized.encode() not in bytes(job.encrypted_address)
            for job in PatientPasswordMail.objects.all()
        ))
        with patch('core.patient_password_reset.EmailMessage.send', side_effect=OSError):
            for _ in range(3):
                process_mail()
                PatientPasswordMail.objects.update(available_at=timezone.now())
        self.assertEqual(PatientPasswordMail.objects.filter(status=PatientPasswordMail.FAILED, attempts=3).count(), 3)
        self.assertEqual(set(PatientPasswordMail.objects.values_list('encrypted_address', flat=True)), {b''})
        for attempt in range(11):
            response = self.post(CONFIRM, payload(self.profile.user, 'invalido'), REMOTE_ADDR='192.0.2.100')
            self.assertEqual(response.status_code, 400 if attempt < 10 else 429)


@RECOVERY
class PatientPasswordResetConcurrencyTests(TransactionTestCase):
    def test_only_one_concurrent_confirmation_can_win(self):
        profile = patient()
        values = payload(profile.user, token_generator().make_token(profile.user))
        ready = Barrier(2)

        def confirm(index):
            try:
                ready.wait(timeout=10)
                return Client().post(CONFIRM, values, content_type='application/json',
                                     REMOTE_ADDR=f'192.0.2.{index}').status_code
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sorted(pool.map(confirm, [1, 2])), [200, 400])
        self.assertEqual(SecurityEvent.objects.filter(action='patient.password.reset').count(), 1)
        self.assertEqual(PatientPasswordMail.objects.filter(kind=PatientPasswordMail.CHANGED).count(), 1)
