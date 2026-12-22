"""Read-only summary of the same unique-run relation used by history."""
from pydantic import BaseModel
from collections import Counter
from datetime import datetime, timezone, timedelta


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
    clauses, params = [], []
    for field, value in [('algae', algae), ('status', status)]:
        if value is not None:
            clauses.append(f'{field} = ?')
            params.append(value)
    if since:
        clauses.append('date(created_at) >= ?')
        params.append(since.isoformat())
    if until:
        clauses.append('date(created_at) <= ?')
        params.append(until.isoformat())
    where = ' WHERE ' + ' AND '.join(clauses) if clauses else ''
    # Group in SQL: only summary counts, never report payloads, cross the DB boundary.
    query = store.history_sql.replace('SELECT * FROM history', 'SELECT date(created_at), algae, status, state, count(*) FROM history')
    with store.connection() as db:
        rows = db.execute(query + where + ' GROUP BY date(created_at), algae, status, state', params).fetchall()
    valid = [datetime.fromisoformat(r[0]).date() for r in rows if r[0]]
    start = since or (min(valid) if valid else None)
    end = until or (max(valid) if valid else None)
    days = (end-start).days + 1 if start and end else 0
    if grouping == 'auto':
        grouping = 'daily' if days <= 90 else 'weekly' if days <= 365 else 'monthly'
    outcomes, species, activity = Counter(), Counter(), Counter()
    missing = 0
    for day, kind, result, state, count in rows:
        category = ('processing' if state in ('queued','running') else
                    'technical_failure' if state in ('failed','interrupted') else
                    result if result in ('report_ready','insufficient_data','generation_failed') else 'unknown')
        outcomes[category] += count
        species[kind or 'unknown'] += count
        if day:
            dt = datetime.fromisoformat(day).date()
            key = (dt - timedelta(days=dt.weekday())).isoformat() if grouping == 'weekly' else day[:7] if grouping == 'monthly' else day
            activity[key] += count
        else:
            missing += count
    return dict(total=sum(outcomes.values()), outcomes=dict(outcomes), algae=dict(species),
                activity=[dict(period=k, count=v) for k,v in sorted(activity.items())],
                missing_timestamps=missing, grouping=grouping, timezone='UTC',
                scope=dict(since=str(start) if start else None, until=str(end) if end else None, algae=algae, status=status),
                generated_at=datetime.now(timezone.utc).isoformat())
