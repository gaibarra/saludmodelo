"""Authenticated clinical records API."""
from collections.abc import Mapping
from datetime import timedelta
from zoneinfo import ZoneInfo

from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Exists, F, OuterRef, Q
from django.http import Http404
from django.template.response import TemplateResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from . import clinical_serializers as inputs
from .clinical_access import (
    ARCHIVE, CLINICIANS, access_episode, allows_feature, audit, current_authorization, grants, health_policies,
    patient_assignments, policy_ready, require_clinical, validate_policy,
)
from .clinical_workflow import (
    CLOSED, assign, check_identity, check_revision, content_digest, json_value, local_day, paper_content, sign_note, update_revision, validate_release, validate_session,
)
from .models import (
    CalendarPerson, CalendarSession, ClinicalAssignment, ClinicalAttendance, ClinicalAuthorization,
    ClinicalEpisode, ClinicalFile, ClinicalGrant, ClinicalNote, ClinicalRecord,
)
from .workflow import Conflict


def private(data, status=200):
    reply = Response(data, status=status)
    reply['Cache-Control'] = 'private, no-store'
    return reply


def parse(serializer, request):
    if not isinstance(request.data, Mapping):
        raise ValidationError("Se requiere un objeto de datos.")
    form = serializer(data=request.data)
    form.is_valid(raise_exception=True)
    return form.validated_data


class ClinicalView(APIView):
    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        require_clinical(request)

    def finalize_response(self, request, response, *args, **kwargs):
        reply = super().finalize_response(request, response, *args, **kwargs)
        reply['Cache-Control'] = 'private, no-store'
        return reply


def episode_for(user, identifier, roles=CLINICIANS, *, lock=False):
    rows = ClinicalEpisode.objects.select_related('policy__service','policy__establishment','policy__site','record__person')
    if lock:
        rows = rows.select_for_update(of=('self','record'), no_key=True)
    episode = get_object_or_404(rows, public_id=identifier)
    role = access_episode(user, episode, roles)
    return episode, role


def note_item(item):
    return {
        'id': str(item.public_id), 'kind': item.kind, 'status': item.status, 'care_at': item.care_at,
        'author': item.author.get_full_name() or item.author.get_username(), 'author_id': item.author_id,
        'signer': item.snapshot.get('signer', {}).get('name') if item.signed_at else None,
        'signed_at': item.signed_at, 'signed_digest': item.signed_digest, 'revision': item.revision,
        'data': item.data, 'snapshot': item.snapshot or None, 'review_message': item.review_message,
        'session': str(item.session.public_id) if item.session_id else None,
        'amendment_of': str(item.amendment_of.public_id) if item.amendment_of_id else None,
    }


def file_item(item):
    return {
        'id': str(item.public_id), 'category': item.category, 'format': item.format,
        'name': item.name, 'description': item.description, 'status': item.status, 'review_message': item.review_message,
        'note': str(item.note.public_id) if item.note_id else None, 'created_at': item.created_at,
        'received': item.received_bytes, 'size': item.expected_bytes, 'digest': item.digest,
        'pages': item.pages, 'meta': item.meta, 'episode': str(item.episode.public_id), 'uploader_id': item.uploader_id,
    }


def episode_item(episode, role):
    person = episode.record.person
    policy = episode.policy
    return {
        'id': str(episode.public_id), 'person': person.pk, 'school': person.school_id,
        'name': f'{person.first_name} {person.last_name}', 'folio': str(episode.record.public_id),
        'status': episode.status, 'source': episode.source, 'revision': episode.revision,
        'service': policy.service.name, 'service_id': policy.service_id, 'site': policy.site.name,
        'site_id': policy.site_id, 'timezone': policy.site.timezone, 'role': role,
        'specialty': policy.specialty, 'policy': policy.version, 'enabled': policy.enabled,
        'initial_session': str(episode.initial_session.public_id) if episode.initial_session_id else None,
        'documents': policy.documents, 'rules': {'socioeconomic_required': policy.rules.get('socioeconomic_required', False),
            'signature': policy.rules.get('signature'), 'mobile_capture': allows_feature(policy,'mobile_capture'),
            'paper_import': allows_feature(policy,'paper_import') },
    }


class Episodes(ClinicalView):
    @extend_schema(operation_id='clinical_episodes_list', responses=OpenApiTypes.OBJECT)
    def get(self, request):
        assignments = patient_assignments(request.user)
        archive = grants(request.user, ARCHIVE)
        coordination = grants(request.user, {'coordinator'}).filter(policy__coordination=True).exists()
        archive_ids = [policy.pk for policy in health_policies().filter(enabled=True,
            pk__in=grants(request.user, {'archive'}).values('policy_id')).select_related('establishment','site__campus','service')
            if policy_ready(policy) and allows_feature(policy,'paper_import')]
        policies = list(grants(request.user, {'archive'}).filter(policy_id__in=archive_ids).values(
            'policy_id', 'policy__service__name', 'policy__site__name', 'policy__service__school_id',
        ).distinct())
        if not (assignments.exists() or archive.exists() or coordination or grants(request.user, {'professional'}).exists()):
            raise Http404()
        coordinations = grants(request.user, {'coordinator'}).filter(policy__coordination=True, policy__enabled=True)
        rows = ClinicalEpisode.objects.filter(
            Q(pk__in=assignments.values('episode_id')) | Q(policy_id__in=archive.values('policy_id'), source='paper') |
            Q(policy_id__in=coordinations.values('policy_id'), status__in=['draft','active']),
        ).select_related('record__person','policy__service','policy__site','initial_session').order_by('-created_at')
        result = []
        for row in rows[:200]:
            role = access_episode(request.user, row, CLINICIANS | ARCHIVE | {'coordinator'})
            result.append(episode_item(row, role))
        return private({'results': result, 'archive_policies': policies, 'coordination': coordination, 'user': request.user.pk})

    @extend_schema(request=inputs.OpenEpisode, responses={201: OpenApiTypes.OBJECT, 200: OpenApiTypes.OBJECT})
    @transaction.atomic
    def post(self, request):
        values = parse(inputs.OpenEpisode, request)
        mode = values['source']
        session = None
        permitted = grants(request.user, {'professional'} if mode == 'digital' else {'archive'})
        if mode == 'digital':
            session = get_object_or_404(CalendarSession, public_id=values['session'])
            policy = get_object_or_404(health_policies(), enabled=True, service=session.service, site=session.site, pk__in=permitted.values('policy_id'))
            if session.status != 'attended':
                raise ValidationError('Se requiere asistencia registrada en la cita de valoración.')
            person_id = session.person_id
        else:
            policy = get_object_or_404(health_policies(), enabled=True, pk=values['policy'], pk__in=permitted.values('policy_id'))
            person_id = values['person']
        validate_policy(policy)
        if mode == 'paper' and not allows_feature(policy,'paper_import'):
            raise ValidationError('La incorporación de legajos aún no está habilitada para esta sede.')
        get_user_model().objects.select_for_update(no_key=True).get(pk=request.user.pk)
        person = get_object_or_404(CalendarPerson.objects.select_for_update(), pk=person_id, school_id=policy.service.school_id)
        if session:
            session = get_object_or_404(CalendarSession.objects.select_for_update(), pk=session.pk, status='attended')
        previous = ClinicalEpisode.objects.filter(opened_by=request.user, request_key=values['request_key']).first()
        if previous:
            if previous.record.person_id != person_id or previous.policy_id != policy.pk or previous.source != mode:
                raise Conflict()
            if session and previous.initial_session_id != session.pk:
                raise Conflict()
            return private(episode_item(previous, access_episode(request.user, previous, CLINICIANS | ARCHIVE)))
        record, _ = ClinicalRecord.objects.get_or_create(person=person, establishment=policy.establishment)
        if session:
            existing = ClinicalEpisode.objects.filter(initial_session=session).first()
            if not existing:
                existing = record.episodes.filter(policy__service=policy.service, policy__site=policy.site,
                    status__in=['draft','active']).first()
            if existing:
                return private(episode_item(existing, access_episode(request.user, existing)))
        episode = ClinicalEpisode.objects.create(record=record, policy=policy, opened_by=request.user,
            initial_session=session, status='draft' if session else 'import', source=mode, request_key=values['request_key'])
        if mode == 'digital':
            assign(episode, permitted.filter(policy=policy).order_by('-starts','pk').first(), request.user)
        audit(episode, request.user, 'episode.opened', episode.public_id)
        return private(episode_item(episode, 'professional' if session else 'archive'), 201)


class EpisodeView(ClinicalView):
    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self, request, episode_id):
        episode, role = episode_for(request.user, episode_id, CLINICIANS | ARCHIVE | {'coordinator'})
        if role == 'coordinator':
            if not episode.policy.enabled or not episode.policy.coordination:
                raise Http404()
            metadata = episode_item(episode, role)
            metadata.pop('documents')
            return private(metadata)
        if role in ARCHIVE and episode.source != 'paper':
            raise Http404()
        notes = episode.notes.select_related('author','session','amendment_of') if role in CLINICIANS else episode.notes.none()
        files = episode.files.select_related('note','episode')
        if role in ARCHIVE:
            files = files.filter(category='paper')
        else:
            files = files.filter(Q(status='approved') | Q(uploader=request.user) | Q(status='review', note_id__isnull=False, note__author_id__in=episode.assignments.filter(supervisor__user=request.user, revoked_at__isnull=True).values('grant__user_id')) | Q(status='review', note__author=request.user))
        audit(episode, request.user, 'episode.viewed')
        authorizations = [] if role in ARCHIVE else list(episode.authorizations.filter(replacement__isnull=True).values(
            'purpose','decision','document_version','signed_by','capacity','evidence','created_at',
        ))
        return private({
            **episode_item(episode, role), 'identity': episode.record.identity, 'identity_revision': episode.record.identity_revision,
            'intake': visible_intake(episode, role), 'notes': [note_item(n) for n in notes.order_by('-care_at','-pk')[:200]],
            'files': [file_item(f) for f in files.order_by('-created_at')[:200]], 'authorizations': authorizations,
            'historical_continuity': episode.intake.get('historical_continuity', []) if role in CLINICIANS else [],
            'historical_files': [file_item(f) for f in available_archives(episode).select_related('episode').order_by('-created_at')[:200]] if role in CLINICIANS else [],
            'attendance_review': attendance_review_pending(episode) if role in CLINICIANS else False,
            'attendance': [{'id': str(item.session.public_id), 'status': item.session.status, 'starts': item.session.starts}
                for item in episode.attendance.select_related('session').order_by('-session__starts')[:100]] if role in CLINICIANS else [],
        })

    @extend_schema(request=inputs.EpisodeUpdate, responses=OpenApiTypes.OBJECT)
    @transaction.atomic
    def patch(self, request, episode_id):
        episode, role = episode_for(request.user, episode_id, CLINICIANS | {'archive'}, lock=True)
        values = parse(inputs.EpisodeUpdate, request)
        check_revision(episode, values['revision'])
        validate_policy(episode.policy)
        if role == 'archive' and (episode.source != 'paper' or episode.status != 'import' or 'intake' in values):
            raise Http404()
        if 'identity' not in values and 'intake' not in values:
            raise ValidationError('Envíe datos de identidad o entrevista.')
        if 'identity' in values:
            if role == 'archive' and episode.record.identity:
                raise ValidationError('Conserve la identidad vigente. Solicite al responsable revisar cualquier diferencia del original.')
            if values.get('identity_revision') != episode.record.identity_revision:
                raise Conflict()
            identity = json_value(values['identity'])
            check_identity(identity, local_day(episode, timezone.now()))
            episode.record.identity = identity
            episode.record.identity_revision += 1
            episode.record.save(update_fields=['identity','identity_revision'])
        if 'intake' in values:
            if episode.status not in {'draft','active'}:
                raise ValidationError('El episodio está cerrado.')
            if role == 'trainee' and values['intake']['screening'] != episode.intake.get('screening','pending'):
                raise PermissionDenied('La decisión ante alertas corresponde al profesional.')
            incoming = json_value(values['intake'])
            if role == 'trainee' and 'socioeconomic' in incoming:
                raise PermissionDenied('El estudio socioeconómico requiere acceso profesional.')
            preserved = {k: episode.intake[k] for k in ('socioeconomic','historical_continuity','administrative_reviews') if k in episode.intake}
            episode.intake = {**preserved, **incoming}
        update_revision(episode, 'intake')
        audit(episode, request.user, 'episode.updated')
        if (episode.source == 'digital' and episode.record.identity and episode.intake.get('complaint')
                and episode.intake.get('screening') in {'continue','defer','refer'}
                and not episode.audit_events.filter(action='intake.completed').exists()):
            audit(episode, request.user, 'intake.completed')
        return private({'revision': episode.revision})


class EpisodeTeam(ClinicalView):
    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self, request, episode_id):
        episode, role = episode_for(request.user, episode_id, {'professional', 'coordinator'})
        today = local_day(episode, timezone.now())
        users = ClinicalGrant.objects.filter(policy=episode.policy, role__in=CLINICIANS, starts__lte=today, ends__gte=today,
            revoked_at__isnull=True, user__is_active=True, user__schoolmember__school_id=episode.policy.service.school_id).select_related('user')
        current = set(episode.assignments.filter(revoked_at__isnull=True).values_list('grant_id', flat=True))
        return private({'results': [{'id': g.pk, 'name': g.user.get_full_name() or g.user.get_username(),
            'role': g.role, 'assigned': g.pk in current, 'can_assign': role == 'professional' or g.role == 'professional'}
            for g in users.order_by('user__last_name','user__first_name')[:200]]})

    @extend_schema(request=inputs.ClinicalAssignmentInput, responses=OpenApiTypes.OBJECT)
    @transaction.atomic
    def post(self, request, episode_id):
        episode, actor_role = episode_for(request.user, episode_id, {'professional', 'coordinator'}, lock=True)
        values = parse(inputs.ClinicalAssignmentInput, request)
        validate_policy(episode.policy)
        target = get_object_or_404(ClinicalGrant, pk=values['grant'], policy=episode.policy, role__in=CLINICIANS)
        if actor_role == 'coordinator' and target.role != 'professional':
            raise PermissionDenied('Sólo el supervisor clínico puede asignar practicantes.')
        if values['action'] == 'assign':
            if not grants(target.user, CLINICIANS).filter(pk=target.pk).exists():
                raise ValidationError('El nombramiento no está vigente.')
            assign(episode, target, request.user)
        else:
            rows = episode.assignments.filter(revoked_at__isnull=True).filter(Q(grant=target) | Q(supervisor=target))
            if rows.update(revoked_at=timezone.now()):
                audit(episode, request.user, 'assignment.revoked', target.pk)
        return private({'status': 'ok'})


class EpisodeAuthorizations(ClinicalView):
    @extend_schema(request=inputs.AuthorizationInput, responses={201: OpenApiTypes.OBJECT})
    @transaction.atomic
    def post(self, request, episode_id):
        episode, _ = episode_for(request.user, episode_id, {'professional'}, lock=True)
        validate_policy(episode.policy)
        values = parse(inputs.AuthorizationInput, request)
        check_revision(episode, values.pop('revision'))
        purpose = values['purpose']
        document = episode.policy.documents.get(purpose)
        if not isinstance(document, dict) or values['document_version'] != document.get('version') or not document.get('text'):
            raise ValidationError('Use la versión institucional vigente para esa finalidad.')
        identity = episode.record.identity
        age = check_identity(identity, local_day(episode, timezone.now()))
        if age < 18 and values['capacity'] != 'representative':
            raise ValidationError('Registre la firma de la persona representante del menor.')
        if values['capacity'] == 'representative' and values['signed_by'].casefold() != identity.get('representative', '').casefold():
            raise ValidationError('El firmante debe corresponder a la representación verificada.')
        old = current_authorization(episode, purpose)
        if values['decision'] == 'revoked' and (not old or old.decision != 'accepted'):
            raise ValidationError('Sólo se revoca una autorización vigente.')
        row = ClinicalAuthorization.objects.create(episode=episode, actor=request.user, replaces=old,
            document_text=document['text'], **values)
        update_revision(episode, 'intake')
        audit(episode, request.user, f'authorization.{row.decision}', row.pk)
        return private({'revision': episode.revision}, 201)


class EpisodeSession(ClinicalView):
    @extend_schema(request=inputs.AppointmentLink, responses={201: OpenApiTypes.OBJECT})
    @transaction.atomic
    def post(self, request, episode_id):
        values = parse(inputs.AppointmentLink, request)
        session = get_object_or_404(CalendarSession.objects.select_for_update(), public_id=values['session'])
        episode, _ = episode_for(request.user, episode_id, {'professional'}, lock=True)
        validate_policy(episode.policy)
        validate_session(episode, session)
        if episode.status != 'active' or session.status not in {'confirmed','attended','absent'} or session.pk == episode.initial_session_id:
            raise ValidationError('Vincule una cita confirmada de seguimiento a un episodio activo.')
        entry, created = ClinicalAttendance.objects.get_or_create(session=session, defaults={'episode': episode})
        if entry.episode_id != episode.pk:
            raise Conflict()
        if created:
            audit(episode, request.user, 'session.linked', session.public_id)
        return private({'id': str(session.public_id)}, 201)


class EpisodeNotes(ClinicalView):
    @extend_schema(request=inputs.NoteInput, responses={200: OpenApiTypes.OBJECT, 201: OpenApiTypes.OBJECT})
    @transaction.atomic
    def post(self, request, episode_id):
        episode, _ = episode_for(request.user, episode_id, lock=True)
        validate_policy(episode.policy)
        values = parse(inputs.NoteInput, request)
        old = episode.notes.filter(author=request.user, request_key=values['request_key']).first()
        if old:
            incoming_session = values.get('session')
            incoming_parent = values.get('amendment_of')
            if (old.kind != values['kind'] or old.care_at != values['care_at']
                    or (old.session.public_id if old.session else None) != incoming_session
                    or (old.amendment_of.public_id if old.amendment_of else None) != incoming_parent):
                raise Conflict()
            return private(note_item(old))
        kind = values['kind']
        if episode.status == 'draft' and kind not in {'assessment','referral','closure','amendment'}:
            raise ValidationError('Concluya primero la valoración inicial.')
        if episode.status in CLOSED | {'archived','import'} and kind not in {'amendment','closure'}:
            raise ValidationError('Seleccione un episodio activo.')
        amendment_id = values.pop('amendment_of', None)
        amendment = None
        if kind == 'amendment':
            amendment = get_object_or_404(episode.notes, public_id=amendment_id, status='signed')
        elif amendment_id:
            raise ValidationError('Indique la nota previa sólo para una adenda.')
        session_id = values.pop('session', None)
        session = None
        if kind == 'evolution' and not session_id:
            raise ValidationError('La evolución debe vincularse a una sesión atendida.')
        if session_id:
            session = get_object_or_404(CalendarSession, public_id=session_id)
            validate_session(episode, session, clinical_act=True)
            if (session.pk != episode.initial_session_id and not episode.attendance.filter(session=session).exists()):
                raise ValidationError('La cita no está vinculada a este episodio.')
            if kind == 'evolution' and episode.notes.filter(kind=kind, session=session).exists():
                raise Conflict()
        if values['care_at'] > timezone.now():
            raise ValidationError('La fecha del acto no puede ser futura.')
        values['data'] = json_value(values['data'])
        note = ClinicalNote.objects.create(episode=episode, author=request.user, session=session, amendment_of=amendment, **values)
        audit(episode, request.user, 'note.created', note.public_id)
        return private(note_item(note), 201)


def note_for(episode, identifier):
    return get_object_or_404(episode.notes.select_related('author','session','amendment_of'), public_id=identifier)


class NoteView(ClinicalView):
    @extend_schema(request=inputs.NotePatch, responses=OpenApiTypes.OBJECT)
    @transaction.atomic
    def patch(self, request, episode_id, note_id):
        episode, _ = episode_for(request.user, episode_id, lock=True)
        validate_policy(episode.policy)
        note = note_for(episode, note_id)
        values = parse(inputs.NotePatch, request)
        check_revision(note, values['revision'])
        if note.author_id != request.user.pk or note.status not in {'draft','returned'}:
            raise PermissionDenied('Edición reservada al autor del borrador.')
        note.data = json_value(values['data'])
        update_revision(note, 'data')
        audit(episode, request.user, 'note.updated', note.public_id)
        return private(note_item(note))


def require_supervisor(user, episode, author_id):
    if user.pk == author_id:
        return
    if not episode.assignments.filter(
        supervisor__in=grants(user, {'professional'}), revoked_at__isnull=True,
        grant__user_id=author_id, grant__role='trainee', grant__revoked_at__isnull=True,
    ).exists():
        raise PermissionDenied('Requiere el supervisor asignado al autor.')


class NoteReview(ClinicalView):
    @extend_schema(request=inputs.ClinicalNoteReviewInput, responses=OpenApiTypes.OBJECT)
    @transaction.atomic
    def post(self, request, episode_id, note_id):
        episode, role = episode_for(request.user, episode_id, lock=True)
        validate_policy(episode.policy)
        note = note_for(episode, note_id)
        values = parse(inputs.ClinicalNoteReviewInput, request)
        check_revision(note, values['revision'])
        action = values['action']
        if action == 'submit':
            if note.author_id != request.user.pk or note.status not in {'draft','returned'}:
                raise PermissionDenied('Envío reservado al autor del borrador.')
            note.status = 'review'
            note.review_message = ''
        else:
            if role != 'professional':
                raise PermissionDenied('Se requiere un profesional autorizado.')
            require_supervisor(request.user, episode, note.author_id)
            if note.status != 'review':
                raise ValidationError('La nota debe estar en revisión.')
            if action == 'sign':
                sign_note(request, note, values)
                return private(note_item(note))
            if not values['message']:
                raise ValidationError('Indique el motivo de devolución.')
            note.status = 'returned'
            note.review_message = values['message']
        update_revision(note, 'status', 'review_message')
        audit(episode, request.user, f'note.{action}', note.public_id)
        return private(note_item(note))


class ArchivePeople(ClinicalView):
    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self, request):
        query = request.query_params.get('q', '').strip()
        if not 2 <= len(query) <= 100:
            return private({'results': []})
        policies = grants(request.user, {'archive'}).filter(policy__enabled=True)
        rows = CalendarPerson.objects.filter(school_id__in=policies.values('policy__service__school_id'))
        for word in query.split():
            rows = rows.filter(Q(first_name__icontains=word) | Q(last_name__icontains=word) | Q(folio__icontains=word))
        return private({'results': [{'id': p.pk,'school': p.school_id,'folio': str(p.folio),
            'name': f'{p.first_name} {p.last_name}'} for p in rows.order_by('last_name','first_name')[:30]]})


class AppointmentClinicalAccess(ClinicalView):
    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self, request, session_id):
        session = get_object_or_404(CalendarSession, public_id=session_id)
        assigned = patient_assignments(request.user).filter(
            episode__record__person=session.person, episode__policy__service=session.service,
            episode__policy__site=session.site, episode__status__in=['draft','active'],
        ).select_related('episode').first()
        authorized = session.person.school_id == session.service.school_id and any(
            policy_ready(grant.policy) for grant in grants(request.user, {'professional'}).filter(
                policy__service=session.service, policy__site=session.site, policy__enabled=True,
            ).select_related('policy__establishment','policy__site__campus','policy__service')
        )
        if not assigned and not authorized:
            raise Http404()
        return private({
            'can_open': bool(authorized and session.status == 'attended'),
            'episode': str(assigned.episode.public_id) if assigned else None,
            'can_link': bool(assigned and authorized and assigned.episode.status == 'active' and
                session.status in {'confirmed','attended','absent'} and session.pk != assigned.episode.initial_session_id),
        })


def visible_intake(episode, role):
    if role not in CLINICIANS:
        return {}
    return {key: value for key,value in episode.intake.items() if key != 'historical_continuity' and (role == 'professional' or key not in {'socioeconomic','administrative_reviews'})}


def available_archives(episode):
    return ClinicalFile.objects.filter(
        episode__record=episode.record, episode__policy__service=episode.policy.service,
        episode__policy__site=episode.policy.site, category='paper', status='approved',
    ).exclude(episode=episode)


class HistoricalContinuity(ClinicalView):
    @extend_schema(request=inputs.LegacyContinuityInput, responses=OpenApiTypes.OBJECT)
    @transaction.atomic
    def post(self, request, episode_id):
        episode, _ = episode_for(request.user, episode_id, {'professional'}, lock=True)
        validate_policy(episode.policy)
        values = parse(inputs.LegacyContinuityInput, request)
        check_revision(episode, values.pop('revision'))
        if episode.status not in {'draft','active'}:
            raise ValidationError('El expediente debe estar en atención o en primera valoración.')
        item = get_object_or_404(available_archives(episode), public_id=values['document'])
        if not item.meta.get('active_case') or values['page'] > (item.pages or 0):
            raise ValidationError('Seleccione una página válida de un legajo activo cotejado.')
        entry = json_value({**values, 'digest':item.digest, 'verified_by':request.user.pk, 'verified_at':timezone.now()})
        episode.intake = {**episode.intake, 'historical_continuity': [*episode.intake.get('historical_continuity',[]), entry]}
        update_revision(episode,'intake')
        audit(episode,request.user,'archive.continuity_verified',item.public_id)
        return private({'revision': episode.revision})


class AttendanceReview(ClinicalView):
    @extend_schema(request=inputs.AdministrativeReviewInput, responses=OpenApiTypes.OBJECT)
    @transaction.atomic
    def post(self, request, episode_id):
        episode, _ = episode_for(request.user, episode_id, {'professional'}, lock=True)
        values = parse(inputs.AdministrativeReviewInput, request)
        check_revision(episode, values['revision'])
        validate_policy(episode.policy)
        if not attendance_review_pending(episode):
            raise ValidationError('No hay una baja administrativa pendiente de revisión.')
        if values['restore']:
            threshold = episode.policy.rules.get('absence_threshold')
            if type(threshold) is not int or episode.attendance.filter(session__status='absent').count() >= threshold:
                raise ValidationError('Las inasistencias confirmadas aún alcanzan el umbral.')
            if episode.record.episodes.filter(policy=episode.policy, status__in=['draft','active']).exclude(pk=episode.pk).exists():
                raise Conflict()
            episode.status = 'active'
        episode.intake = {**episode.intake,'administrative_reviews': [*episode.intake.get('administrative_reviews',[]),
            {'restored': values['restore'], 'reason': values['reason'], 'author': request.user.pk, 'at': timezone.now().isoformat()}]}
        update_revision(episode,'status','intake')
        audit(episode,request.user,'attendance.discharge_reviewed')
        return private({'revision':episode.revision,'status':episode.status})


class ClinicalAccess(ClinicalView):
    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self, request):
        return private({'available': grants(request.user, {'professional','archive','reviewer','coordinator'}).exists()
            or patient_assignments(request.user).exists()})


def attendance_review_pending(episode):
    latest = episode.audit_events.filter(action__in={'attendance.discharge_review_required','attendance.discharge_reviewed'}
        ).order_by('-pk').values_list('action', flat=True).first()
    return episode.status == 'administrative' and latest == 'attendance.discharge_review_required'


class ReadyAppointments(ClinicalView):
    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self, request):
        policies = health_policies().filter(enabled=True,
            pk__in=grants(request.user, {'professional'}).values('policy_id')).select_related('establishment','site__campus','service')
        scope = Q(pk__in=[])
        for policy in policies:
            if policy_ready(policy):
                scope |= Q(service_id=policy.service_id,site_id=policy.site_id)
        now = timezone.now()
        active = ClinicalEpisode.objects.filter(record__person_id=OuterRef('person_id'),
            policy__service_id=OuterRef('service_id'), policy__site_id=OuterRef('site_id'), status__in=['draft','active'])
        rows = CalendarSession.objects.filter(scope, person__school_id=F('service__school_id'),
            status='attended', starts__gte=now-timedelta(days=30), starts__lte=now, clinical_initial_episode__isnull=True,
        ).filter(~Exists(active)).select_related('person','service','site').order_by('-starts','pk')
        return private({'results':[{'id':str(row.public_id),'patient':f'{row.person.first_name} {row.person.last_name}',
            'service':row.service.name,'site':row.site.name,'starts':row.starts,'timezone':row.site.timezone}
            for row in rows[:50]]})


PAPER_SECTIONS = {
    'assessment':'Valoración inicial', 'evolution':'Evolución', 'reassessment':'Reevaluación',
    'home_program':'Programa domiciliario', 'referral':'Referencia', 'closure':'Cierre', 'amendment':'Adenda',
}
PAPER_FIELDS = {
    'complaint':'Motivo', 'functional_goal':'Meta funcional', 'onset':'Inicio y evolución',
    'family_history':'Antecedentes heredofamiliares','medical_history':'Antecedentes personales',
    'habits':'Hábitos','treatments':'Tratamientos','medications':'Medicamentos','allergies':'Alergias',
    'systems':'Interrogatorio por aparatos y sistemas','diagnostic_source':'Diagnóstico y fuente',
    'pain':'Dolor referido','pain_details':'Características del dolor','swelling':'Aumento de volumen',
    'swelling_details':'Localización y mediciones del aumento de volumen','screening':'Decisión tras revisión de alertas',
    'screening_note':'Observación de seguridad','other_reported_services':'Otros servicios referidos',
    'subjective':'Subjetivo','objective':'Exploración y datos objetivos','analysis':'Análisis',
    'plan':'Plan e indicaciones','prognosis':'Pronóstico','intervention':'Intervención y tolerancia',
    'safety':'Precauciones e incidentes','goals':'Objetivos medibles','phase':'Fase de tratamiento',
    'frequency':'Frecuencia','session_count':'Sesiones','session_duration':'Minutos por sesión',
    'progression':'Criterio de progresión o retorno','protocol':'Protocolo','destination':'Destino',
    'outcome':'Resultado del cierre','administrative_reviews':'Revisiones administrativas',
    'historical_continuity':'Datos cotejados del expediente anterior',
}
PAPER_VALUES = {
    'yes':'Sí','no':'No','unknown':'Por determinar','continue':'Continuar','defer':'Aplazar y orientar',
    'refer':'Referir','discharged':'Alta','abandoned':'Abandono','administrative':'Baja administrativa',
    'suspended':'Suspensión','declined':'Rechazo','referred':'Derivación',
}


def paper_rows(values):
    return [(PAPER_FIELDS[key],PAPER_VALUES.get(value,value) if key in {'pain','swelling','screening','outcome'} else value)
        for key,value in values.items() if key in PAPER_FIELDS and value not in (None,'',[],{})]


class NotePaper(ClinicalView):
    @extend_schema(responses={(200,'text/html'): OpenApiTypes.STR})
    def get(self, request, episode_id, note_id):
        episode, _ = episode_for(request.user, episode_id, {'professional'})
        validate_policy(episode.policy)
        if episode.policy.rules.get('signature') != 'paper_original':
            raise Http404()
        note = note_for(episode, note_id)
        if note.status != 'review':
            raise Http404()
        require_supervisor(request.user,episode,note.author_id)
        validate_release(episode,note)
        content = paper_content(note,request.user)
        audit(episode,request.user,'note.paper_prepared',note.public_id)
        return TemplateResponse(request._request,'core/clinical_note_paper.html',{
            'case': content, 'title': PAPER_SECTIONS[note.kind],
            'history': paper_rows(content['intake'] or {}), 'attendance_data': paper_rows(note.data),
            'local_care_at': timezone.localtime(note.care_at, ZoneInfo(episode.policy.site.timezone)),
            'code':content_digest(content)[:12].upper(),
        },headers={'Content-Security-Policy':"default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'"})
