"""Private clinical upload, review and streaming endpoints."""
import re

from django.db import transaction
from django.http import Http404, StreamingHttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework.exceptions import APIException, PermissionDenied, ValidationError
from rest_framework.parsers import MultiPartParser

from . import clinical_storage as storage
from .clinical_access import ARCHIVE, CLINICIANS, allows_feature, audit, current_authorization, validate_policy
from .clinical_devices import verified_device
from .clinical_serializers import FileReview, FileStart
from .clinical_views import ClinicalView, available_archives, episode_for, file_item, note_for, parse, private, require_supervisor
from .clinical_workflow import check_identity, json_value, local_day, update_revision
from .models import ClinicalFile, ClinicalRecord
from .workflow import Conflict


class Unavailable(APIException):
    status_code = 503
    default_detail = 'El almacenamiento clínico no está disponible.'


def file_for(episode, identifier, *, lock=False):
    rows = episode.files.select_related('note','authorization')
    if lock:
        rows = rows.select_for_update(of=('self',), no_key=True)
    return get_object_or_404(rows, public_id=identifier)


def authorized_media(request, episode, authorization=None):
    if not allows_feature(episode.policy,'mobile_capture'):
        raise PermissionDenied('La captura audiovisual aún no está habilitada para esta sede.')
    verified_device(request, episode.record.person.school_id)
    active = current_authorization(episode, 'media')
    if not active or active.decision != 'accepted' or (authorization and authorization.pk != active.pk):
        raise PermissionDenied('Se requiere autorización clínica gráfica vigente para esta carga.')
    return active


def uploader_access(request, item, role):
    if item.uploader_id != request.user.pk:
        raise Http404()
    validate_policy(item.episode.policy)
    if item.category == 'paper':
        if not allows_feature(item.episode.policy,'paper_import') or role != 'archive' or item.episode.status not in {'import','archived'}:
            raise Http404()
    else:
        if role not in CLINICIANS or item.note.status not in {'draft','returned','review'}:
            raise Http404()
        authorized_media(request, item.episode, item.authorization)


class ClinicalFiles(ClinicalView):
    @extend_schema(request=FileStart, responses={200: OpenApiTypes.OBJECT, 201: OpenApiTypes.OBJECT})
    @transaction.atomic
    def post(self, request, episode_id):
        episode, role = episode_for(request.user, episode_id, CLINICIANS | {'archive'}, lock=True)
        validate_policy(episode.policy)
        values = parse(FileStart, request)
        category = values['category']
        if values['size'] > storage.LIMITS[category]:
            raise ValidationError('El tamaño supera el límite de este tipo de archivo.')
        note = None
        authorization = None
        meta = values.get('legacy', {})
        if category == 'paper':
            if not allows_feature(episode.policy,'paper_import'):
                raise PermissionDenied('La incorporación de legajos aún no está habilitada para esta sede.')
            if role != 'archive' or episode.source != 'paper' or episode.status not in {'import','archived'} or not meta or 'note' in values:
                raise ValidationError('Seleccione un legajo en revisión y capture su inventario.')
            if meta.get('last_care') and meta['last_care'] > local_day(episode, timezone.now()):
                raise ValidationError('La última fecha histórica no puede ser futura.')
            if meta.get('first_care') and meta.get('last_care') and meta['first_care'] > meta['last_care']:
                raise ValidationError('El intervalo histórico no es válido.')
        else:
            if role not in CLINICIANS or meta or 'note' not in values:
                raise ValidationError('Vincule el archivo gráfico a un borrador clínico.')
            note = note_for(episode, values['note'])
            if note.author_id != request.user.pk or note.status not in {'draft','returned'}:
                raise PermissionDenied('La carga corresponde al autor del borrador.')
            authorization = authorized_media(request, episode)
        try:
            storage.cipher()
        except storage.StorageError as error:
            raise Unavailable() from error
        meta = json_value(meta)
        item, created = ClinicalFile.objects.get_or_create(uploader=request.user, request_key=values['request_key'],
            defaults={'episode': episode, 'note': note, 'authorization': authorization, 'category': category,
                'expected_bytes': values['size'], 'name': values['name'], 'description': values['description'], 'meta': meta})
        if not created and (item.episode_id != episode.id or item.note_id != (note.pk if note else None) or
                item.category != category or item.name != values['name'] or item.expected_bytes != values['size'] or
                item.description != values['description'] or any(item.meta.get(k) != v for k, v in meta.items())):
            raise Conflict()
        if created:
            audit(episode, request.user, 'file.started', item.public_id)
        return private(file_item(item), 201 if created else 200)


class ClinicalFileView(ClinicalView):
    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self, request, episode_id, file_id):
        episode, role = episode_for(request.user, episode_id, CLINICIANS | ARCHIVE)
        item = file_for(episode, file_id)
        if item.status == 'uploading':
            uploader_access(request, item, role)
        else:
            visible_file(request, item, role)
        return private(file_item(item))


class ClinicalChunk(ClinicalView):
    parser_classes = [MultiPartParser]

    @extend_schema(request=OpenApiTypes.BINARY, responses=OpenApiTypes.OBJECT)
    @transaction.atomic
    def put(self, request, episode_id, file_id, offset):
        episode, role = episode_for(request.user, episode_id, CLINICIANS | {'archive'}, lock=True)
        item = file_for(episode, file_id, lock=True)
        uploader_access(request, item, role)
        content_length = request.META.get('CONTENT_LENGTH','')
        if content_length and (not content_length.isdecimal() or int(content_length) > storage.CHUNK + 32_768):
            raise ValidationError('Bloque demasiado grande.')
        upload = request.FILES.get('chunk')
        if item.status != 'uploading' or offset % storage.CHUNK or offset >= item.expected_bytes:
            raise Conflict()
        expected = min(storage.CHUNK, item.expected_bytes - offset)
        if not upload or upload.size != expected:
            raise ValidationError('Tamaño de bloque incorrecto.')
        data = upload.read()
        try:
            if offset < item.received_bytes:
                if storage.get_chunk(item, offset) != data:
                    raise Conflict()
            elif offset == item.received_bytes:
                storage.put_chunk(item, offset, data)
                item.received_bytes += expected
                item.save(update_fields=['received_bytes','updated_at'])
            else:
                raise Conflict()
        except (storage.StorageError, OSError) as error:
            raise Unavailable() from error
        return private({'received': item.received_bytes})


class ClinicalFinish(ClinicalView):
    @extend_schema(request=None, responses=OpenApiTypes.OBJECT)
    @transaction.atomic
    def post(self, request, episode_id, file_id):
        episode, role = episode_for(request.user, episode_id, CLINICIANS | {'archive'}, lock=True)
        item = file_for(episode, file_id, lock=True)
        uploader_access(request, item, role)
        if item.status == 'uploading':
            if item.received_bytes != item.expected_bytes:
                raise ValidationError('La carga aún está incompleta.')
            try:
                item.digest = storage.attachment_digest(item)
            except storage.StorageError as error:
                raise Unavailable() from error
            item.status = 'quarantine'
            item.save(update_fields=['status','digest','updated_at'])
            audit(episode, request.user, 'file.quarantined', item.public_id)
        return private(file_item(item))


def visible_file(request, item, role):
    if role in ARCHIVE:
        if item.category != 'paper' or item.episode.source != 'paper':
            raise Http404()
        return
    if item.status == 'approved' or item.uploader_id == request.user.pk:
        return
    if item.category != 'paper' and role == 'professional' and item.note_id and item.status == 'review':
        require_supervisor(request.user, item.episode, item.note.author_id)
        return
    raise Http404()


class ClinicalFileContent(ClinicalView):
    @extend_schema(responses={(200, 'application/octet-stream'): OpenApiTypes.BINARY, (206, 'application/octet-stream'): OpenApiTypes.BINARY})
    def get(self, request, episode_id, file_id):
        episode, role = episode_for(request.user, episode_id, CLINICIANS | ARCHIVE)
        item = episode.files.select_related('note','authorization').filter(public_id=file_id).first()
        if not item and role in CLINICIANS:
            item = available_archives(episode).filter(public_id=file_id).first()
        if not item:
            raise Http404()
        visible_file(request, item, role)
        if item.status not in {'review','approved'} or item.format not in storage.FORMATS:
            raise Http404()
        starts, ends = 0, item.expected_bytes
        header = request.headers.get('Range')
        if header:
            match = re.fullmatch(r'bytes=(\d{1,12})?-(\d{1,12})?', header)
            if match and match[1]:
                starts = int(match[1])
                ends = min(item.expected_bytes, int(match[2]) + 1) if match[2] else item.expected_bytes
            elif match and match[2]:
                starts = max(0, item.expected_bytes - int(match[2]))
            if (not match or not (match[1] or match[2]) or not 0 <= starts < ends <= item.expected_bytes):
                response = private({}, 416)
                response['Content-Range'] = f'bytes */{item.expected_bytes}'
                return response
        try:
            if storage.attachment_digest(item) != item.digest:
                raise storage.StorageError('integrity_failure')
        except storage.StorageError as error:
            raise Unavailable() from error
        suffix = item.format
        content_type = storage.FORMATS[suffix] if suffix != 'pdf' else 'application/octet-stream'
        response = StreamingHttpResponse(storage.content(item, starts, ends), status=206 if header else 200,
            content_type=content_type)
        response['X-Content-Type-Options'] = 'nosniff'
        response['Accept-Ranges'] = 'bytes'
        response['Content-Length'] = str(ends - starts)
        response['Content-Disposition'] = f'{"attachment" if suffix == "pdf" else "inline"}; filename="documento-{item.public_id}.{suffix}"'
        if header:
            response['Content-Range'] = f'bytes {starts}-{ends-1}/{item.expected_bytes}'
        audit(episode, request.user, 'file.accessed', item.public_id)
        return response


def approve_paper(item, index):
    episode = item.episode
    check_identity(episode.record.identity, local_day(episode, timezone.now()))
    if not index or item.pages != item.meta['expected_pages']:
        raise ValidationError('Verifique el total inventariado y proporcione el índice.')
    pages = set()
    keys = set()
    for entry in index:
        first, last = entry['first_page'], entry['last_page']
        key = (first, last, entry['block'])
        if not 1 <= first <= last <= item.pages or key in keys:
            raise ValidationError('Revise los rangos o bloques duplicados del índice.')
        pages.update(range(first, last + 1))
        keys.add(key)
    if len(pages) != item.pages:
        raise ValidationError('El índice debe cubrir todas las páginas recibidas.')
    legacy = item.meta
    duplicate = ClinicalFile.objects.filter(episode__policy__establishment_id=episode.policy.establishment_id,
        category='paper', status='approved').exclude(pk=item.pk)
    if duplicate.filter(digest=item.digest).exists() or duplicate.filter(
        meta__series=legacy['series'], meta__legacy_folio=legacy['legacy_folio'], meta__volume=legacy['volume'],
    ).exists():
        raise Conflict()
    if duplicate.filter(meta__series=legacy['series'], meta__legacy_folio=legacy['legacy_folio']).exclude(
        episode__record_id=episode.record_id,
    ).exists():
        raise Conflict()
    item.meta = {**legacy, 'index': json_value(index)}


class ClinicalFileReview(ClinicalView):
    @extend_schema(request=FileReview, responses=OpenApiTypes.OBJECT)
    @transaction.atomic
    def post(self, request, episode_id, file_id):
        episode, role = episode_for(request.user, episode_id, {'professional','reviewer'}, lock=True)
        validate_policy(episode.policy)
        item = file_for(episode, file_id, lock=True)
        values = parse(FileReview, request)
        can_return = (item.category != 'paper' and item.status == 'approved' and values['action'] == 'return')
        if item.status != 'review' and not can_return:
            raise ValidationError('El archivo debe estar listo para cotejo.')
        if item.category == 'paper':
            if role != 'reviewer' or item.uploader_id == request.user.pk:
                raise PermissionDenied('El cotejo requiere una persona distinta de quien realizó la carga.')
        else:
            if role != 'professional' or item.note.status not in {'draft','returned','review'}:
                raise PermissionDenied('La nota ya no admite cambios de adjuntos.')
            require_supervisor(request.user, episode, item.note.author_id)
        if values['action'] == 'return':
            if not values['message']:
                raise ValidationError('Indique el motivo de devolución.')
            item.status = 'returned'
        else:
            if item.category == 'paper':
                # Serializes inventory checks across patients in the same establishment.
                type(episode.policy.establishment).objects.select_for_update().get(pk=episode.policy.establishment_id)
                approve_paper(item, values.get('index'))
            elif current_authorization(episode, 'media') != item.authorization:
                raise ValidationError('La autorización de la captura fue sustituida.')
            item.status = 'approved'
        item.review_message = values['message']
        item.reviewer = request.user
        item.save(update_fields=['status','review_message','reviewer','meta','updated_at'])
        audit(episode, request.user, f'file.{item.status}', item.public_id)
        if item.status == 'approved' and item.category == 'paper':
            if episode.status == 'import':
                episode.status = 'archived'
                update_revision(episode, 'status')
            if item.meta.get('last_care'):
                end = timezone.datetime.fromisoformat(item.meta['last_care']).replace(tzinfo=timezone.get_current_timezone())
                ClinicalRecord.objects.filter(pk=episode.record_id, last_care_at__isnull=True).update(last_care_at=end)
                ClinicalRecord.objects.filter(pk=episode.record_id, last_care_at__lt=end).update(last_care_at=end)
        return private(file_item(item))


class ArchiveManifest(ClinicalView):
    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self, request):
        from .clinical_access import grants

        batch = request.query_params.get('batch', '').strip()
        if not 1 <= len(batch) <= 120:
            raise ValidationError('Busque por el identificador exacto del lote.')
        policies = grants(request.user, ARCHIVE).values('policy_id')
        rows = list(ClinicalFile.objects.filter(episode__policy_id__in=policies, category='paper',
            meta__batch=batch).select_related('episode__record__person','episode__policy__service','episode__policy__site')
            .order_by('episode_id','created_at')[:1001])
        if len(rows) > 1000:
            raise ValidationError('El lote excede 1000 volúmenes. Consulte por lotes de archivo separados.')
        for episode in {item.episode_id:item.episode for item in rows}.values():
            audit(episode,request.user,'archive.manifest_viewed')
        details = [{
            'id':str(item.public_id), 'episode':str(item.episode.public_id),
            'service':item.episode.policy.service.name, 'site':item.episode.policy.site.name,
            'legacy_folio':item.meta['legacy_folio'],'volume':item.meta['volume'],
            'expected':item.meta['expected_pages'],'observed':item.pages,'status':item.status,
        } for item in rows]
        return private({'volumes':details,'records':len({item.episode.record_id for item in rows}),
            'expected_pages':sum(item['expected'] for item in details),
            'observed_pages':sum(item['observed'] or 0 for item in details),
            'approved_volumes':sum(item['status']=='approved' for item in details)})
