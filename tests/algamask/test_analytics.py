from datetime import date
import json
import os
from algamask.analytics import summarize
from algamask.run_store import RunStore


def test_full_history_filters_utc_and_legacy(tmp_path):
    store = RunStore(tmp_path/'runs.sqlite3')
    with store.connection() as db:
        for i in range(105):
            db.execute('INSERT INTO runs VALUES (?,?,?,?)', (str(i), '2026-12-22T23:30:00-02:00', 'report_ready', json.dumps({'request':{'algae':'spirulina'}})))
    result = summarize(store)
    assert result['total'] == 105
    assert result['activity'] == [{'period':'2026-12-23','count':105}]
    assert summarize(store, until=date(2026,12,22))['total'] == 0
    assert summarize(store, algae='chlorella')['total'] == 0
    assert summarize(store, status='report_ready')['total'] == 105
    assert summarize(store, grouping='weekly')['activity'][0]['period']=='2026-12-21'


def test_empty_and_unknown(tmp_path):
    store=RunStore(tmp_path/'runs.sqlite3')
    assert summarize(store)['total']==0
    with store.connection() as db:
        db.execute('INSERT INTO runs VALUES (?,?,?,?)',('old','invalid','old','{}'))
    result=summarize(store)
    assert result['outcomes']=={'unknown':1}
    assert result['missing_timestamps']==1
    assert result['algae']=={'unknown':1}


def test_summary_api_validation_and_read_only(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient
    from algamask.api import app
    store=RunStore(tmp_path/'api.sqlite3')
    monkeypatch.setattr(app.state,'run_store',store)
    with TestClient(app) as client:
        assert client.get('/analytics/summary?since=2026-12-23&until=2026-12-22').status_code==422
        assert client.get('/analytics/summary?grouping=bad').status_code==422
        assert client.get('/analytics/summary').json()['total']==0
        assert store.history()==[]


def test_job_retries_not_counted_again(tmp_path):
    from algamask.schemas import RunRequest
    store=RunStore(tmp_path/'retry.sqlite3')
    job, token = store.reserve('key', RunRequest(), {})
    store.start(job['job_id'], token)
    store.finish(job['job_id'], token, error_code='test')
    assert summarize(store)['outcomes'] == {'technical_failure':1}
    store.retry(job['job_id'], 1, {})
    assert summarize(store)['total'] == 1
    assert summarize(store)['outcomes'] == {'processing':1}


def test_year_zero_api_does_not_disable_summary(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient
    from algamask.api import app
    store=RunStore(tmp_path/'dates.sqlite3')
    with store.connection() as db:
        for key, stamp in [('valid','2026-12-22T12:00:00Z'),('invalid','0000-01-01')]:
            db.execute('INSERT INTO runs VALUES (?,?,?,?)',(key,stamp,'report_ready',json.dumps({'request':{'algae':'spirulina'}})))
    monkeypatch.setattr(app.state,'run_store',store)
    with TestClient(app) as client:
        response=client.get('/analytics/summary')
    assert response.status_code==200
    result=response.json()
    assert result['total']==2
    assert result['missing_timestamps']==1
    assert result['activity']==[{'period':'2026-12-22','count':1}]

import pytest
from datetime import timedelta


def add_history(store, stamps):
    with store.connection() as db:
        for i, stamp in enumerate(stamps):
            db.execute('INSERT INTO runs VALUES (?,?,?,?)',(str(i),stamp,'report_ready',json.dumps({'request':{'algae':'spirulina'}})))


@pytest.mark.parametrize('stamp,expected',[
    ('2026-12-22','2026-12-22'),('2026-12-22T12:00:00Z','2026-12-22'),
    ('2026-12-22T23:30:00-02:00','2026-12-23'),
    ('2026-01-01T00:30:00+02:00','2025-12-31'),
    ('2024-02-29','2024-02-29'),('0001-01-01','0001-01-01'),('9999-12-31','9999-12-31'),
    ('',None),('not-a-date',None),('0000-01-01',None),('10000-01-01',None),
    ('2026-02-30',None),('2025-02-29',None),('2026-13-01',None),('2026-01-32',None),
])
def test_historical_date_cases(tmp_path, stamp, expected):
    store=RunStore(tmp_path/'cases.sqlite3')
    add_history(store,[stamp])
    before=store.path.read_bytes()
    result=summarize(store)
    assert result['total']==1
    assert result['outcomes']=={'report_ready':1}
    assert result['algae']=={'spirulina':1}
    assert result['missing_timestamps']==(0 if expected else 1)
    assert result['activity']==([{'period':expected,'count':1}] if expected else [])
    assert store.path.read_bytes()==before
    # Invalid dates cannot be assigned even to a one-sided range.
    for options in [dict(since=date(1,1,1)),dict(until=date(9999,12,31))]:
        assert summarize(store,**options)['total']==(1 if expected else 0)


@pytest.mark.parametrize('days,expected',[(90,'daily'),(91,'weekly'),(365,'weekly'),(366,'monthly')])
def test_auto_grouping_valid_dates_only(tmp_path, days, expected):
    store=RunStore(tmp_path/'boundary.sqlite3')
    start=date(2025,1,1)
    add_history(store,[start.isoformat(),(start+timedelta(days=days-1)).isoformat(),'0000-01-01'])
    result=summarize(store)
    assert result['grouping']==expected
    assert result['total']==3
    assert result['missing_timestamps']==1
    assert result['scope']['since']==start.isoformat()


@pytest.mark.parametrize('grouping,activity',[
    ('weekly',[{'period':'2025-12-29','count':2}]),
    ('monthly',[{'period':'2025-12','count':1},{'period':'2026-01','count':1}]),
])
def test_grouping_across_years(tmp_path,grouping,activity):
    store=RunStore(tmp_path/'years.sqlite3')
    add_history(store,['2025-12-31','2026-01-01','0000-01-01'])
    assert summarize(store,grouping=grouping)['activity']==activity


def test_all_invalid_and_filtered_api(tmp_path,monkeypatch):
    from fastapi.testclient import TestClient
    from algamask.api import app
    store=RunStore(tmp_path/'invalid.sqlite3')
    add_history(store,['0000-01-01','','2026-02-30'])
    monkeypatch.setattr(app.state,'run_store',store)
    with TestClient(app) as client:
        data=client.get('/analytics/summary').json()
        assert data['total']==data['missing_timestamps']==3
        assert data['activity']==[]
        assert data['scope']['since'] is None
        assert client.get('/analytics/summary?since=2020-01-01').json()['total']==0
        assert client.get('/analytics/summary?until=9999-12-31').json()['total']==0


def test_real_storage_failure_still_503(tmp_path,monkeypatch):
    from fastapi.testclient import TestClient
    from algamask.api import app
    path=tmp_path/'broken.sqlite3'
    path.write_text('not a SQLite database')
    monkeypatch.setattr(app.state,'run_store',RunStore(path))
    with TestClient(app) as client:
        response=client.get('/analytics/summary')
    assert response.status_code==503
    assert response.json()['detail']['code']=='storage_unavailable'


@pytest.mark.parametrize('formulation_count',[1,3])
def test_reports_ready_counts_runs_not_formulations(tmp_path, formulation_count):
    from pathlib import Path
    from algamask.schemas import RunResult
    fixture=Path(__file__).resolve().parents[2]/'apps/flutter/test/fixtures/analytics_report.json'
    data=json.loads(fixture.read_text())
    data['formulations']=data['formulations'][:formulation_count]
    store=RunStore(tmp_path/'reports.sqlite3')
    store.save(RunResult.model_validate(data))
    result=summarize(store)
    assert result['total']==1
    assert result['outcomes']=={'report_ready':1}
    assert 'formulations' not in result


def test_summary_does_not_create_storage(tmp_path):
    path = tmp_path / 'absent directory' / 'runs.sqlite3'
    assert summarize(RunStore(path))['total'] == 0
    assert not path.parent.exists()


def test_summary_reads_committed_snapshot_during_write(tmp_path):
    store = RunStore(tmp_path / 'locked.sqlite3')
    add_history(store, ['2026-12-22'])
    with store.connection() as writer:
        writer.execute("DELETE FROM runs")
        assert summarize(store)['total'] == 1
    assert summarize(store)['total'] == 0


@pytest.mark.parametrize('version', [0, 1])
def test_summary_reads_legacy_store_without_migration(tmp_path, version):
    import sqlite3
    path = tmp_path / ('legacy #%25.sqlite3' if os.name == 'nt' else 'legacy #?.sqlite3')
    with sqlite3.connect(path) as db:
        db.execute('CREATE TABLE runs(run_id TEXT, created_at TEXT, status TEXT, payload TEXT)')
        db.execute("INSERT INTO runs VALUES ('legacy', '2026-12-22', 'report_ready', '{}')")
        db.execute(f'PRAGMA user_version={version}')
    before = path.read_bytes()
    assert summarize(RunStore(path))['outcomes'] == {'report_ready': 1}
    assert path.read_bytes() == before


def test_history_and_summary_apply_same_inclusive_utc_dates(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient
    from algamask.api import app
    store = RunStore(tmp_path / 'dates.sqlite3')
    add_history(store, ['2026-12-22T23:30:00-02:00', '2026-12-23T00:15:00+02:00',
                        '2026-12-23', '0000-01-01', '2026-02-30', '9999-12-31'])
    monkeypatch.setattr(app.state, 'run_store', store)
    with TestClient(app) as client:
        for filters, ids in [
            (dict(since='2026-12-22', until='2026-12-22'), {'1'}),
            (dict(since='2026-12-23', until='2026-12-23'), {'0', '2'}),
            (dict(until='2026-12-23'), {'0', '1', '2'}),
            (dict(since='2026-12-23'), {'0', '2', '5'}),
            (dict(until='9999-12-31'), {'0', '1', '2', '5'}),
        ]:
            runs = client.get('/runs', params=filters)
            assert runs.status_code == 200
            assert {row['run_id'] for row in runs.json()['runs']} == ids
            assert client.get('/analytics/summary', params=filters).json()['total'] == len(ids)


@pytest.mark.parametrize('start', [False, True])
def test_expired_job_is_interrupted_in_summary_before_history(tmp_path, start):
    from algamask.schemas import RunRequest
    store = RunStore(tmp_path / 'leases.sqlite3')
    job, token = store.reserve('key', RunRequest(), {})
    if start:
        store.start(job['job_id'], token)
    assert summarize(store)['outcomes'] == {'processing': 1}
    with store.connection() as db:
        db.execute('UPDATE jobs SET lease_until=0')
    before = store.path.read_bytes()
    expected = {'technical_failure': 1}
    assert summarize(store, status='interrupted')['outcomes'] == expected
    assert summarize(store, status='running' if start else 'queued')['total'] == 0
    assert store.path.read_bytes() == before
    assert store.history()[0]['state'] == 'interrupted'
    assert summarize(store)['outcomes'] == expected
