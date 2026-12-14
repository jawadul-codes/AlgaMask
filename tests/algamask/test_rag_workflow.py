import pytest
from fastapi.testclient import TestClient

from algamask.api import app
from algamask.runtime import RetrievalRuntime, RetrievalUnavailable, Settings
from algamask.search_schemas import EvidenceHit, SearchResult


class SearchDouble:
    manifest = {"dataset_version": "test-candidate", "dataset_hash": "a" * 64,
                "index_version": "test-index", "embedding": {"model": "test"}, "development_only": True}

    def __init__(self, empty_tag=None, fail=False):
        from algamask.dataset import load_dataset
        self.snapshot = load_dataset(Settings().dataset_path / "reviewed")
        self.queries = []
        self.empty_tag, self.fail = empty_tag, fail

    def search(self, query):
        self.queries.append(query)
        if self.fail:
            raise ValueError("test failure")
        hits = [] if query.chunk_tag == self.empty_tag else [EvidenceHit(
            chunk_id=f"{query.chunk_tag}-{query.species or 'general'}", source_id="SRC-TEST",
            source_title="Test source <script>", source_url="https://example.org", source_location="Table 1",
            claim_summary="Test context", chunk_tag=query.chunk_tag or "diagnosis", matrix="related matrix",
            species=[query.species] if query.species else [], review_status="extracted", source_review_status="extracted",
            support_class="indirect", evidence_type="related_food_matrix", evidence_status="literature_derived", score=0.8)]
        return SearchResult(status="evidence_found" if hits else "insufficient_evidence", hits=hits,
                            **{k: self.manifest[k] for k in ("dataset_version", "dataset_hash", "index_version", "development_only")})


@pytest.fixture
def client(monkeypatch):
    runtime = RetrievalRuntime(Settings(mode="development"))
    runtime._search = SearchDouble()
    runtime.status = "ready"
    monkeypatch.setattr(app.state, "retrieval_runtime", runtime)
    return TestClient(app), runtime


@pytest.mark.parametrize("algae,expected", [("spirulina", ["spirulina"]), ("chlorella", ["chlorella"]), ("blend", ["spirulina", "chlorella"])])
def test_real_retrieval_runs_and_trace(client, algae, expected):
    api, runtime = client
    response = api.post("/runs", json={"algae": algae})
    assert response.status_code == 200
    run = response.json()
    assert run["mode"] == "rag_development"
    assert len(run["trace"]) == 6
    assert run["trace"][1]["status"] == "complete"
    assert run["trace"][2]["status"] == "complete"
    assert run["generation"]["method"] == "extractive"
    assert run["generation"]["claims"]
    assert len(run["formulations"]) == 3
    assert run["impact"]["nutrition"]
    assert run["impact"]["dataset_hash"] == run["retrieval"]["dataset_hash"]
    assert [q.species for q in runtime._search.queries if q.chunk_tag == "diagnosis"] == expected * 2
    queries = runtime._search.queries
    assert [q.topic for q in queries if q.chunk_tag == "intervention"].count("masking_limit") == 2
    assert [q.species for q in queries if q.topic == "protein"] == expected * 2
    assert any(q.topic == "bar_texture" for q in queries)
    assert any(q.topic == "flavour" for q in queries)
    assert run["retrieval"]["dataset_hash"] == "a" * 64
    assert all(e["source_id"] == "SRC-TEST" for e in run["evidence"])
    assert all(not i["chunk_ids"] for f in run["formulations"] for i in f["ingredients"])
    assert "chunk_ids" not in run["trace"][2]["output"]
    assert api.get(f"/runs/{run['run_id']}").json() == run
    report = api.get(f"/runs/{run['run_id']}/report").text
    assert "LOCAL RETRIEVAL" in report and "test-index" in report
    assert "&lt;script&gt;" in report and "<script>" not in report
    assert 'href="https://example.org"' in report
    assert "estimated composition" in report
    assert "NUT-OAT-DRY" in report


def test_unverifiable_targets_block_before_creating_job(client):
    api, _ = client
    response = api.post("/runs", json={"max_sugar_g": 5})
    assert response.status_code == 422
    assert not response.json()['detail']['preflight']['can_run']
    assert not app.state.run_store.history()


@pytest.mark.parametrize("missing", ["diagnosis", "intervention"])
def test_missing_evidence_blocks_downstream(client, missing):
    api, runtime = client
    runtime._search = SearchDouble(empty_tag=missing)
    response = api.post("/runs", json={})
    assert response.status_code == 422
    assert not response.json()['detail']['preflight']['can_run']
    assert not app.state.run_store.history()


def test_nutrition_comparisons_are_optional_and_cannot_replace_masking(client, monkeypatch):
    api, runtime = client
    search = runtime._search
    original = search.search

    def only_one_family(query):
        search.empty_tag = "intervention" if query.nutrition_comparison is missing else None
        return original(query)

    monkeypatch.setattr(search, "search", only_one_family)
    missing = True
    assert api.post("/runs", json={}).json()["status"] == "report_ready"
    missing = False
    assert api.post("/runs", json={}).status_code == 422


def test_api_readiness_search_validation_and_failures(client):
    api, runtime = client
    assert api.get("/rag/ready").json()["development_only"]
    assert api.get("/health").json()["mode"] == "development"
    assert api.post("/rag/search", json={"query": "hexanal", "chunk_tag": "diagnosis"}).status_code == 200
    assert api.post("/rag/search", json={"query": " "}).status_code == 422
    runtime._search = SearchDouble(fail=True)
    before = app.state.run_store.history()
    assert api.post("/runs", json={}).status_code == 503
    after = app.state.run_store.history()
    assert after == before
    assert api.post("/rag/search", json={"query": "hexanal"}).status_code == 503


def test_unavailable_runtime_does_not_fallback(client, monkeypatch):
    api, runtime = client
    def unavailable():
        raise RetrievalUnavailable("Missing cached model")
    monkeypatch.setattr(runtime, "get_search", unavailable)
    for method, url, data in [("get", "/rag/ready", None), ("post", "/runs", {}), ("post", "/rag/search", {"query": "test"})]:
        response = api.request(method, url, json=data)
        assert response.status_code == 503
        assert response.json()["detail"]["code"] == "retrieval_unavailable"


def test_mock_search_is_explicitly_disabled(monkeypatch):
    monkeypatch.setattr(app.state, "retrieval_runtime", RetrievalRuntime(Settings(mode="mock")))
    api = TestClient(app)
    assert api.post("/runs", json={}).json()["mode"] == "mock"
    assert api.post("/rag/search", json={"query": "test"}).status_code == 503


def test_generation_failure_is_stored_without_mock_result(client, monkeypatch):
    from algamask.generation import ExtractiveProvider
    class BadProvider(ExtractiveProvider):
        def generate(self, payload):
            return {"claims": []}
    api, runtime = client
    monkeypatch.setattr(runtime, "generation_provider", lambda: BadProvider())
    response = api.post("/runs", json={})
    assert response.status_code == 200
    result = response.json()
    assert result["status"] == "generation_failed"
    assert not result["formulations"] and not result["controls"]
    assert result["generation"]["attempts"] == 2
    assert api.get(f"/runs/{result['run_id']}").json() == result
    assert "blocked" in api.get(f"/runs/{result['run_id']}/report").text


def test_exact_chlorella_preflight_margins_and_adjustment(client):
    api, runtime = client
    payload = dict(algae='chlorella', inclusion_pct=3, serving_g=45, flavour='vanilla',
                   min_protein_g=12, max_energy_kcal=426, max_sugar_g=0)
    result = api.post('/runs/preflight', json=payload).json()
    assert not result['can_run']
    assert result['search_version'] == 'protein-source-grid-v3'
    assert result['grid_size'] == 90
    assert result['margins']['min_protein_g']['max'] > 5.17797
    assert result['margins']['max_sugar_g']['min'] == pytest.approx(7.374555)
    assert len(result['messages']) == 1  # Protein is now feasible; zero sugar is not.
    assert 'required data is missing' not in str(result['messages'])
    assert not runtime._search.queries  # Failed arithmetic needs no retrieval.
    assert not app.state.run_store.history()
    assert api.post('/runs', json=payload).status_code == 422
    assert not app.state.run_store.history()
    adjusted = {**payload, 'min_protein_g': 8, 'max_energy_kcal': 200, 'max_sugar_g': 10}
    preview = api.post('/runs/preflight', json=adjusted).json()
    assert preview['can_run'] and preview['candidate_count'] >= 1
    assert preview['passing_ids'][0] == 'S25-1-MW30'
    run = api.post('/runs', json=adjusted).json()
    assert run['status'] == 'report_ready'
    assert run['formulations'][0]['id'] == 'S25-1-MW30'
    assert run['impact']['screening']['search_version'] == 'protein-source-grid-v3'
    whey = next(item for item in run['formulations'][0]['ingredients'] if item['ingredient_id'] == 'IF-MP-WHEY-AU')
    assert whey['grams'] == pytest.approx(13.5)
    assert preview['selected_ids'] == [f['id'] for f in run['formulations']]


def test_replay_does_not_repeat_preflight(client):
    api, runtime = client
    headers = {'Idempotency-Key': 'preflight-replay-key-001'}
    first = api.post('/runs', json={'algae': 'spirulina'}, headers=headers)
    assert first.status_code == 200
    runtime._search = SearchDouble(fail=True)
    again = api.post('/runs', json={'algae': 'spirulina'}, headers=headers)
    assert again.json() == first.json()


@pytest.mark.parametrize('source', ['auto', 'milk', 'plant'])
def test_source_selection_reports_and_critic(client, source):
    api, _ = client
    result = api.post('/runs', json={'protein_source': source, 'min_protein_g': 10}).json()
    assert result['status'] == 'report_ready'
    accepted = next(step for step in result['trace'] if step['agent'] == 'Critic')['output']
    assert accepted['accepted_ids'] == [f['id'] for f in result['formulations']]
    assert set(accepted['verdicts']) == set(accepted['accepted_ids'])
    report = api.get(f"/runs/{result['run_id']}/report").text
    assert 'Myprotein' in report
    assert 'reference' in report and 'not measurements' in report
    assert api.get(f"/runs/{result['run_id']}").json() == result


def test_retry_keeps_saved_policy_dataset_and_historical_report(client, monkeypatch):
    import algamask.api as module
    from algamask.dataset import load_dataset
    from algamask.schemas import RunRequest
    api, current = client
    historical = RetrievalRuntime(Settings(mode='development',
        dataset_path=Settings().dataset_path.parent / '0.1.0-rc.5',
        index_path=Settings().index_path.parent / '0.1.0-dev.4'))
    historical._search = SearchDouble()
    historical._search.snapshot = load_dataset(historical.settings.dataset_path / 'reviewed')
    context = {**historical.settings.model_dump(mode='json'), 'search_version': 'protein-base-grid-v2'}
    store = app.state.run_store
    job, token = store.reserve('historical-policy-retry', RunRequest(algae='chlorella', inclusion_pct=3, flavour='vanilla'), context)
    store.start(job['job_id'], token)
    store.finish(job['job_id'], token, None, 'run_failed')
    created_settings = []
    def saved_runtime(settings):
        created_settings.append(settings)
        assert settings == historical.settings
        return historical
    monkeypatch.setattr(module, 'RetrievalRuntime', saved_runtime)
    response = api.post(f"/jobs/{job['job_id']}/retry", json={'expected_attempt': 1})
    assert response.status_code == 200
    result = response.json()
    assert result['impact']['screening']['search_version'] == 'protein-base-grid-v2'
    assert result['formulations'][0]['id'] == 'S25-1-W20'
    assert created_settings and not current._search.queries
    assert store.job(job['job_id'])['context'] == context
    assert all(a['context'] == context for a in store.job(job['job_id'])['attempts'])
    assert 'protein-base grid' in api.get(f"/runs/{job['job_id']}/report").text
    assert api.post(f"/jobs/{job['job_id']}/retry", json={'expected_attempt': 1}).json() == result


def test_preflight_exclusion_and_fixed_controls(client):
    api, _ = client
    for payload in ({'exclusions': ['oats']}, {'exclusions': ['milk']},
                    {'experiment': 'spirulina-proof-v1', 'algae': 'spirulina',
                     'inclusion_pct': 2, 'exclusions': ['oats']}):
        result = api.post('/runs/preflight', json=payload).json()
        assert not result['can_run'] and result['messages']
    assert not app.state.run_store.history()


def test_invalid_old_attempt_cannot_be_retried(client):
    from algamask.schemas import RunRequest
    api, _ = client
    store = app.state.run_store
    job, token = store.reserve('old-invalid-submission', RunRequest(max_sugar_g=0), {})
    store.start(job['job_id'], token)
    store.finish(job['job_id'], token, None, 'run_failed')
    response = api.post(f"/jobs/{job['job_id']}/retry", json={'expected_attempt': 1})
    assert response.status_code == 422
    assert store.job(job['job_id'])['attempt'] == 1
    assert store.job(job['job_id'])['state'] == 'failed'


@pytest.mark.parametrize('excluded', ['peanut', 'tree_nut', 'sesame', 'milk', 'soy', 'coconut'])
def test_screenshot_preferences_pass_but_verified_exclusions_block(client, excluded):
    api, _ = client
    payload = dict(algae='spirulina', inclusion_pct=5, serving_g=50, flavour='vanilla',
                   min_protein_g=5, max_energy_kcal=175, exclusions=[excluded])
    strict = api.post('/runs/preflight', json=payload).json()
    assert not strict['can_run']
    assert not strict['margins']
    assert 'required data is missing' not in str(strict)
    preference = {**payload, 'exclusion_mode': 'ingredient_preference'}
    check = api.post('/runs/preflight', json=preference).json()
    assert check['can_run']
    assert check['margins']['min_protein_g']['min'] == pytest.approx(5.61415)
    assert check['margins']['max_energy_kcal']['max'] == pytest.approx(174.695)
    result = api.post('/runs', json=preference).json()
    assert result['status'] == 'report_ready'
    assert result['request']['exclusion_mode'] == 'ingredient_preference'
    assert 'allergy safety are not verified' in str(result['limitations'])
    assert 'Ingredient preferences (allergy safety not verified)' in api.get(f"/runs/{result['run_id']}/report").text


def test_oat_preference_explains_no_remaining_recipes(client):
    api, _ = client
    result = api.post('/runs/preflight', json=dict(exclusions=['oats'],
        exclusion_mode='ingredient_preference', min_protein_g=5, max_energy_kcal=175)).json()
    assert not result['can_run'] and not result['margins']
    assert 'no oat-free recipe' in str(result['messages'])
    assert 'Nutrition targets have not been evaluated' in str(result['messages'])
    assert 'required data is missing' not in str(result)


def test_new_reports_do_not_invent_sensory_scores(client):
    api, _ = client
    result = api.post('/runs', json={'algae': 'chlorella', 'flavour': 'vanilla'}).json()
    assert all(item['relative_risk'] is None for item in result['sensory_map'])
    assert all(item['status'] == 'unmeasured' for item in result['sensory_map'])
    summary = result['interpretation']
    assert 'computational checks' in summary['title']
    assert 'unmeasured' in summary['sensory']
    assert 'composition estimates' in summary['nutrition_notice']
    assert summary['ingredient_names']['IF-CHL-PWD'] == 'Algomed chlorella powder (reference)'
    assert 'controls may exceed' in summary['controls']
    assert all(not scope['recipe_validated'] for scope in summary['evidence'].values())
    html = api.get(f"/runs/{result['run_id']}/report").text
    assert 'Evidence context and limits' in html
    assert 'comparison control' in html and 'targets apply to candidates only' in html
    assert 'Dried dates [IF-DATE-DRIED]' in html
    assert 'Algomed chlorella powder (reference) [IF-CHL-PWD]' in html
    assert 'Study material: related matrix.' in html


def test_consumer_report_names_and_summary_are_derived_without_changing_ids(client):
    api, _ = client
    response = api.post('/runs', json={'algae': 'chlorella', 'flavour': 'vanilla'}).json()
    assert response['status'] == 'report_ready'
    assert [item['id'] for item in response['controls']] == ['B0', 'A0']
    names = response['interpretation']['display_names']
    assert names['B0'] == 'Base recipe'
    assert names['A0'] == 'Algae version'
    assert names[response['formulations'][0]['id']] == 'Recipe option 1'
    report = api.get(f"/runs/{response['run_id']}/report").text
    assert '<h1>Recipe option found</h1>' in report
    assert 'Total sugar:' in report and 'Ingredients in this option' in report
    assert report.index('Total sugar:') < report.index('Full research details')
    assert 'Base recipe (B0; comparison control)' in report
    assert 'Unknown does not mean zero.' in report

    from algamask.schemas import RunResult
    from algamask.report import render_report
    blocked = RunResult.model_validate(response).model_copy(
        update={'status': 'insufficient_data', 'formulations': [], 'controls': []})
    blocked_report = render_report(blocked)
    assert '<h1>No recipe met your choices</h1>' in blocked_report
    assert 'adjust your choices' in blocked_report
    failed = blocked.model_copy(update={'status': 'generation_failed'})
    failed_report = render_report(failed)
    assert '<h1>We couldn’t verify this result</h1>' in failed_report
    assert 'UNVERIFIED GENERATED SENTENCE' not in failed_report


def test_fixed_comparison_print_names_keep_source_ids(client):
    from algamask.report_interpretation import display_name
    from algamask.schemas import RunResult, RunRequest
    api, _ = client
    result = RunResult.model_validate(api.post('/runs', json={'algae': 'spirulina'}).json())
    request = RunRequest(experiment='spirulina-proof-v1', algae='spirulina',
                         inclusion_pct=2, serving_g=45, flavour='cocoa-spice')
    fixed = result.model_copy(update={'request': request})
    assert display_name(fixed, 'B0') == 'Base recipe'
    assert display_name(fixed, 'A0') == 'Algae version'
    assert display_name(fixed, 'A1') == 'Flavour version'


def test_historical_report_gets_clarity_without_rewriting_stored_values(client):
    from algamask.schemas import RunResult
    api, _ = client
    current = api.post('/runs', json={}).json()
    legacy = RunResult.model_validate({**current, 'run_id': 'legacy-demo', 'interpretation': {},
        'sensory_map': [{'category': 'Bitter', 'relative_risk': 0.6, 'status': 'assumed for demo'}]})
    app.state.run_store.save(legacy)
    reopened = api.get('/runs/legacy-demo').json()
    assert reopened['sensory_map'][0]['relative_risk'] == 0.6
    assert 'Historical demo scores' in reopened['interpretation']['sensory']
    assert not app.state.run_store.get('legacy-demo').interpretation


@pytest.mark.parametrize('species,matrix', [(['spirulina'], 'cookies'), ([], 'protein bar'), (['chlorella'], 'protein bar')])
def test_source_direct_never_becomes_recipe_validation(species, matrix):
    from algamask.report_interpretation import evidence_scope
    from algamask.schemas import RunRequest
    scope = evidence_scope({'species': species, 'matrix': matrix, 'chunk_tag': 'intervention',
                            'support_class': 'direct'}, RunRequest(algae='chlorella', flavour='vanilla'))
    assert not scope['recipe_validated']
    assert scope['label'] == 'Related-study background'
    assert 'not validation of this recipe' in ' '.join(scope['notes'])


def test_html_does_not_present_failed_generated_claims(client):
    from algamask.schemas import RunResult
    from algamask.report import render_report
    api, _ = client
    result = RunResult.model_validate(api.post('/runs', json={}).json())
    result.generation.claims[0].text = 'UNVERIFIED GENERATED SENTENCE'
    result.status = 'generation_failed'
    result.formulations, result.controls = [], []
    html = render_report(result)
    assert 'UNVERIFIED GENERATED SENTENCE' not in html
    assert 'Evidence explanation could not be verified' in html
    assert 'No formulations were returned' in html
