"""Authorization for identified clinical workflows, independent of agenda privileges."""
from datetime import timedelta
from zoneinfo import ZoneInfo

from django.conf import settings
from django.db.models import F, Q
from django.http import Http404
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from . import mfa
from .models import ClinicalAssignment, ClinicalAudit, ClinicalGrant, ClinicalPolicy, SchoolMember

CLINICIANS = {'professional', 'trainee'}
ARCHIVE = {'archive', 'reviewer'}
POLICY_DOCUMENTS = {'rules', 'privacy', 'treatment', 'media', 'teaching', 'research', 'publication'}
LIVE_APPROVALS = ('clinical_authority', 'privacy', 'paper_custody', 'dgis_route', 'incident_and_restore')


def require_clinical(request):
    if not settings.CLINICAL_ENABLED:
        raise Http404()
    if not mfa.status(request._request)['mfa_verified']:
        raise PermissionDenied('El expediente requiere MFA verificado.')


def health_policies():
    rows = ClinicalPolicy.objects.filter(
        service__school__code='salud', service__archived_at__isnull=True,
        site__archived_at__isnull=True, establishment__school_id=F('service__school_id'),
        site__campus__institution_id=F('service__school__institution_id'),
    )
    if settings.CLINICAL_REAL_CASES_ENABLED:
        rows = rows.filter(Q(rules__signature='paper_original') |
            Q(specialty='coordination', rules__live_coordination_approved=True))
    return rows


def grants(user, roles=None, *, at=None):
    if not user.is_authenticated or not user.is_active:
        return ClinicalGrant.objects.none()
    today = timezone.localdate(at or timezone.now(), ZoneInfo('America/Merida'))
    rows = ClinicalGrant.objects.filter(
        user=user, policy__in=health_policies(), revoked_at__isnull=True, starts__lte=today, ends__gte=today,
        policy__service__school_id__in=SchoolMember.objects.filter(user=user).values('school_id'),
    )
    return rows.filter(role__in=roles) if roles is not None else rows


def active_assignments(rows, at=None):
    today = timezone.localdate(at or timezone.now(), ZoneInfo('America/Merida'))
    return rows.filter(revoked_at__isnull=True).filter(
        Q(grant__role='professional', supervisor__isnull=True) |
        Q(
            grant__role='trainee', supervisor__role='professional', supervisor__revoked_at__isnull=True,
            supervisor__user__is_active=True, supervisor__starts__lte=today, supervisor__ends__gte=today,
            supervisor__policy_id=F('episode__policy_id'),
            supervisor__user_id__in=SchoolMember.objects.filter(school__code='salud').values('user_id'),
        ),
    )


def patient_assignments(user):
    return active_assignments(ClinicalAssignment.objects.filter(
        grant__in=grants(user, CLINICIANS), grant__policy_id=F('episode__policy_id'),
        episode__record__person__school_id=F('episode__policy__service__school_id'),
        episode__record__establishment_id=F('episode__policy__establishment_id'),
    ))


def access_episode(user, episode, roles=CLINICIANS):
    if (episode.record.person.school_id != episode.policy.service.school_id or
            episode.record.establishment_id != episode.policy.establishment_id):
        raise Http404()
    if roles & CLINICIANS:
        assigned = patient_assignments(user).filter(episode=episode, grant__role__in=roles).select_related('grant', 'supervisor').first()
        if assigned:
            if assigned.supervisor_id and not grants(assigned.supervisor.user, {'professional'}).filter(pk=assigned.supervisor_id).exists():
                raise Http404()
            return assigned.grant.role
    role = grants(user, roles - CLINICIANS).filter(policy=episode.policy).values_list('role', flat=True).first()
    if not role:
        raise Http404()
    return role


def audit(episode, actor, action, item=None):
    ClinicalAudit.objects.create(
        episode=episode, actor=actor, action=action, object_id=str(item or ''),
    )


def validate_policy(policy, *, clinical=True):
    if not policy.enabled:
        raise ValidationError('La versión institucional está deshabilitada.')
    if not clinical:
        return
    if policy.specialty == 'coordination' or not policy.site.campus.institution_id:
        raise ValidationError('La sede no está habilitada para este expediente.')
    if not isinstance(policy.rules, dict):
        raise ValidationError('Falta configurar la política aprobada.')
    docs = policy.documents
    if not isinstance(docs, dict) or any(
        not isinstance(docs.get(k), dict) or not isinstance(docs[k].get('text'), str) or not docs[k]['text'].strip()
        or not isinstance(docs[k].get('version'), str) or not 1 <= len(docs[k]['version']) <= 40
        for k in ({'rules', 'privacy', 'treatment'} if policy.rules.get('signature') == 'paper_original'
            and not policy.rules.get('mobile_capture') else {'rules', 'privacy', 'treatment', 'media'})
    ):
        raise ValidationError('Faltan documentos institucionales versionados de la sede.')
    method = policy.rules.get('signature')
    if method == 'supervised_pilot' and not settings.CLINICAL_REAL_CASES_ENABLED:
        return
    if method != 'paper_original':
        raise ValidationError('Seleccione el mecanismo de firma autorizado para el entorno.')
    approvals = policy.rules.get('live_approvals', {})
    required = [*LIVE_APPROVALS]
    for flag in ('mobile_capture', 'paper_import'):
        if policy.rules.get(flag):
            required.append(flag)
    if not isinstance(approvals, dict) or any(
        not isinstance(approvals.get(item), str) or not 1 <= len(approvals[item].strip()) <= 400 for item in required
    ):
        raise ValidationError('Faltan referencias institucionales del uso de casos reales.')
    if not policy.establishment.address or not policy.service.confirmed:
        raise ValidationError('Verifique el domicilio del establecimiento y la confirmación del servicio.')
    if not settings.CLINICAL_REAL_CASES_ENABLED:
        raise ValidationError('La habilitación de casos reales está desactivada en este entorno.')


def policy_ready(policy):
    try:
        validate_policy(policy)
    except ValidationError:
        return False
    return True


def allows_feature(policy, feature):
    if policy.rules.get('signature') != 'paper_original':
        return True
    return policy.rules.get(feature) is True


def current_authorization(episode, purpose):
    return episode.authorizations.filter(purpose=purpose, replacement__isnull=True).first()


def capture_allowed(episode):
    authorization = current_authorization(episode, 'media')
    return bool(authorization and authorization.decision == 'accepted')


def same_day_allowed(policy, options, starts, ends, existing):
    """Only sharing a day with another service is subject to coordination rules."""
    if not existing:
        return True
    if not options:
        return False
    margins = policy.rules.get('travel_minutes', {})
    for booking in existing:
        margin = margins.get(str(booking['site']), {}).get(str(policy.site_id)) if isinstance(margins.get(str(booking['site'])), dict) else None
        if starts < booking['ends']:
            margin = margins.get(str(policy.site_id), {}).get(str(booking['site'])) if isinstance(margins.get(str(policy.site_id)), dict) else None
        if type(margin) is not int or not 0 <= margin <= 360:
            return False
        gap = timedelta(minutes=margin)
        if not (starts >= booking['ends'] + gap or ends + gap <= booking['starts']):
            return False
    return True
