"""Patient-owned profile and paged portal views. No school authority is granted."""
from django.core.paginator import Paginator, EmptyPage
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.crypto import salted_hmac, constant_time_compare
from rest_framework import serializers
from rest_framework.views import APIView
from rest_framework.exceptions import ValidationError
from drf_spectacular.utils import extend_schema
from drf_spectacular.types import OpenApiTypes
from .admin_serializers import StrictSerializer
from .models import PatientProfile, AppointmentRequest, SecurityEvent
from .public_portal import patient_for
from .school_account_profile import mobile
from .workflow import Conflict
from .agenda import private, item, expire_requests, OPEN, PENDING_REQUEST

def revision(profile):
    return salted_hmac('patient-contact',f'{profile.pk}:{profile.phone}').hexdigest()

def profile_item(profile):
    from .person_names import person_name
    return {'name':person_name(profile.user),'email':profile.email_normalized,'phone':profile.phone,'version':revision(profile)}

class ContactInput(StrictSerializer):
    phone=serializers.CharField(max_length=40)
    version=serializers.CharField(max_length=64)
    def validate_phone(self,value):return mobile(value)

class PatientContact(APIView):
    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self,request):return private(profile_item(patient_for(request.user)))
    @extend_schema(request=ContactInput,responses=OpenApiTypes.OBJECT)
    @transaction.atomic
    def patch(self,request):
        profile=patient_for(request.user)
        profile=PatientProfile.objects.select_for_update().select_related('user').get(pk=profile.pk)
        form=ContactInput(data=request.data);form.is_valid(raise_exception=True)
        if not constant_time_compare(form.validated_data['version'],revision(profile)):raise Conflict()
        phone=form.validated_data['phone']
        if profile.phone!=phone:
            profile.phone=phone;profile.save(update_fields=['phone'])
            # No phone/credential values in general audit logs.
            SecurityEvent.objects.create(user=request.user,action='patient.phone.changed')
        return private(profile_item(profile))

class PatientDetail(APIView):
    @extend_schema(operation_id='public_appointment_detail',responses=OpenApiTypes.OBJECT)
    def get(self,request,public_id):
        profile=patient_for(request.user)
        row=get_object_or_404(AppointmentRequest,patient=profile,public_id=public_id)
        expire_requests([row.pk]);row.refresh_from_db()
        return private(item(row))

def summary_page(request, rows):
    now=timezone.now()
    base=rows
    for param,field in [('school','service__school_id'),('service','service_id')]:
        value=request.query_params.get(param)
        if value:
            if not value.isdigit():raise ValidationError('Filtro inválido.')
            rows=rows.filter(**{field:int(value)})
    status=request.query_params.get('status')
    if status:
        if status not in dict(AppointmentRequest._meta.get_field('status').choices):raise ValidationError('Estado inválido.')
        rows=rows.filter(status=status)
    group=request.query_params.get('group','attention')
    filters={
        'attention':Q(status__in=['information','proposed']),
        'upcoming':Q(status='confirmed',proposals__status='accepted',proposals__ends__gt=now),
        'tracking':Q(status='pending')|Q(status='confirmed',proposals__status='accepted',proposals__ends__lte=now)|Q(status='confirmed',proposals__isnull=True),
        'history':~Q(status__in=OPEN),
        'all':Q(),
    }
    if group not in filters:raise ValidationError('Grupo inválido.')
    counts={key:base.filter(value).distinct().count() for key,value in filters.items() if key!='all'}
    rows=rows.filter(filters[group]).distinct().order_by('confirmed_start','id') if group=='upcoming' else rows.filter(filters[group]).distinct().order_by('-id')
    try:page=int(request.query_params.get('page','1'))
    except (ValueError,TypeError):raise ValidationError('Página inválida.')
    if page<1:raise ValidationError('Página inválida.')
    paginator=Paginator(rows,20)
    try:part=paginator.page(page)
    except EmptyPage:raise ValidationError('Página fuera de rango.')
    return private({'count':paginator.count,'page':page,'pages':paginator.num_pages,'counts':counts,'server_time':now,
        'open_requests':list(base.filter(status__in=PENDING_REQUEST).values('service_id','public_id')),
        'results':[item(row,summary=True) for row in part]})
