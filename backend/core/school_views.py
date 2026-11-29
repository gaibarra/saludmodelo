from .person_names import person_name
from django.contrib.auth import get_user_model
from django.db import transaction,IntegrityError
from django.db.models import Q,Sum,Count
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import serializers
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from drf_spectacular.utils import extend_schema
from drf_spectacular.types import OpenApiTypes
from .academic import AcademicView,data
from .admin_serializers import StrictSerializer,UserInput,ServiceInput,ReasonInput
from .models import School,SchoolMember,SchoolAcademicGrant,InstitutionMember,Service,Site,AcademicCycle,AcademicStudent,AcademicPractice,AcademicCycleReport
from .school_access import managed_schools,shared_schools
from .governance import managed_institutions,record
from .institutional_services import published_services,public_item


def manageable(user):
    return School.objects.filter(Q(pk__in=managed_schools(user))|Q(institution_id__in=managed_institutions(user)))

def visible(user):
    return School.objects.filter(Q(pk__in=manageable(user))|Q(pk__in=shared_schools(user))).distinct()

def item(s,user):
    return {'id':s.pk,'institution':s.institution_id,'name':s.name,'code':s.code,'can_manage':manageable(user).filter(pk=s.pk).exists()}

class Schools(AcademicView):
    @extend_schema(operation_id='schools_list',responses=OpenApiTypes.OBJECT)
    def get(self,request):return self.page(request,visible(request.user).order_by('name','id'),lambda s:item(s,request.user))

class SchoolDashboard(AcademicView):
    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self,request,pk):
        school=get_object_or_404(visible(request.user),pk=pk)
        states=list(AcademicPractice.objects.filter(placement__cycle__school=school).values('status').annotate(participations=Count('id'),minutes=Sum('minutes')).order_by('status'))
        result={**item(school,request.user),'cycles':AcademicCycle.objects.filter(school=school).count(),'students':AcademicStudent.objects.filter(school=school).count(),'states':states,'reports':AcademicCycleReport.objects.filter(cycle__school=school).count(),'published_services':[public_item(row) for row in published_services().filter(service__school=school)]}
        if not result['can_manage']:
            record(request.user,school.institution_id,'school.academic.consulted',school.pk,'Consulta académica compartida; sin autoridad administrativa')
        return Response(result)

class SchoolManagement(AcademicView):
    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self,request,pk):
        school=get_object_or_404(manageable(request.user),pk=pk)
        return Response({**item(school,request.user),'users':[{'id':m.user_id,'name':person_name(m.user)} for m in SchoolMember.objects.filter(school=school,user__is_active=True,user__patient_profile__isnull=True).select_related('user').order_by('user__last_name','user__first_name','user_id')],
            'services':list(Service.objects.filter(school=school,archived_at__isnull=True).values('id','name','site_id','confirmed','etag','kind')),
            'sites':list(Site.objects.filter(archived_at__isnull=True,campus__institution_id=school.institution_id).values('id','name'))})

from .school_account_profile import ProfileInput, apply_profile

class SchoolUserInput(UserInput, ProfileInput):
    pass

class SchoolUserCreate(AcademicView):
    @extend_schema(request=SchoolUserInput,responses=OpenApiTypes.OBJECT)
    @transaction.atomic
    def post(self,request,pk):
        school=get_object_or_404(manageable(request.user),pk=pk)
        v=data(SchoolUserInput,request)
        if v.pop('institution')!=school.institution_id:raise ValidationError('Institución incompatible.')
        profile={key:v.pop(key) for key in ProfileInput().fields if key in v}
        if get_user_model().objects.filter(username__iexact=v['username']).exists():raise ValidationError('Nombre de cuenta no disponible.')
        try:
            with transaction.atomic():
                user=get_user_model().objects.create_user(**v)
                InstitutionMember.objects.create(user=user,institution=school.institution)
                member=SchoolMember.objects.create(user=user,school=school)
                student=apply_profile(user,member,profile,creating=True)
        except IntegrityError:raise ValidationError('Usuario o matrícula no disponible. No se vinculan cuentas ajenas automáticamente.')
        record(request.user,school.institution_id,'school.user.created',user.pk,'Alta de cuenta en escuela '+str(school.pk)+'; tipo '+member.account_type)
        if student:record(request.user,school.institution_id,'academic.student.created',student.pk,'Alta académica junto con cuenta escolar')
        return Response({'id':user.pk},status=201)

class SchoolServiceInput(ServiceInput):
    kind = serializers.ChoiceField(choices=['service', 'administration', 'academic'], default='service')
    external_site = serializers.CharField(max_length=120, required=False)
    site = serializers.IntegerField(min_value=1, required=False)

    def validate(self, values):
        if bool(values.get('site')) == bool(values.get('external_site')):
            raise ValidationError('Seleccione una sede o escriba un nuevo espacio externo.')
        if values.get('external_site') and values['kind'] != 'academic':
            raise ValidationError('El nuevo espacio externo es para actividades académicas.')
        return values

class SchoolServiceCreate(AcademicView):
    @extend_schema(request=SchoolServiceInput,responses=OpenApiTypes.OBJECT)
    @transaction.atomic
    def post(self,request,pk):
        school=get_object_or_404(manageable(request.user),pk=pk);v=data(SchoolServiceInput,request)
        external=v.pop('external_site',None)
        if external:
            # Administrative grouping, not a claim that the external institution is a campus.
            from .models import Campus
            campus,_=Campus.objects.get_or_create(institution=school.institution,name='Espacios externos · '+school.name[:90])
            site,_=Site.objects.get_or_create(campus=campus,name=external,archived_at__isnull=True)
        else:
            site=get_object_or_404(Site,archived_at__isnull=True,pk=v.pop('site'),campus__institution_id=school.institution_id)
        if v['kind']=='academic' and school.code!='salud':
            raise ValidationError('Esta captura académica corresponde a la Escuela de Salud.')
        service=Service.objects.create(school=school,site=site,**v)
        record(request.user,school.institution_id,'school.service.created',service.pk,'Alta pendiente de confirmación',service)
        return Response({'id':service.pk},status=201)

class GrantInput(StrictSerializer):
    reader_school=serializers.IntegerField(min_value=1)
    starts=serializers.DateField()
    ends=serializers.DateField()
    rationale=serializers.CharField(min_length=5,max_length=2000)
    def validate(self,v):
        if v['starts']>v['ends']:raise ValidationError('Fechas inválidas.')
        return v

class SchoolGrants(AcademicView):
    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self,request,pk):
        school=get_object_or_404(manageable(request.user),pk=pk)
        return Response({'schools':[],'grants':[],'sharing_enabled':False})
    @extend_schema(request=GrantInput,responses=OpenApiTypes.OBJECT)
    def post(self,request,pk):
        get_object_or_404(manageable(request.user),pk=pk)
        from rest_framework.exceptions import PermissionDenied
        raise PermissionDenied('El acceso entre escuelas está deshabilitado por disposición institucional.')

class SchoolGrantRevoke(AcademicView):
    @extend_schema(request=ReasonInput,responses=OpenApiTypes.OBJECT)
    @transaction.atomic
    def post(self,request,pk,grant):
        school=get_object_or_404(manageable(request.user).select_for_update(),pk=pk);v=data(ReasonInput,request)
        g=get_object_or_404(SchoolAcademicGrant.objects.select_for_update(),pk=grant,school=school)
        if not g.revoked_at:
            g.revoked_at=timezone.now();g.save(update_fields=['revoked_at']);record(request.user,school.institution_id,'school.academic.revoked',g.pk,v['rationale'])
        return Response({'id':g.pk,'revoked_at':g.revoked_at})
