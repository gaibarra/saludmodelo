"""Aggregate clinical pilot metrics without patient, operator or note data."""
from datetime import datetime, time, timedelta
from statistics import median
from zoneinfo import ZoneInfo

from django.db.models import Min

from .models import ClinicalAudit, ClinicalEpisode, ClinicalNote

TARGET_INTAKE_MINUTES = 15


def elapsed_minutes(start, end):
    return round((end - start).total_seconds() / 60, 2)


def summarize(policy, first, last):
    zone = ZoneInfo(policy.site.timezone)
    start = datetime.combine(first, time.min, zone)
    end = datetime.combine(last + timedelta(days=1), time.min, zone)
    opened = ClinicalEpisode.objects.filter(
        policy=policy, source='digital', created_at__gte=start, created_at__lt=end,
    )
    events = ClinicalAudit.objects.filter(
        episode__in=opened, recorded_at__lt=end, action__in={'intake.completed','note.return','note.paper_prepared'},
    )
    first_intakes = {
        row['episode_id']: row['first']
        for row in events.filter(action='intake.completed').values('episode_id').annotate(first=Min('recorded_at'))
    }
    signed = ClinicalNote.objects.filter(
        episode__in=opened, kind='assessment', status='signed', signed_at__lt=end,
    ).values_list('episode_id','snapshot')
    completed = {episode_id for episode_id,_ in signed}
    paper_confirmed = {
        episode_id for episode_id,snapshot in signed if snapshot.get('signature_method') == 'paper_original' and snapshot.get('paper')
    }
    episodes = opened.values_list('pk','created_at')
    minutes = []
    for episode_id, started in episodes:
        if episode_id in first_intakes:
            minutes.append(elapsed_minutes(started,first_intakes[episode_id]))
    total = opened.count()
    return {
        'service':policy.service.name, 'site':policy.site.name, 'policy_version':policy.version,
        'from':first.isoformat(), 'through':last.isoformat(), 'timezone':policy.site.timezone,
        'cases_opened':total,
        'intakes_completed':len(first_intakes),
        'intakes_not_completed':total-len(first_intakes),
        'timed_intakes':len(minutes),
        'median_elapsed_minutes':round(median(minutes),2) if minutes else None,
        'intakes_within_target':sum(elapsed<=TARGET_INTAKE_MINUTES for elapsed in minutes),
        'target_elapsed_minutes':TARGET_INTAKE_MINUTES,
        'assessments_released':len(completed),
        'paper_originals_compared':len(paper_confirmed),
        'note_returns':events.filter(action='note.return').count(),
    }
