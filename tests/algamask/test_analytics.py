from datetime import date
import json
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
