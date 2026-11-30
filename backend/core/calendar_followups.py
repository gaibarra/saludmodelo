"""Limited scheduling handoff from an attended appointment to the agenda desk."""
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.db import transaction
from django.db.models import F, Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema

from .admin_serializers import StrictSerializer
from .agenda import appointments_enabled, can_operate, private, usable_resources
from .calendar_api import audit, finish, lock_scope, operation, parse, pending_followups, person_item, visible_services
from .models import CalendarFollowup, CalendarRoomGrant, CalendarSession


def active_room_grants(user):
    if not user.is_authenticated or not user.is_active:
        return CalendarRoomGrant.objects.none()
    today = timezone.localdate()
    return CalendarRoomGrant.objects.filter(
        user=user, starts__lte=today, ends__gte=today, revoked_at__isnull=True,
        service__archived_at__isnull=True, site__archived_at__isnull=True,
        service__school__schoolmember__user=user,
        service__school__institution_id=F('site__campus__institution_id'),
    ).distinct()


def room_sessions(user, now):
    scope = Q(pk__in=[])
    for grant in active_room_grants(user).select_related('site'):
        zone = ZoneInfo(grant.site.timezone)
        today = datetime.combine(now.astimezone(zone).date(), time.min, zone)
        scope |= Q(service_id=grant.service_id, site_id=grant.site_id, starts__gte=today)
    return CalendarSession.objects.filter(
        scope, starts__lte=now, status__in=['confirmed', 'attended'],
        service__school_id=F('person__school_id'),
    ).select_related('person', 'site', 'service')


def room_session_item(session):
    return {
        'id': str(session.public_id), 'name': person_item(session.person)['name'],
        'service_name': session.service.name, 'site_name': session.site.name,
        'timezone': session.site.timezone, 'starts': session.starts,
    }


def followup_item(row):
    session = row.source
    allowed = usable_resources(session.service).filter(site_id=session.site_id)
    return {
        **room_session_item(session), 'id': str(row.public_id), 'source': str(session.public_id),
        'service': session.service_id, 'site': session.site_id, 'person': session.person_id,
        'starts': row.starts, 'duration': row.duration, 'accepted': bool(row.agreed_at and session.status in ['confirmed','attended']),
        'resources': list(session.resources.filter(pk__in=allowed.values('pk')).values_list('pk', flat=True)),
        'submitted_at': row.submitted_at,
    }


class RoomSuggestionInput(StrictSerializer):
    source = serializers.UUIDField()
    starts = serializers.DateTimeField()
    duration = serializers.IntegerField(min_value=1, max_value=480, default=60)
    agreed = serializers.BooleanField(default=False)
    client_key = serializers.UUIDField()


class RoomSuggestions(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self, request):
        appointments_enabled()
        if not active_room_grants(request.user).exists():
            raise PermissionDenied()
        rows = room_sessions(request.user, timezone.now()).exclude(
            pk__in=CalendarFollowup.objects.filter(discarded_at__isnull=True).values('source_id')
        ).order_by('-starts')
        return private({'results': [room_session_item(row) for row in rows]})

    @extend_schema(request=RoomSuggestionInput, responses=OpenApiTypes.OBJECT)
    @transaction.atomic
    def post(self, request):
        appointments_enabled()
        if not active_room_grants(request.user).exists():
            raise PermissionDenied()
        v = parse(RoomSuggestionInput, request)
        digest, old = operation(request.user, v, 'suggest-followup')
        now = timezone.now()
        source = get_object_or_404(room_sessions(request.user, now), public_id=v['source'])
        if old is not None:
            return private(old)
        lock_scope(source.person, source.service)
        source = get_object_or_404(room_sessions(request.user, now), pk=source.pk)
        if v['starts'] <= now or v['starts'] + timedelta(minutes=v['duration']) > now + timedelta(days=366):
            raise ValidationError('Elija un horario futuro dentro de los próximos doce meses.')
        if CalendarFollowup.objects.filter(source=source, discarded_at__isnull=True).exists():
            raise ValidationError('Esta sesión ya tiene una sugerencia enviada a agenda.')
        followup = CalendarFollowup.objects.create(
            source=source, starts=v['starts'], duration=v['duration'], submitted_by=request.user,
            agreed_at=now if v['agreed'] else None,
        )
        audit(request.user, 'followup.suggested', service=source.service, person=source.person, session=source,
              channel='in_person', details={'followup': str(followup.public_id), 'agreed': v['agreed']})
        return finish(request.user, v, digest, {'id': str(followup.public_id)})


def desk_followups(user):
    services = [s.pk for s in visible_services(user) if can_operate(user, s)]
    return pending_followups().filter(source__service_id__in=services).select_related(
        'source__person', 'source__site', 'source__service',
    )


class PendingFollowups(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(operation_id='staff_calendar_followups_list', responses=OpenApiTypes.OBJECT)
    def get(self, request):
        appointments_enabled()
        rows = desk_followups(request.user)
        return private({'results': [followup_item(row) for row in rows.order_by('submitted_at')]})


class DiscardInput(StrictSerializer):
    client_key = serializers.UUIDField()


class PendingFollowupDetail(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self, request, public_id):
        appointments_enabled()
        return private(followup_item(get_object_or_404(desk_followups(request.user), public_id=public_id)))

    @extend_schema(request=DiscardInput, responses=OpenApiTypes.OBJECT)
    @transaction.atomic
    def post(self, request, public_id):
        appointments_enabled()
        v = parse(DiscardInput, request)
        digest, old = operation(request.user, v, f'discard-followup:{public_id}')
        if old is not None:
            return private(old)
        followup = get_object_or_404(desk_followups(request.user), public_id=public_id)
        source = followup.source
        lock_scope(source.person, source.service)
        followup = get_object_or_404(pending_followups().select_for_update(), pk=followup.pk)
        followup.discarded_at = timezone.now()
        followup.save(update_fields=['discarded_at'])
        audit(request.user, 'followup.discarded', service=source.service, person=source.person, session=source,
              details={'followup': str(public_id)})
        return finish(request.user, v, digest, {'discarded': True})
