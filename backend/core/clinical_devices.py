"""Require a current compliance assertion issued by the approved device gateway."""
from django.conf import settings
from django.core import signing
from django.http import Http404
from django.utils.crypto import constant_time_compare
from rest_framework.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema

from .clinical_serializers import ManagedProofInput
from .clinical_views import ClinicalView, parse, private
from .models import ClinicalDevice, SchoolMember

SALT = 'salud.clinical.managed-device.v1'


def verified_device(request, school_id):
    raw = request.headers.get('X-Clinical-Device-Proof', '')
    if not settings.CLINICAL_DEVICE_PROOF_KEY or not raw or len(raw) > 2000:
        raise PermissionDenied('Acceda desde un celular gestionado autorizado.')
    try:
        data = signing.loads(raw, key=settings.CLINICAL_DEVICE_PROOF_KEY, salt=SALT,
            max_age=300, fallback_keys=[])
        if data['user'] != request.user.pk or data['school'] != school_id:
            raise signing.BadSignature()
        return ClinicalDevice.objects.get(public_id=data['device'], user=request.user, school_id=school_id,
            revoked_at__isnull=True)
    except (KeyError, TypeError, ValueError, signing.BadSignature, ClinicalDevice.DoesNotExist) as error:
        raise PermissionDenied('La verificación del dispositivo venció o fue revocada.') from error


class DeviceProof(ClinicalView):
    @extend_schema(request=ManagedProofInput, responses=OpenApiTypes.OBJECT)
    def post(self, request):
        gateway_key = settings.CLINICAL_DEVICE_GATEWAY_KEY
        supplied = request.headers.get('X-Clinical-Gateway', '')
        if not gateway_key or not settings.CLINICAL_DEVICE_PROOF_KEY or not constant_time_compare(supplied, gateway_key):
            raise Http404()
        values = parse(ManagedProofInput, request)
        device = get_object_or_404(ClinicalDevice, public_id=values['device'], user=request.user,
            revoked_at__isnull=True, school__code='salud',
            school_id__in=SchoolMember.objects.filter(user=request.user).values('school_id'))
        proof = signing.dumps({'device': str(device.public_id), 'user': request.user.pk, 'school': device.school_id},
            key=settings.CLINICAL_DEVICE_PROOF_KEY, salt=SALT)
        return private({'proof': proof, 'expires_in': 300})


class DeviceStatus(ClinicalView):
    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self, request, school_id):
        device = verified_device(request, school_id)
        return private({'platform': device.platform, 'ownership': device.ownership})
