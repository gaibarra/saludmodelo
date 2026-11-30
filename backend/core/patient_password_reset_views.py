from django.contrib.auth import get_user_model, logout
from django.contrib.auth.hashers import check_password
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.utils.decorators import method_decorator
from django.utils.http import urlsafe_base64_decode
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.debug import sensitive_post_parameters, sensitive_variables
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.authentication import SessionAuthentication
from rest_framework.exceptions import PermissionDenied, Throttled, ValidationError
from rest_framework.parsers import JSONParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .admin_serializers import StrictSerializer
from .models import PatientPasswordMail, PatientProfile, SecurityEvent
from .patient_password_reset import (
    allow_confirmation, eligible, normalize_email, queue_mail, recovery_enabled, request_recovery, token_generator,
)

REQUEST_MESSAGE = 'Si el correo corresponde a una cuenta, recibirás un enlace para restablecer tu contraseña.'


class ResetRequestInput(StrictSerializer):
    email = serializers.EmailField(max_length=254, write_only=True)


class ResetConfirmInput(StrictSerializer):
    uid = serializers.CharField(max_length=32, write_only=True)
    token = serializers.CharField(max_length=128, write_only=True, trim_whitespace=False)
    new_password = serializers.CharField(min_length=12, max_length=128, write_only=True, trim_whitespace=False)
    confirm_password = serializers.CharField(max_length=128, write_only=True, trim_whitespace=False)


def invalid_link():
    return ValidationError({
        'code': 'invalid_reset_link', 'detail': 'El enlace ya no es válido. Solicita uno nuevo.',
    })


@sensitive_variables()
@transaction.atomic
def confirm_recovery(values):
    try:
        uid = int(urlsafe_base64_decode(values['uid']).decode('ascii'))
        if not 0 < uid <= 2**63 - 1:
            raise ValueError
    except (ValueError, UnicodeError):
        raise invalid_link()
    user = get_user_model().objects.select_for_update().filter(pk=uid).first()
    profile = PatientProfile.objects.filter(user_id=uid).first() if user else None
    if profile:
        profile.user = user
    if not eligible(profile) or not token_generator().check_token(user, values['token']):
        raise invalid_link()
    password = values['new_password']
    if password != values['confirm_password']:
        raise ValidationError({'confirm_password': 'Las contraseñas no coinciden.'})
    if check_password(password, user.password):
        raise ValidationError({'new_password': 'Elige una contraseña distinta de la anterior.'})
    try:
        validate_password(password, user=user)
    except DjangoValidationError as error:
        raise ValidationError({'new_password': error.messages})
    user.set_password(password)
    user.save(update_fields=['password'])
    SecurityEvent.objects.create(user=user, action='patient.password.reset')
    queue_mail(profile.email_normalized, PatientPasswordMail.CHANGED)
    return user.pk


@method_decorator(sensitive_post_parameters('uid', 'token', 'new_password', 'confirm_password', 'email'), name='dispatch')
class RecoveryAPIView(APIView):
    authentication_classes = [SessionAuthentication]
    permission_classes = [AllowAny]
    throttle_classes = []  # The durable limits are shared by all backend processes.
    parser_classes = [JSONParser]

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        if not recovery_enabled():
            raise PermissionDenied('La recuperación de contraseña todavía no está disponible.')

    def finalize_response(self, request, response, *args, **kwargs):
        response = super().finalize_response(request, response, *args, **kwargs)
        response['Cache-Control'] = 'no-store'
        response['Referrer-Policy'] = 'no-referrer'
        return response

    def parse_input(self, serializer, request):
        if not isinstance(request.data, dict):
            raise ValidationError('Envía los datos del formulario.')
        form = serializer(data=request.data)
        form.is_valid(raise_exception=True)
        return form.validated_data


class PatientResetRequest(RecoveryAPIView):
    @extend_schema(request=ResetRequestInput, responses={202: OpenApiTypes.OBJECT})
    @method_decorator(csrf_protect)
    @sensitive_variables()
    def post(self, request):
        values = self.parse_input(ResetRequestInput, request)
        request_recovery(request, normalize_email(values['email']))
        return Response({'detail': REQUEST_MESSAGE}, status=202)


class PatientResetConfirm(RecoveryAPIView):
    @extend_schema(request=ResetConfirmInput, responses=OpenApiTypes.OBJECT)
    @method_decorator(csrf_protect)
    @sensitive_variables()
    def post(self, request):
        if not allow_confirmation(request):
            raise Throttled(wait=60, detail='Demasiados intentos. Espera un minuto y vuelve a intentarlo.')
        user_id = confirm_recovery(self.parse_input(ResetConfirmInput, request))
        if request.user.pk == user_id:
            logout(request)
        return Response({'detail': 'Contraseña actualizada. Ya puedes iniciar sesión.'})
