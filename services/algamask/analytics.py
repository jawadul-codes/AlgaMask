"""Read-only summary of the same unique-run relation used by history."""
from pydantic import BaseModel
from collections import Counter
from datetime import date, datetime, timezone, timedelta


class ActivityBucket(BaseModel):
    period: str
    count: int


class AnalyticsSummary(BaseModel):
    total: int
    outcomes: dict[str, int]
    algae: dict[str, int]
    activity: list[ActivityBucket]
    missing_timestamps: int
    grouping: str
    timezone: str
    scope: dict[str, str | None]
    generated_at: str


def summarize(store, since=None, until=None, algae=None, status=None, grouping='auto'):
    dated_rows = []
    for utc_day, kind, result, state, count in store.history_counts(status, algae):
        day = date.fromisoformat(utc_day) if utc_day else None
        if (since or until) and (day is None or (since and day < since) or (until and day > until)):
            continue
        dated_rows.append((day, kind, result, state, count))
    valid = [row[0] for row in dated_rows if row[0] is not None]
    start = since or (min(valid) if valid else None)
    end = until or (max(valid) if valid else None)
    days = (end-start).days + 1 if start and end else 0
    if grouping == 'auto':
        grouping = 'daily' if days <= 90 else 'weekly' if days <= 365 else 'monthly'
    outcomes, species, activity = Counter(), Counter(), Counter()
    missing = 0
    for day, kind, result, state, count in dated_rows:
        category = ('processing' if state in ('queued','running') else
                    'technical_failure' if state in ('failed','interrupted') else
                    result if result in ('report_ready','insufficient_data','generation_failed') else 'unknown')
        outcomes[category] += count
        species[kind or 'unknown'] += count
        if day:
            key = (day - timedelta(days=day.weekday())).isoformat() if grouping == 'weekly' else day.isoformat()[:7] if grouping == 'monthly' else day.isoformat()
            activity[key] += count
        else:
            missing += count
    return dict(total=sum(outcomes.values()), outcomes=dict(outcomes), algae=dict(species),
                activity=[dict(period=k, count=v) for k,v in sorted(activity.items())],
                missing_timestamps=missing, grouping=grouping, timezone='UTC',
                scope=dict(since=str(start) if start else None, until=str(end) if end else None, algae=algae, status=status),
                generated_at=datetime.now(timezone.utc).isoformat())
