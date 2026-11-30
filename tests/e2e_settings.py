import os
from pathlib import Path
from config.settings import *

work=Path(os.environ['E2E_WORKDIR']).resolve()
if not work.name.startswith('salud-e2e-') or DATABASES['default']['HOST']!=str(work/'socket') or DATABASES['default']['NAME']!='salud_e2e':
    raise RuntimeError('Browser settings are allowed only for the isolated synthetic database.')
REST_FRAMEWORK={**REST_FRAMEWORK,'DEFAULT_THROTTLE_RATES':{'user':'1000/min','anon':'120/min'}}

if os.environ.get('E2E_PASSWORD_RESET') == '1':
    from django.utils.crypto import salted_hmac
    import base64

    PATIENT_PASSWORD_RESET_ENABLED = True
    PATIENT_PASSWORD_RESET_KEY = base64.urlsafe_b64encode(
        salted_hmac('e2e-password-reset', str(work), algorithm='sha256').digest(),
    ).decode()
    PATIENT_PASSWORD_RESET_ORIGIN = 'https://portal-reset.example.invalid'
    PATIENT_PASSWORD_RESET_SUPPORT_URL = 'https://soporte.example.invalid/'
    PATIENT_PASSWORD_SMTP_HOST = 'smtp.example.invalid'
    PATIENT_PASSWORD_SMTP_USER = 'ensayo'
    PATIENT_PASSWORD_SMTP_PASSWORD = 'ensayo-aislado'
    PATIENT_PASSWORD_SMTP_FROM = 'portal@example.invalid'
    EMAIL_BACKEND = 'django.core.mail.backends.filebased.EmailBackend'
    EMAIL_FILE_PATH = work / 'outbox'
