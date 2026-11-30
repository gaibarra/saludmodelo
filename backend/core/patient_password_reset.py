"""Password recovery for public service accounts and its private mail queue."""
from datetime import timedelta
from ipaddress import ip_address
from urllib.parse import urlencode, urlsplit
from uuid import uuid4

from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import PasswordResetTokenGenerator
from django.core.exceptions import ValidationError
from django.core.mail import EmailMessage, get_connection
from django.core.validators import URLValidator, validate_email
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from django.utils.crypto import salted_hmac
from django.utils.decorators import method_decorator
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from django.views.decorators.debug import sensitive_variables

from .models import (
    InstitutionMandate, InstitutionMember, MFADevice, PatientPasswordMail,
    PatientPasswordResetLimit, PatientProfile, RoleAssignment, SchoolMandate, SchoolMember,
)

RESET_PATH = '/portal/cuenta/recuperar'
MAX_ATTEMPTS = 3
LEASE = timedelta(minutes=2)


def normalize_email(email):
    return email.strip().casefold()


def https_url(value, *, origin=False):
    URLValidator(schemes=['https'])(value)
    parsed = urlsplit(value)
    if parsed.username or parsed.password or parsed.fragment:
        raise ValidationError('Use una URL HTTPS institucional.')
    if origin and (parsed.path not in ('', '/') or parsed.query):
        raise ValidationError('Indique únicamente el origen HTTPS del portal.')
    return value.rstrip('/') if origin else value


def cipher():
    return Fernet(settings.PATIENT_PASSWORD_RESET_KEY.encode('ascii'))


def recovery_enabled():
    if not (settings.PATIENT_PORTAL_ENABLED and settings.PATIENT_PASSWORD_RESET_ENABLED):
        return False
    try:
        cipher()
        https_url(settings.PATIENT_PASSWORD_RESET_ORIGIN, origin=True)
        https_url(settings.PATIENT_PASSWORD_RESET_SUPPORT_URL)
    except (ValueError, UnicodeError, ValidationError):
        return False
    return settings.PATIENT_PASSWORD_RESET_PROXY_HOPS >= 0


class PatientResetTokenGenerator(PasswordResetTokenGenerator):
    key_salt = 'salud-modelo.patient-password-reset'

    def _make_hash_value(self, user, timestamp):
        return super()._make_hash_value(user, timestamp) + user.patient_profile.email_normalized


def token_generator():
    generator = PatientResetTokenGenerator()
    generator.secret = salted_hmac(
        'salud-modelo.patient-reset-signing', 'portal',
        secret=settings.PATIENT_PASSWORD_RESET_KEY, algorithm='sha256',
    ).hexdigest()
    generator.secret_fallbacks = []
    return generator


def eligible(profile):
    if not profile:
        return False
    user = profile.user
    if not user.is_active or not user.has_usable_password() or user.is_staff or user.is_superuser:
        return False
    today = timezone.localdate()
    user_id = user.pk
    return not (
        InstitutionMember.objects.filter(user_id=user_id).exists()
        or SchoolMember.objects.filter(user_id=user_id).exists()
        or InstitutionMandate.objects.filter(user_id=user_id, starts__lte=today, ends__gte=today).exists()
        or SchoolMandate.objects.filter(user_id=user_id, starts__lte=today, ends__gte=today, revoked_at__isnull=True).exists()
        or RoleAssignment.objects.filter(user_id=user_id, starts__lte=today, ends__gte=today, revoked_at__isnull=True).exists()
        or MFADevice.objects.filter(user_id=user_id).filter(Q(enabled=True) | Q(recovery_required=True)).exists()
    )


def client_address(request):
    remote = request.META.get('REMOTE_ADDR', '')
    forwarded = request.META.get('HTTP_X_FORWARDED_FOR', '').split(',')
    hops = settings.PATIENT_PASSWORD_RESET_PROXY_HOPS
    candidate = forwarded[-hops].strip() if hops > 0 and len(forwarded) >= hops else remote
    try:
        address = ip_address(candidate)
        return str(getattr(address, 'ipv4_mapped', None) or address)
    except ValueError:
        return 'unknown'


def allow_attempt(scope, value, maximum, window):
    """Persist the limit across web processes; callers hold an atomic transaction."""
    key = salted_hmac(
        f'salud-modelo.patient-reset-rate.{scope}', value,
        secret=settings.PATIENT_PASSWORD_RESET_KEY, algorithm='sha256',
    ).hexdigest()
    now = timezone.now()
    limit, _ = PatientPasswordResetLimit.objects.select_for_update().get_or_create(
        key=key, defaults={'expires_at': now + window},
    )
    if limit.expires_at <= now:
        limit.expires_at = now + window
        limit.count = 0
    if limit.count >= maximum:
        return False
    limit.count += 1
    limit.save(update_fields=['expires_at', 'count'])
    return True


@sensitive_variables('email')
def queue_mail(email, kind):
    ttl = timedelta(seconds=settings.PASSWORD_RESET_TIMEOUT) if kind == PatientPasswordMail.RESET else timedelta(days=1)
    return PatientPasswordMail.objects.create(
        kind=kind,
        encrypted_address=cipher().encrypt(email.encode()),
        expires_at=timezone.now() + ttl,
    )


@transaction.atomic
def request_recovery(request, email):
    if allow_attempt('request-ip', client_address(request), 10, timedelta(minutes=1)) and allow_attempt(
        'request-email', email, 3, timedelta(hours=1),
    ):
        # The web request does not look up the account, even for unknown addresses.
        queue_mail(email, PatientPasswordMail.RESET)


@transaction.atomic
def allow_confirmation(request):
    return allow_attempt('confirm-ip', client_address(request), 10, timedelta(minutes=1))


@sensitive_variables()
def smtp_connection():
    mode = settings.PATIENT_PASSWORD_SMTP_MODE
    if mode not in ('starttls', 'ssl') or not all((
        settings.PATIENT_PASSWORD_SMTP_HOST, settings.PATIENT_PASSWORD_SMTP_USER,
        settings.PATIENT_PASSWORD_SMTP_PASSWORD, settings.PATIENT_PASSWORD_SMTP_FROM,
    )):
        raise ValidationError('Configure el remitente y SMTP institucional con TLS.')
    validate_email(settings.PATIENT_PASSWORD_SMTP_FROM)
    if not 0 < settings.PATIENT_PASSWORD_SMTP_PORT <= 65535:
        raise ValidationError('Puerto SMTP inválido.')
    return get_connection(
        host=settings.PATIENT_PASSWORD_SMTP_HOST,
        port=settings.PATIENT_PASSWORD_SMTP_PORT,
        username=settings.PATIENT_PASSWORD_SMTP_USER,
        password=settings.PATIENT_PASSWORD_SMTP_PASSWORD,
        use_tls=mode == 'starttls',
        use_ssl=mode == 'ssl',
        timeout=10,
    )


@transaction.atomic
def claim_mail():
    now = timezone.now()
    job = PatientPasswordMail.objects.select_for_update(skip_locked=True).filter(
        status=PatientPasswordMail.PENDING, available_at__lte=now, expires_at__gt=now, attempts__lt=MAX_ATTEMPTS,
    ).order_by('available_at', 'pk').first()
    if job:
        job.claim = uuid4()
        job.available_at = now + LEASE
        job.attempts += 1
        job.save(update_fields=['claim', 'available_at', 'attempts'])
    return job


@sensitive_variables()
def deliver(job, connection):
    email = cipher().decrypt(bytes(job.encrypted_address)).decode()
    if job.kind == PatientPasswordMail.RESET:
        profile = PatientProfile.objects.select_related('user').filter(email_normalized=email).first()
        if not eligible(profile):
            return PatientPasswordMail.SKIPPED
        user = profile.user
        fields = urlencode({'uid': urlsafe_base64_encode(force_bytes(user.pk)), 'token': token_generator().make_token(user)})
        link = https_url(settings.PATIENT_PASSWORD_RESET_ORIGIN, origin=True) + RESET_PATH + '#' + fields
        subject = 'Restablece tu contraseña de Salud Modelo'
        body = (
            'Abre este enlace para elegir una contraseña nueva. Es de un solo uso y vence en 30 minutos.\n\n'
            f'{link}\n\nSi no solicitaste el cambio, puedes ignorar este mensaje.'
        )
    else:
        subject = 'Se cambió tu contraseña de Salud Modelo'
        body = (
            'La contraseña de tu cuenta de usuario de servicios se cambió.\n\n'
            f'Si no reconoces el cambio, comunícate con soporte: {settings.PATIENT_PASSWORD_RESET_SUPPORT_URL}'
        )
    if not EmailMessage(subject, body, settings.PATIENT_PASSWORD_SMTP_FROM, [email], connection=connection).send():
        raise OSError('SMTP no aceptó el mensaje.')
    return PatientPasswordMail.SENT


def process_mail(batch_size=10):
    connection = smtp_connection()
    now = timezone.now()
    PatientPasswordResetLimit.objects.filter(expires_at__lte=now).delete()
    PatientPasswordMail.objects.filter(created_at__lt=now - timedelta(days=7)).delete()
    PatientPasswordMail.objects.filter(status=PatientPasswordMail.PENDING, available_at__lte=now).filter(
        Q(expires_at__lte=now) | Q(attempts__gte=MAX_ATTEMPTS),
    ).update(status=PatientPasswordMail.FAILED, encrypted_address=b'', claim=None)
    counts = {state: 0 for state in (PatientPasswordMail.SENT, PatientPasswordMail.SKIPPED,
                                    PatientPasswordMail.PENDING, PatientPasswordMail.FAILED)}
    for _ in range(batch_size):
        job = claim_mail()
        if not job:
            break
        try:
            status = deliver(job, connection)
        except (InvalidToken, UnicodeError):
            status = PatientPasswordMail.FAILED
        except OSError:
            status = PatientPasswordMail.PENDING if job.attempts < MAX_ATTEMPTS else PatientPasswordMail.FAILED
        updates = {'status': status, 'claim': None}
        if status == PatientPasswordMail.PENDING:
            updates['available_at'] = timezone.now() + timedelta(minutes=job.attempts)
        else:
            updates['encrypted_address'] = b''
        if PatientPasswordMail.objects.filter(pk=job.pk, claim=job.claim).update(**updates):
            counts[status] += 1
    return counts
