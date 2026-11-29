"""Personal academic workspace. Classification never grants operational authority."""
from django.db.models import Count, Sum
from django.shortcuts import get_object_or_404
from rest_framework.response import Response
from drf_spectacular.utils import extend_schema
from drf_spectacular.types import OpenApiTypes
from .academic import AcademicView, placement_item, practice_item
from .models import AcademicStudent, AcademicPlacement, AcademicPractice, SchoolMember, RoleAssignment
from .person_names import person_name
from .access import scopes
from .governance import managed_institutions
from .school_access import managed_schools
from .health_academic import STUDENTS, student_roles


def context(user):
    student=AcademicStudent.objects.filter(user=user).select_related('school').first()
    # Actual capabilities, including cashier history, not the "both" classification.
    from .cash import shifts
    work=bool(managed_institutions(user).exists() or managed_schools(user).exists()
              or scopes(user,{x[0] for x in RoleAssignment._meta.get_field('role').choices} - STUDENTS).exists()
              or shifts(user).exists())
    return {'student':{'id':student.pk,'school':student.school_id,'school_name':student.school.name if student.school else 'Escuela pendiente de confirmar'} if student else None,'can_work':work}

class WorkspaceContext(AcademicView):
    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self,request):return Response(context(request.user))

class StudentOverview(AcademicView):
    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self,request):
        s=get_object_or_404(AcademicStudent.objects.select_related('school','user'),user=request.user)
        member=SchoolMember.objects.filter(user=request.user,school_id=s.school_id).first()
        ps=AcademicPlacement.objects.filter(student=s).select_related('student__user','cycle__school','service__site','supervisor').order_by('-starts','id')
        rows=[]
        for p in ps:
            row=placement_item(p,request.user);row['can_manage']=False
            row['cycle_closed']=bool(p.cycle.closed_at)
            row['validated_minutes']=p.practices.filter(status='validated').aggregate(total=Sum('minutes'))['total'] or 0
            rows.append(row)
        states=list(AcademicPractice.objects.filter(placement__student=s).values('status').annotate(participations=Count('id'),minutes=Sum('minutes')).order_by('status'))
        pending=AcademicPractice.objects.filter(placement__student=s,status='returned',placement__revoked_at__isnull=True,placement__cycle__closed_at__isnull=True).count()
        return Response({'pending_corrections':pending,'student':{'id':s.pk,'name':person_name(s.user),'enrollment':s.enrollment,'program':s.program,'school':s.school_id,'school_name':s.school.name if s.school else 'Escuela pendiente de confirmar','email':s.user.email,'mobile':member.mobile if member else '', 'roles':student_roles(user=request.user)},'placements':rows,'states':states,'can_work':context(request.user)['can_work']})

class StudentPractices(AcademicView):
    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self,request):
        s=get_object_or_404(AcademicStudent,user=request.user)
        qs=AcademicPractice.objects.filter(placement__student=s).select_related('placement__student__user','placement__supervisor','placement__service','placement__cycle').order_by('-performed_on','-id')
        status=request.query_params.get('status')
        if status:qs=qs.filter(status=status)
        def render(p):
            row=practice_item(p,request.user);row.update(can_review=False,can_void=False)
            last=p.events.filter(action='return').order_by('-version').first()
            row['feedback']=last.rationale if last and p.status=='returned' else ''
            return row
        return self.page(request,qs,render)

class StudentReports(AcademicView):
    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self,request):
        from .academic_assessment import accessible_reports,report_item
        s=get_object_or_404(AcademicStudent,user=request.user)
        qs=accessible_reports(request.user).filter(closed_at__isnull=False,snapshot__students__contains=[{'id':s.pk}]).order_by('-created_at','-id')
        def render(row):
            item=report_item(row,request.user,selected=s.pk);item.update(can_close=False,can_reopen=False);return item
        return self.page(request,qs,render)
