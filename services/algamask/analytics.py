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


def historical_date(value):
    """Accept only representable ISO calendar dates, never normalize bad days."""
    if not isinstance(value, str) or len(value) != 10:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def summarize(store, since=None, until=None, algae=None, status=None, grouping='auto'):
    clauses, params = [], []
    for field, value in [('algae', algae), ('status', status)]:
        if value is not None:
            clauses.append(f'{field} = ?')
            params.append(value)
    where = ' WHERE ' + ' AND '.join(clauses) if clauses else ''
    # Keep the original calendar date to reject SQLite-normalized invalid days.
    # Only grouped dates and counts cross the database boundary, not reports.
    query = store.history_sql.replace('SELECT * FROM history',
        'SELECT substr(created_at,1,10), date(created_at), algae, status, state, count(*) FROM history')
    with store.connection() as db:
        rows = db.execute(query + where + ' GROUP BY substr(created_at,1,10), date(created_at), algae, status, state', params).fetchall()
    parsed = {}
    dated_rows = []
    for original, utc_day, kind, result, state, count in rows:
        key = (original, utc_day)
        if key not in parsed:
            parsed[key] = historical_date(utc_day) if historical_date(original) else None
        day = parsed[key]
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
