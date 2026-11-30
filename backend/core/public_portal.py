from .person_names import person_name
"""Public service catalogue, private patient requests, and staff confirmation."""
import re
import uuid
from datetime import date
from django.conf import settings
from django.contrib.auth import authenticate,get_user_model,login
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError,transaction
from django.db.models import Q
from django.middleware.csrf import get_token
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from rest_framework import serializers
from rest_framework.authentication import SessionAuthentication
from rest_framework.exceptions import PermissionDenied,ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle,UserRateThrottle
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema,OpenApiParameter
from drf_spectacular.types import OpenApiTypes
from .access import scopes
from .admin_serializers import StrictSerializer
from .models import AppointmentRequest,PatientProfile,Service,Site,RoleAssignment,AuditEvent
from .workflow import Conflict
from .institutional_services import published_services,public_item
from .patient_password_reset import normalize_email, recovery_enabled

PUBLIC_SERVICES=(
    ('odontologia','Odontología','Prevención y atención dental'),
    ('fisioterapia','Fisioterapia','Movimiento y rehabilitación'),
    ('nutricion','Nutrición','Orientación y seguimiento'),
    ('psicologia','Psicología','Atención y acompañamiento'),
    ('ciencias-del-deporte','Ciencias del deporte','Evaluación y readaptación'),
    ('atencion-comunitaria','Atención comunitaria','Servicios de la comunidad'),
)
SLUGS={row[0] for row in PUBLIC_SERVICES}
SITES={'indistinta','cholul','casita'}
def service_area(service):
    return service.public_slug or (service.institutional_information.area if hasattr(service,'institutional_information') else '')

def available_slugs():
    from .agenda import readiness
    return {service_area(s) for s in Service.objects.filter(archived_at__isnull=True,school__isnull=False) if service_area(s) and not readiness(s)}

def enabled():
    if not settings.PATIENT_PORTAL_ENABLED:raise PermissionDenied('Las cuentas y solicitudes de usuarios de servicios aún no están habilitadas.')

def patient_for(user):
    enabled()
    if not user.is_authenticated:raise PermissionDenied('Ingrese con su cuenta de usuario de servicios.')
    profile=PatientProfile.objects.select_related('user').filter(user=user,user__is_active=True).first()
    if not profile:raise PermissionDenied('Ingrese con una cuenta de usuario de servicios.')
    return profile

def item(row):
    return {'id':str(row.public_id),'service':row.service_slug,'site_preference':row.site_preference,'preferred_day':row.preferred_day,'status':row.status,'confirmed_start':row.confirmed_start,'confirmed_site':row.confirmed_site,'etag':row.etag,'created_at':row.created_at}

class RegisterInput(StrictSerializer):
    name=serializers.CharField(max_length=150,required=False)
    first_name=serializers.CharField(max_length=150,required=False)
    last_name=serializers.CharField(max_length=150,required=False)
    def validate(self,data):
        if "name" in data:
            if "first_name" in data or "last_name" in data:raise serializers.ValidationError("Use nombre separado o nombre completo, no ambos.")
        elif not data.get("first_name") or not data.get("last_name"):
            raise serializers.ValidationError("Indique apellidos y nombres.")
        return data
    email=serializers.EmailField(max_length=254)
    phone=serializers.CharField(max_length=20)
    password=serializers.CharField(min_length=12,max_length=128,trim_whitespace=False,write_only=True)
    def validate_phone(self,value):
        digits=re.sub(r'\D','',value)
        if not 10<=len(digits)<=15:raise serializers.ValidationError('Indique un teléfono de 10 a 15 dígitos.')
        return digits
    def validate_name(self,value):
        if len(value.strip())<2:raise serializers.ValidationError('Indique su nombre.')
        return value.strip()

class LoginInput(StrictSerializer):
    email=serializers.EmailField(max_length=254)
    password=serializers.CharField(trim_whitespace=False,write_only=True)

class WithdrawInput(StrictSerializer):
    version=serializers.IntegerField(min_value=1)

class PublicServices(APIView):
    authentication_classes=[]
    permission_classes=[AllowAny]
    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self,request):
        available=available_slugs() if settings.PATIENT_PORTAL_ENABLED else set()
        from .agenda import readiness
        real=[]
        for service in Service.objects.filter(archived_at__isnull=True,school__isnull=False,kind='service').select_related('school').order_by('school__name','name','id'):
            issue=readiness(service)
            real.append({'id':service.pk,'name':service.name,'school':service.school_id,'school_name':service.school.name,'area':service_area(service),
                         'request_enabled':settings.PATIENT_PORTAL_ENABLED and not issue,'availability_note':'Aún no recibe solicitudes.' if issue else '',
                         'sites':list(Site.objects.filter(archived_at__isnull=True,agendaresource__services=service,agendaresource__active=True).distinct().values('id','name','timezone'))})
        return Response({'services':[{'slug':slug,'name':name,'summary':summary,'request_enabled':slug in available} for slug,name,summary in PUBLIC_SERVICES],'real_services':real,'appointments_enabled':settings.PATIENT_PORTAL_ENABLED,'published_services':[public_item(row) for row in published_services()]})


class PatientRegister(APIView):
    authentication_classes=[SessionAuthentication]
    permission_classes=[AllowAny]
    throttle_classes=[AnonRateThrottle]
    @extend_schema(request=RegisterInput,responses=OpenApiTypes.OBJECT)
    @method_decorator(csrf_protect)
    def post(self,request):
        enabled()
        data=RegisterInput(data=request.data);data.is_valid(raise_exception=True);v=data.validated_data
        email=normalize_email(v['email'])
        try:validate_password(v['password'])
        except DjangoValidationError as error:raise ValidationError({'password':error.messages})
        User=get_user_model()
        try:
            with transaction.atomic():
                user=User.objects.create_user(username='paciente_'+uuid.uuid4().hex,email=email,password=v['password'],first_name=v.get('first_name',v.get('name','')),last_name=v.get('last_name',''))
                PatientProfile.objects.create(user=user,email_normalized=email,phone=v['phone'])
        except IntegrityError:raise ValidationError({'email':'No se pudo crear esta cuenta. Revise el correo o utilice el acceso existente.'})
        login(request,user)
        return Response({'authenticated':True,'name':person_name(user),'email':email,'csrf':get_token(request)},status=201)

class PatientSession(APIView):
    authentication_classes=[SessionAuthentication]
    permission_classes=[AllowAny]
    throttle_classes=[AnonRateThrottle,UserRateThrottle]
    def finalize_response(self,request,response,*args,**kwargs):
        response=super().finalize_response(request,response,*args,**kwargs);response['Cache-Control']='no-store';return response
    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self,request):
        profile=PatientProfile.objects.filter(user=request.user,user__is_active=True).first() if request.user.is_authenticated and settings.PATIENT_PORTAL_ENABLED else None
        reset_enabled=recovery_enabled()
        return Response({'enabled':settings.PATIENT_PORTAL_ENABLED,'authenticated':bool(profile),'name':person_name(profile.user) if profile else '', 'email':profile.email_normalized if profile else '', 'csrf':get_token(request),
                         'password_reset_enabled':reset_enabled,'password_reset_support_url':settings.PATIENT_PASSWORD_RESET_SUPPORT_URL if reset_enabled else ''})
    @extend_schema(request=LoginInput,responses=OpenApiTypes.OBJECT)
    @method_decorator(csrf_protect)
    def post(self,request):
        enabled()
        data=LoginInput(data=request.data);data.is_valid(raise_exception=True);v=data.validated_data
        profile=PatientProfile.objects.select_related('user').filter(email_normalized=normalize_email(v['email']),user__is_active=True).first()
        user=authenticate(request,username=profile.user.username,password=v['password']) if profile else None
        if not user:return Response({'detail':'Correo o contraseña incorrectos.'},status=400)
        login(request,user)
        return Response({'enabled':True,'authenticated':True,'name':person_name(user),'email':profile.email_normalized,'csrf':get_token(request)})
