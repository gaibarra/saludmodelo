"""Coordination exposes only occupancy and explicitly shared appointment metadata."""
from collections import defaultdict
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.conf import settings
from django.db.models import Q
from django.http import Http404
from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework.exceptions import ValidationError

from .agenda import can_operate, readiness, usable_resources
from .clinical_access import audit, grants, health_policies, patient_assignments, same_day_allowed
from .clinical_serializers import SuggestionsInput
from .clinical_views import ClinicalView, episode_for, parse, private
from .models import AppointmentProposal, CalendarPerson, CalendarSession, ClinicalEpisode, ResourceException, ResourceOpening

CLINICAL_ROLES = {'professional','trainee'}


def coordinated():
    return health_policies().filter(enabled=True, coordination=True)


def occupancy(person, start, end, *, exclude=None, legacy=None):
    now = timezone.now()
    sessions = CalendarSession.objects.filter(person_id=person.pk,service__school_id=person.school_id, starts__lt=end, ends__gt=start).exclude(pk=exclude)
    sessions = sessions.filter(Q(status='confirmed') | Q(status='held', expires_at__gt=now))
    rows = [{**item, 'identifier': str(item['public_id']), 'legacy': False}
        for item in sessions.values('public_id','service_id','site_id','starts','ends','status')]
    if person.profile_id:
        old = AppointmentProposal.objects.filter(request__patient_id=person.profile_id,
            request__service__school_id=person.school_id, starts__lt=end, ends__gt=start).exclude(pk=legacy)
        old = old.filter(Q(status='accepted') | Q(status='held', expires_at__gt=now))
        rows.extend({'identifier': f'legacy-{item["pk"]}', 'service_id': item['request__service_id'],
            'site_id': item['site_id'], 'starts': item['starts'], 'ends': item['ends'],
            'status': 'confirmed' if item['status'] == 'accepted' else 'held', 'legacy': True}
            for item in old.values('pk','request__service_id','site_id','starts','ends','status'))
    return rows


def grouped_by_day(rows, zone):
    grouped = defaultdict(list)
    for row in rows:
        day = row['starts'].astimezone(zone).date()
        last_day = (row['ends'] - timedelta(microseconds=1)).astimezone(zone).date()
        while day <= last_day:
            grouped[day].append(row)
            day += timedelta(days=1)
    return grouped


def as_booking(row):
    return {**row, 'site': row['site_id']}


def coordination_guard(service, person, site, starts, ends, same_day_requested, *, order=None, exclude=None, legacy=None, existing_since=None):
    if not settings.CLINICAL_ENABLED:
        return
    policy = coordinated().filter(service=service, site_id=site).select_related('site').first()
    if not policy:
        if order:
            raise ValidationError('La sede no está habilitada para ordenar citas entre servicios.')
        return
    if existing_since and existing_since < policy.approved_at and not (order or same_day_requested):
        return
    if order:
        try:
            anchors = boundaries(order, person, service.school_id, service.pk)
        except Http404 as error:
            raise ValidationError('La cita que determina el orden cambió. Revise la propuesta.') from error
        if ('after' in anchors and starts < anchors['after'].ends) or ('before' in anchors and ends > anchors['before'].starts):
            raise ValidationError('El horario no respeta el orden de atención indicado.')
    zone = ZoneInfo(policy.site.timezone)
    local = starts.astimezone(zone)
    day_start = datetime.combine(local.date(), time.min, zone)
    rows = occupancy(person, day_start, day_start + timedelta(days=1), exclude=exclude, legacy=legacy)
    competing = [as_booking(r) for r in rows if r['service_id'] != service.pk]
    if not same_day_allowed(policy, same_day_requested, starts, ends, competing):
        raise ValidationError('Seleccione otro día, o registre la solicitud del paciente y verifique el margen de traslado.')


def visibility(person, anchor_service, *, reveal):
    now = timezone.now()
    allowed = {(p.service_id,p.site_id): p for p in coordinated().filter(
        service__school_id=person.school_id).exclude(service_id=anchor_service).select_related('service','site')}
    episodes = ClinicalEpisode.objects.filter(record__person=person, status='active', policy__in=allowed.values())
    busy = []
    results = {}
    if reveal:
        for row in episodes.select_related('policy__service'):
            results[row.policy.service_id] = {'service': row.policy.service.name, 'active': True, 'appointments': []}
    for row in sorted(occupancy(person, now, now + timedelta(days=366)), key=lambda r:r['starts']):
        if row['ends'] <= now or row['service_id'] == anchor_service:
            continue
        entry = {'starts': row['starts'], 'ends': row['ends']}
        policy = allowed.get((row['service_id'], row['site_id']))
        if reveal and policy and row['status'] == 'confirmed':
            service = results.setdefault(policy.service_id, {'service': policy.service.name, 'active': False, 'appointments': []})
            service['appointments'].append({**entry, 'id': None if row['legacy'] else row['identifier'], 'site': policy.site.name, 'status': row['status'],
                'timezone': policy.site.timezone})
        else:
            busy.append(entry)
    return {'services': sorted(results.values(), key=lambda x:x['service']), 'busy': busy}


class EpisodeCoordination(ClinicalView):
    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self, request, episode_id):
        episode, _ = episode_for(request.user, episode_id, CLINICAL_ROLES | {'coordinator'})
        if not episode.policy.enabled or not episode.policy.coordination:
            raise Http404()
        audit(episode, request.user, 'coordination.viewed')
        return private(visibility(episode.record.person, episode.policy.service_id, reveal=True))


def calendar_context(request, person_id, service_id, site_id):
    policy = get_object_or_404(coordinated().select_related('service','site'), service_id=service_id, site_id=site_id)
    person = get_object_or_404(CalendarPerson, pk=person_id, school_id=policy.service.school_id)
    coordinator = grants(request.user, {'coordinator'}).filter(policy=policy).exists()
    case = patient_assignments(request.user).filter(
        episode__record__person=person, episode__policy=policy,
    ).select_related('episode').first()
    scheduler = can_operate(request.user, policy.service)
    if not (coordinator or case or scheduler):
        raise Http404()
    return policy, person, coordinator, case, scheduler


class CalendarCoordination(ClinicalView):
    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self, request, person_id, service_id, site_id):
        policy, person, coordinator, case, _ = calendar_context(request, person_id, service_id, site_id)
        if case:
            audit(case.episode, request.user, 'coordination.viewed')
        elif coordinator:
            from .calendar_api import audit as calendar_audit
            calendar_audit(request.user, 'clinical_coordination_viewed', service=policy.service, person=person)
        return private(visibility(person, policy.service_id, reveal=bool(coordinator or case)))


def boundaries(values, person, school_id, service_id):
    result = {}
    for key in ('before','after','replacing'):
        if key not in values:
            continue
        rows = CalendarSession.objects.filter(person=person, service__school_id=school_id, status='confirmed')
        if key == 'replacing':
            rows = rows.filter(service_id=service_id)
        else:
            rows = rows.exclude(service_id=service_id)
            pairs = list(coordinated().filter(service__school_id=school_id).values_list('service_id','site_id'))
            condition = Q(pk__in=[])
            for other_service, other_site in pairs:
                condition |= Q(service_id=other_service, site_id=other_site)
            rows = rows.filter(condition)
        result[key] = get_object_or_404(rows, public_id=values[key])
    return result


def resource_windows(resources, day, zone, start, end):
    all_windows = []
    for resource in resources:
        weekly = ResourceOpening.objects.filter(resource=resource, weekday=day.weekday())
        extra = ResourceException.objects.filter(resource=resource, available=True, starts__lt=end, ends__gt=start)
        weekly_windows = [(datetime.combine(day, row.starts, zone), datetime.combine(day,row.ends,zone)) for row in weekly]
        all_windows.append(weekly_windows + [(row.starts,row.ends) for row in extra])
    return all_windows


class CalendarSuggestions(ClinicalView):
    @extend_schema(request=SuggestionsInput, responses=OpenApiTypes.OBJECT)
    def post(self, request, person_id, service_id, site_id):
        policy, person, _, _, scheduler = calendar_context(request, person_id, service_id, site_id)
        if not scheduler:
            raise Http404()
        if readiness(policy.service):
            raise ValidationError('El servicio aún no tiene agenda operativa.')
        values = parse(SuggestionsInput, request)
        ids = set(values['resources'])
        resources = list(usable_resources(policy.service).filter(site_id=policy.site_id, pk__in=ids))
        if len(resources) != len(ids):
            raise ValidationError('Seleccione recursos disponibles de la sede.')
        bounds = boundaries(values, person, policy.service.school_id, policy.service_id)
        exclude = bounds['replacing'].pk if 'replacing' in bounds else None
        zone = ZoneInfo(policy.site.timezone)
        now = timezone.now()
        first = max(values['starting_on'], now.astimezone(zone).date())
        lower = datetime.combine(first,time.min,zone)
        upper = min(lower + timedelta(days=28), now + timedelta(days=366))
        if upper <= lower:
            raise ValidationError('La fecha está fuera del horizonte de agenda.')
        person_rows = grouped_by_day(occupancy(person, lower, upper, exclude=exclude), zone)
        resource_use = CalendarSession.objects.filter(resources__pk__in=ids, starts__lt=upper, ends__gt=lower).exclude(pk=exclude)
        resource_use = resource_use.filter(Q(status='confirmed') | Q(status='held', expires_at__gt=now))
        old_use = AppointmentProposal.objects.filter(resources__pk__in=ids, starts__lt=upper, ends__gt=lower)
        old_use = old_use.filter(Q(status='accepted') | Q(status='held', expires_at__gt=now))
        blocks = list(resource_use.values_list('starts','ends').distinct()) + list(old_use.values_list('starts','ends').distinct())
        blocks += list(ResourceException.objects.filter(resource_id__in=ids, available=False, starts__lt=upper, ends__gt=lower).values_list('starts','ends'))
        suggestions = []
        duration = timedelta(minutes=values['duration'])
        for i in range(28):
            day = first + timedelta(days=i)
            start = datetime.combine(day, time.min, zone)
            end = min(start + timedelta(days=1), upper)
            if end <= start:
                break
            other = [as_booking(r) for r in person_rows[day] if r['service_id'] != policy.service_id]
            windows = resource_windows(resources, day, zone, start, end)
            if not all(windows) or (other and not values['same_day_requested']):
                continue
            for point in range(96):
                candidate = start + timedelta(minutes=15*point)
                finish = candidate + duration
                if candidate <= now or finish >= end:
                    continue
                if 'after' in bounds and candidate < bounds['after'].ends or 'before' in bounds and finish > bounds['before'].starts:
                    continue
                if any(not any(a <= candidate and b >= finish for a,b in choices) for choices in windows):
                    continue
                if any(a < finish and b > candidate for a,b in blocks) or any(r['starts'] < finish and r['ends'] > candidate for r in person_rows[day]):
                    continue
                if not same_day_allowed(policy, values['same_day_requested'], candidate, finish, other):
                    continue
                suggestions.append({'starts': candidate,'ends': finish,'shared_day': bool(other)})
                if sum(1 for slot in suggestions if slot['starts'].astimezone(zone).date()==day) >= 2:
                    break
        suggestions.sort(key=lambda slot: (slot['shared_day'],slot['starts']))
        return private({'results': suggestions[:8], 'days': 28})
