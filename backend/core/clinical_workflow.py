"""Clinical workflow with transactional authorship, release and attendance."""
import hashlib
import json
from datetime import date
from zoneinfo import ZoneInfo

from django.conf import settings
from django.core.serializers.json import DjangoJSONEncoder
from django.db import transaction
from django.http import Http404
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from .clinical_access import access_episode, audit, capture_allowed, current_authorization, grants, validate_policy
from .models import ClinicalAssignment, ClinicalAttendance, ClinicalEpisode
from .workflow import Conflict

CLOSED = {'discharged', 'abandoned', 'administrative', 'suspended', 'declined', 'referred'}


def json_value(data):
    return json.loads(json.dumps(data, cls=DjangoJSONEncoder))


def check_revision(obj, revision):
    if obj.revision != revision:
        raise Conflict()


def update_revision(obj, *fields):
    obj.revision += 1
    obj.save(update_fields=[*fields, 'revision'])


def local_day(episode, value):
    return timezone.localtime(value, ZoneInfo(episode.policy.site.timezone)).date()


def age_at(identity, day):
    if identity.get('birth_date'):
        born = date.fromisoformat(identity['birth_date'])
        return day.year - born.year - ((day.month, day.day) < (born.month, born.day))
    return identity.get('age')


def check_identity(identity, day):
    years = age_at(identity, day)
    if years is None or not 0 <= years <= 130:
        raise ValidationError('Verifique la edad y la fecha de nacimiento.')
    if years < 18 and not (identity.get('representative') and identity.get('representation_evidence')):
        raise ValidationError('Verifique la representación del paciente menor de edad.')
    return years


def validate_session(episode, session, *, clinical_act=False):
    if (session.person_id != episode.record.person_id or session.service_id != episode.policy.service_id or
            session.site_id != episode.policy.site_id):
        raise Http404()
    if clinical_act and session.status != 'attended':
        raise ValidationError('Registre la asistencia antes de anotar el acto clínico.')


def assign(episode, grant, actor):
    supervisor = None
    if grant.role == 'trainee':
        supervisor = grants(actor, {'professional'}).filter(policy=episode.policy).first()
        if not supervisor:
            raise PermissionDenied('El practicante requiere un profesional supervisor de la sede.')
    assignment, created = ClinicalAssignment.objects.get_or_create(
        episode=episode, grant=grant, revoked_at__isnull=True,
        defaults={'supervisor': supervisor, 'assigned_by': actor},
    )
    if created:
        audit(episode, actor, 'assignment.created', assignment.pk)
    return assignment


def validate_release(episode, note):
    if note.care_at > timezone.now():
        raise ValidationError('La fecha del acto debe ser anterior a su firma.')
    if note.session_id:
        validate_session(episode, note.session, clinical_act=True)
    identity = episode.record.identity
    check_identity(identity, local_day(episode, note.care_at))
    for purpose in ('rules', 'privacy'):
        authorization = current_authorization(episode, purpose)
        if not authorization or authorization.decision != 'accepted':
            raise ValidationError('Registre entrega del aviso y acuse del reglamento de la sede.')
    treatment = current_authorization(episode, 'treatment')
    authorized = treatment and treatment.decision == 'accepted'
    data = note.data
    if note.kind in {'assessment', 'evolution', 'reassessment'}:
        keys = {'subjective', 'objective', 'analysis', 'plan', 'prognosis'}
        if note.kind == 'assessment':
            keys.add('goals')
        if note.kind == 'evolution':
            keys.add('intervention')
        if episode.policy.specialty == 'readaptation' and note.kind in {'assessment', 'reassessment'}:
            keys.update({'protocol', 'progression'})
        if any(not data.get(key) for key in keys):
            raise ValidationError('Complete el contenido clínico requerido para este tipo de nota.')
    screening = episode.intake.get('screening')
    if note.kind == 'assessment':
        if not episode.intake.get('complaint') or screening != 'continue':
            raise ValidationError('El profesional debe resolver la revisión de alertas antes de validar la valoración.')
        if episode.policy.rules.get('socioeconomic_required') and not episode.intake.get('socioeconomic'):
            raise ValidationError('Complete el estudio socioeconómico de primera visita.')
    if note.kind in {'assessment', 'evolution', 'reassessment', 'home_program'} and (not authorized or screening != 'continue'):
        raise ValidationError('La intervención exige plan autorizado y revisión clínica vigente.')
    if note.kind == 'home_program' and not (data.get('plan') and data.get('safety')):
        raise ValidationError('Indique el programa y las precauciones.')
    if note.kind == 'referral' and not (data.get('destination') and data.get('plan')):
        raise ValidationError('Documente el destino y motivo de referencia.')
    if note.kind == 'closure' and (data.get('outcome') not in CLOSED or not data.get('plan')):
        raise ValidationError('Registre motivo de cierre e indicaciones de continuidad.')
    if note.kind == 'amendment' and not data.get('analysis'):
        raise ValidationError('Indique motivo y contenido de la adenda.')
    if note.files.exclude(status='approved').exclude(status__in=['returned','rejected','expired']).exists():
        raise ValidationError('Revise los adjuntos antes de firmar.')
    if note.files.filter(status='approved').exists() and not capture_allowed(episode):
        raise ValidationError('Revise la autorización gráfica antes de incorporar los adjuntos.')


def paper_content(note, signer):
    episode = note.episode
    author = note.author
    return json_value({
        'episode': episode.public_id,
        'folio': episode.record.public_id,
        'note': note.public_id,
        'note_revision': note.revision,
        'establishment': {'name': episode.policy.establishment.name, 'address': episode.policy.establishment.address},
        'site': episode.policy.site.name,
        'service': episode.policy.service.name,
        'policy': episode.policy.version,
        'patient': f'{episode.record.person.first_name} {episode.record.person.last_name}',
        'age': age_at(episode.record.identity, local_day(episode, note.care_at)),
        'identity': episode.record.identity,
        'intake': {k:v for k,v in episode.intake.items() if k != 'socioeconomic'} if note.kind == 'assessment' else None,
        'author': {'id': author.pk, 'name': author.get_full_name() or author.get_username()},
        'signer': {'id': signer.pk, 'name': signer.get_full_name() or signer.get_username()},
        'care_at': note.care_at,
        'session': note.session.public_id if note.session_id else None,
        'amendment_of': note.amendment_of.public_id if note.amendment_of_id else None,
        'kind': note.kind, 'data': note.data,
        'files': [{'id': str(f.public_id), 'digest': f.digest} for f in note.files.filter(status='approved').order_by('pk')],
    })


def content_digest(content):
    return hashlib.sha256(json.dumps(content, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()


def sign_note(request, note, evidence):
    episode = note.episode
    validate_policy(episode.policy)
    validate_release(episode, note)
    now = timezone.now()
    snapshot = paper_content(note, request.user)
    method = episode.policy.rules['signature']
    paper = None
    if method == 'paper_original':
        digest = content_digest(snapshot)
        if not evidence.get('paper_compared') or evidence.get('paper_code', '').lower() != digest[:12]:
            raise ValidationError('Coteje el original firmado de la versión vigente y capture su código.')
        day = evidence.get('paper_signed_on')
        if not evidence.get('paper_reference') or not day or not local_day(episode,note.care_at) <= day <= local_day(episode,now):
            raise ValidationError('Capture la referencia física y la fecha válida de la firma autógrafa.')
        paper = {'digest': digest, 'reference': evidence['paper_reference'], 'signed_on': day.isoformat()}
    elif any(key.startswith('paper_') for key in evidence):
        raise ValidationError('Esta política está destinada al ensayo de firma.')
    note.signer = request.user
    note.signed_at = now
    note.snapshot = json_value({**snapshot, 'signed_at': now, 'signature_method': method, **({'paper':paper} if paper else {})})
    note.signed_digest = content_digest(note.snapshot)
    note.status = 'signed'
    note.review_message = ''
    update_revision(note, 'signer', 'signed_at', 'snapshot', 'signed_digest', 'status', 'review_message')
    if note.kind == 'assessment' and episode.status == 'draft':
        episode.status = 'active'
        update_revision(episode, 'status')
    if note.kind == 'closure':
        episode.status = note.data['outcome']
        update_revision(episode, 'status')
    record = episode.record
    if record.last_care_at is None or note.care_at > record.last_care_at:
        record.last_care_at = note.care_at
        record.save(update_fields=['last_care_at'])
    audit(episode, request.user, 'note.signed', note.public_id)


def attendance_changed(session, actor, before):
    """Called while the agenda holds the person and appointment locks."""
    if not settings.CLINICAL_ENABLED or session.status == before:
        return
    link = ClinicalAttendance.objects.filter(session=session).first()
    if not link:
        return
    episode = ClinicalEpisode.objects.select_for_update().get(pk=link.episode_id)
    if not episode.policy.enabled:
        return
    threshold = episode.policy.rules.get('absence_threshold')
    if type(threshold) is not int or threshold < 1:
        return
    absences = episode.attendance.filter(session__status='absent').count()
    if episode.status == 'active' and session.status == 'absent' and absences >= threshold:
        episode.status = 'administrative'
        update_revision(episode, 'status')
        audit(episode, actor, 'attendance.administrative_discharge', session.public_id)
    elif episode.status == 'administrative' and before == 'absent' and absences < threshold:
        audit(episode, actor, 'attendance.discharge_review_required', session.public_id)


def carry_attendance(original, replacement, actor):
    if not settings.CLINICAL_ENABLED:
        return
    link = ClinicalAttendance.objects.filter(session=original).select_related('episode__policy').first()
    if not link or link.episode.status != 'active' or link.episode.policy.site_id != replacement.site_id:
        return
    item, created = ClinicalAttendance.objects.get_or_create(session=replacement, defaults={'episode':link.episode})
    if created:
        audit(link.episode,actor,'session.replacement_linked',item.session.public_id)
