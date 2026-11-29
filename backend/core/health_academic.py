"""Health teaching roles. Separate from clinical, agenda and school administration."""
from django.db.models import Q
from django.utils import timezone
from .access import scopes
from .models import RoleAssignment, AcademicStudent

ROLES = {'health_coordinator': 'Coordinador', 'health_advisor': 'Asesor',
         'health_intern': 'Pasante', 'health_trainee': 'Practicante'}
STUDENTS = {'health_intern', 'health_trainee'}

def services(user, role):
    return scopes(user, {role}).filter(school__code='salud')

def coordinates(user, service):
    return services(user, 'health_coordinator').filter(pk=service.pk).exists()

def supervisor_services(user):
    from .academic import SUPERVISE
    from .models import Service
    return Service.objects.filter(Q(pk__in=scopes(user, SUPERVISE)) |
        Q(pk__in=services(user, 'health_advisor'))).values_list('pk', flat=True)

def student_roles(user, service=None):
    today=timezone.localdate()
    qs=RoleAssignment.objects.filter(user=user,role__in=STUDENTS,service__school__code='salud',
        starts__lte=today,ends__gte=today,revoked_at__isnull=True,service__archived_at__isnull=True)
    if service is not None: qs=qs.filter(service_id=service)
    return [ROLES[r] for r in qs.values_list('role',flat=True).distinct()]

def validate_assignment(data, service, user):
    from rest_framework.exceptions import ValidationError
    role=data['role']
    if role not in ROLES:return
    if not service.school_id or service.school.code != 'salud':
        raise ValidationError('Estos roles académicos son exclusivos de la Escuela de Salud.')
    if role in STUDENTS:
        if data['substitutes']:raise ValidationError('La etapa del alumno no admite suplencias.')
        if not AcademicStudent.objects.filter(user=user,school=service.school).exists():
            raise ValidationError('Pasante y Practicante requieren registro académico en Salud.')
        if RoleAssignment.objects.filter(user=user,service=service,role__in=STUDENTS,
                revoked_at__isnull=True,starts__lte=data['ends'],ends__gte=data['starts']).exists():
            raise ValidationError('Ya existe una etapa de alumno para este servicio y periodo.')
