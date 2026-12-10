import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from algamask.api import app
from algamask.schemas import RunRequest


def test_invite_gates_history_and_sets_secure_cookie(monkeypatch):
    code = 'test-invite-code-only-for-this-test'
    monkeypatch.setattr(app.state, 'beta_code', code)
    with TestClient(app, base_url='https://beta.example') as client:
        assert client.get('/health').status_code == 200
        assert client.get('/runs').status_code == 401
        assert client.post('/beta/session', json={'code': 'wrong'}).status_code == 401
        response = client.post('/beta/session', json={'code': code})
        assert response.status_code == 200
        assert code not in response.headers['set-cookie']
        assert all(flag in response.headers['set-cookie'] for flag in ('Secure', 'HttpOnly', 'SameSite=strict'))
        assert client.get('/runs').json()['runs'] == []
        monkeypatch.setattr(app.state, 'beta_code', 'a-new-invite-code-for-this-test')
        assert client.get('/runs').status_code == 401


def test_postgres_round_trip_and_same_key_race(monkeypatch):
    dsn = os.getenv('ALGAMASK_TEST_POSTGRES')
    if not dsn:
        pytest.skip('Requires a disposable PostgreSQL test database')
    from algamask.postgres_store import PostgresRunStore
    from algamask.runtime import RetrievalRuntime, Settings

    store = PostgresRunStore(dsn)
    monkeypatch.setattr(app.state, 'run_store', store)
    index = os.getenv('ALGAMASK_TEST_COMPACT_INDEX')
    settings = (Settings(mode='development', embedding_provider='compact_onnx', index_path=Path(index))
                if index else Settings(mode='mock'))
    monkeypatch.setattr(app.state, 'retrieval_runtime', RetrievalRuntime(settings))
    assert store.ready()['status'] == 'ready'
    request = RunRequest(algae='spirulina')
    with ThreadPoolExecutor(2) as pool:
        claims = list(pool.map(lambda _: store.reserve('postgres-test-race', request, {}), range(2)))
    assert claims[0][0]['job_id'] == claims[1][0]['job_id']
    assert sum(token is not None for _, token in claims) == 1
    with TestClient(app) as client:
        run = client.post('/runs', json={'algae': 'spirulina'}).json()
        run_id = run['run_id']
        if index:
            assert run['status'] == 'report_ready'
            assert run['generation']['claims']
        monkeypatch.setattr(app.state, 'run_store', PostgresRunStore(dsn))
        assert client.get(f'/runs/{run_id}').json() == run
        assert client.get(f'/runs/{run_id}/report').status_code == 200
        history = client.get('/runs', params={'algae': 'spirulina', 'status': 'report_ready'})
        assert any(item['run_id'] == run_id for item in history.json()['runs'])
