"""School account directory: scoped CRUD with reversible deactivation, never history deletion."""
import json
from django.contrib.auth import get_user_model
from django.contrib.sessions.models import Session
from django.db import transaction, IntegrityError
from django.db.models import Q, Value
from django.db.models.functions import Concat
from django.shortcuts import get_object_or_404
from django.utils.crypto import salted_hmac, constant_time_compare
from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from drf_spectacular.utils import extend_schema
from drf_spectacular.types import OpenApiTypes
from .school_account_profile import ProfileInput, apply_profile, KINDS
from .academic import AcademicView, data
from .admin_serializers import StrictSerializer
from .school_views import manageable
from .models import SchoolMember, InstitutionMember, SchoolMandate, InstitutionMandate, RoleAssignment, AcademicStudent, AcademicPlacement
from .governance import record, managed_institutions


def accounts(school):
    return get_user_model().objects.filter(schoolmember__school=school, patient_profile__isnull=True).distinct()


def restriction(user, school, actor):
    if user.pk==actor.pk:return 'Tu propia cuenta se administra por el procedimiento institucional.'
    if user.is_superuser or user.is_staff or SchoolMandate.objects.filter(user=user).exists() or InstitutionMandate.objects.filter(user=user).exists():
        return 'Cuenta de autoridad o administración: requiere gestión institucional.'
    if (SchoolMember.objects.filter(user=user).exclude(school=school).exists()
        or InstitutionMember.objects.filter(user=user).exclude(institution_id=school.institution_id).exists()
        or RoleAssignment.objects.filter(user=user).exclude(service__school=school).exists()
        or AcademicStudent.objects.filter(user=user).exclude(school=school).exists()
        or AcademicPlacement.objects.filter(supervisor=user).exclude(cycle__school=school).exists()):
        return 'Cuenta compartida con otros ámbitos: requiere gestión institucional.'
    return ''


def can_edit_name(user, school, actor):
    if not restriction(user,school,actor) or user.pk==actor.pk:return True
    institutions=set(managed_institutions(actor))
    if school.institution_id not in institutions:return False
    if (user.is_superuser or user.is_staff) and not actor.is_superuser:return False
    return not (SchoolMember.objects.filter(user=user).exclude(school__institution_id__in=institutions).exists()
        or InstitutionMember.objects.filter(user=user).exclude(institution_id__in=institutions).exists())


def revision(user):
    fields=[user.pk,user.username,user.first_name,user.last_name,user.email,user.is_active,user.password, list(SchoolMember.objects.filter(user=user).order_by("school_id").values_list("school_id","account_type","mobile")),list(AcademicStudent.objects.filter(user=user).values_list("id","school_id","enrollment","program"))]
    return salted_hmac('school-account-revision',json.dumps(fields),algorithm='sha256').hexdigest()


def item(user,school,actor):
    reason=restriction(user,school,actor)
    member=SchoolMember.objects.get(user=user,school=school)
    student=AcademicStudent.objects.filter(user=user,school=school).first()
    return {'id':user.pk,'username':user.username,'first_name':user.first_name,'last_name':user.last_name,
            'account_type':member.account_type,'mobile':member.mobile,'enrollment':student.enrollment if student else '', 'program':student.program if student else '', 'has_student':bool(student),'email':user.email,'is_active':user.is_active,'version':revision(user),
            'can_manage':not reason,'can_edit_name':can_edit_name(user,school,actor),'restriction':reason}

class AccountEdit(StrictSerializer,ProfileInput):
    version=serializers.CharField(max_length=64)
    username=serializers.RegexField(r'^[a-zA-Z0-9_.@+-]+$',max_length=150)
    first_name=serializers.CharField(max_length=150)
    last_name=serializers.CharField(max_length=150,allow_blank=True)
    email=serializers.EmailField(allow_blank=True)
    rationale=serializers.CharField(min_length=5,max_length=2000)

class AccountState(StrictSerializer):
    version=serializers.CharField(max_length=64)
    rationale=serializers.CharField(min_length=5,max_length=2000)

class SchoolAccounts(AcademicView):
    @extend_schema(operation_id="school_accounts_list",responses=OpenApiTypes.OBJECT)
    def get(self,request,pk):
        school=get_object_or_404(manageable(request.user),pk=pk)
        qs=accounts(school)
        students=AcademicStudent.objects.filter(school=school,user_id__in=qs.values('pk'))
        programs=list(students.exclude(program='').order_by('program').values_list('program',flat=True).distinct())
        program=request.query_params.get('program','')
        if len(program)>200:raise ValidationError('Programa académico inválido.')
        if program:qs=qs.filter(pk__in=students.filter(program=program).values('user_id'))
        query=request.query_params.get('q','').strip()
        if len(query)>150:raise ValidationError('La búsqueda admite hasta 150 caracteres.')
        state=request.query_params.get('state','all')
        if state not in ('all','active','inactive'):raise ValidationError('Estado inválido.')
        kind=request.query_params.get('account_type','all')
        if kind not in ('all',*KINDS):raise ValidationError('Tipo inválido.')
        if kind!='all':qs=qs.filter(schoolmember__school=school,schoolmember__account_type=kind)
        if state!='all':qs=qs.filter(is_active=state=='active')
        if query:qs=qs.annotate(full_name=Concat('last_name',Value(' '),'first_name'), legacy_full_name=Concat('first_name',Value(' '),'last_name')).filter(Q(username__icontains=query)|Q(full_name__icontains=query)|Q(legacy_full_name__icontains=query)|Q(email__icontains=query))
        response=self.page(request,qs.order_by('last_name','first_name','id'),lambda u:item(u,school,request.user))
        response.data['programs']=programs
        return response

class SchoolAccountDetail(AcademicView):
    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self,request,pk,user):
        school=get_object_or_404(manageable(request.user),pk=pk)
        target=get_object_or_404(accounts(school),pk=user)
        result=item(target,school,request.user)
        from .admin_serializers import AssignmentSerializer
        assignments=RoleAssignment.objects.filter(user=target,service__school=school).select_related(
            'user','approved_by','revoked_by','service__school','service__site__campus__institution').order_by('-starts','-id')
        result['assignments']=AssignmentSerializer(assignments,many=True).data
        return Response(result)

    def target(self,request,pk,user,values,name_only=False):
        school=get_object_or_404(manageable(request.user),pk=pk)
        # Lock the actual user table (not the DISTINCT membership query).
        target=get_object_or_404(get_user_model().objects.select_for_update(),pk=user)
        if not accounts(school).filter(pk=target.pk).exists():
            from django.http import Http404
            raise Http404
        reason=restriction(target,school,request.user)
        if name_only:
            if not can_edit_name(target,school,request.user):raise PermissionDenied('No tiene permiso para corregir este nombre.')
        elif reason:raise PermissionDenied(reason)
        if not constant_time_compare(revision(target),values['version']):return school,target,Response({'detail':'La cuenta cambió. Recarga antes de guardar.'},status=409)
        return school,target,None

    @extend_schema(request=AccountEdit,responses=OpenApiTypes.OBJECT)
    @transaction.atomic
    def patch(self,request,pk,user):
        v=data(AccountEdit,request);school,target,error=self.target(request,pk,user,v)
        if error is not None:return error
        if get_user_model().objects.exclude(pk=target.pk).filter(username__iexact=v['username']).exists():raise ValidationError('Usuario no disponible.')
        before=item(target,school,request.user)
        member=SchoolMember.objects.select_for_update().get(user=target,school=school)
        try:
            with transaction.atomic():
                student=apply_profile(target,member,v)
                for field in ('username','first_name','last_name'):setattr(target,field,v[field])
                target.save(update_fields=['username','first_name','last_name'])
        except IntegrityError:raise ValidationError('Usuario o matrícula no disponible.')
        after=item(target,school,request.user)
        keys=('account_type','email','mobile','enrollment','program','username','first_name','last_name')
        record(request.user,school.institution_id,'school.user.updated',target.pk,json.dumps({'reason':v['rationale'],'before':{k:before[k] for k in keys},'after':{k:after[k] for k in keys}},ensure_ascii=False))
        if student:record(request.user,school.institution_id,'academic.student.created',student.pk,'Registro académico desde edición de cuenta')
        return Response(item(target,school,request.user))

    @extend_schema(request=AccountState,responses=OpenApiTypes.OBJECT)
    @transaction.atomic
    def delete(self,request,pk,user):
        v=data(AccountState,request);school,target,error=self.target(request,pk,user,v)
        if error is not None:return error
        if target.is_active:
            target.is_active=False;target.save(update_fields=['is_active'])
            # Old sessions must not become valid again on later reactivation.
            ids=[s.session_key for s in Session.objects.iterator() if str(s.get_decoded().get('_auth_user_id'))==str(target.pk)]
            Session.objects.filter(session_key__in=ids).delete()
            record(request.user,school.institution_id,'school.user.deactivated',target.pk,v['rationale'])
        return Response(item(target,school,request.user))

class SchoolAccountReactivate(SchoolAccountDetail):
    http_method_names=['post','options']
    @extend_schema(request=AccountState,responses=OpenApiTypes.OBJECT)
    @transaction.atomic
    def post(self,request,pk,user):
        v=data(AccountState,request);school,target,error=self.target(request,pk,user,v)
        if error is not None:return error
        if not target.is_active:
            target.is_active=True;target.save(update_fields=['is_active'])
            record(request.user,school.institution_id,'school.user.reactivated',target.pk,v['rationale'])
        return Response(item(target,school,request.user))


class AccountNameEdit(StrictSerializer):
    version=serializers.CharField(max_length=64)
    first_name=serializers.CharField(max_length=150)
    last_name=serializers.CharField(max_length=150,allow_blank=True)
    rationale=serializers.CharField(min_length=5,max_length=2000)

class SchoolAccountName(SchoolAccountDetail):
    http_method_names=['patch','options']
    @extend_schema(request=AccountNameEdit,responses=OpenApiTypes.OBJECT)
    @transaction.atomic
    def patch(self,request,pk,user):
        v=data(AccountNameEdit,request);school,target,error=self.target(request,pk,user,v,name_only=True)
        if error is not None:return error
        before={'first_name':target.first_name,'last_name':target.last_name}
        target.first_name=v['first_name'];target.last_name=v['last_name']
        target.save(update_fields=['first_name','last_name'])
        record(request.user,school.institution_id,'school.user.name_corrected',target.pk,json.dumps({'reason':v['rationale'],'before':before,'after':{'first_name':target.first_name,'last_name':target.last_name}},ensure_ascii=False))
        return Response(item(target,school,request.user))
