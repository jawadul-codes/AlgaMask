from concurrent.futures import ThreadPoolExecutor

import pytest
from algamask.agents import supervisor
from algamask.generation import ExtractiveProvider
from algamask.schemas import RunRequest
from test_rag_workflow import SearchDouble


class DraftProvider(ExtractiveProvider):
    def __init__(self, fault):
        self.fault = fault
        self.calls = 0

    def generate(self, payload):
        self.calls += 1
        if self.fault == 'offline':
            raise OSError('private-provider-detail')
        draft = super().generate(payload)
        if self.fault == 'recover' and 'correction' in payload:
            return draft
        if self.fault == 'citation':
            draft['claims'][0]['chunk_id'] = 'invented'
        else:
            draft['claims'][0]['text'] = 'unsupported'
        return draft


@pytest.mark.parametrize('fault', ['recover', 'citation', 'repeat', 'offline'])
def test_critic_budget(fault):
    provider = DraftProvider(fault)
    search = SearchDouble()
    result = supervisor.run_workflow(RunRequest(), search, provider)
    assert len(search.queries) == len(result.retrieval['searches'])
    assert provider.calls == result.generation.attempts == 2
    assert bool(result.formulations) == (fault == 'recover')
    assert 'private-provider-detail' not in result.model_dump_json()
    if fault != 'recover':
        assert result.status == 'generation_failed' and not result.generation.claims


def test_restore_controls_without_repeating_search(monkeypatch):
    engine = supervisor.formulation_engine
    original = engine.screen
    calls = []

    def missing(*args, **kwargs):
        calls.append(1)
        formulas, _, audit = original(*args, **kwargs)
        return formulas, [], audit

    monkeypatch.setattr(engine, 'screen', missing)
    result = supervisor.run_workflow(RunRequest(), SearchDouble())
    assert len(calls) == 1
    assert result.controls == engine.matched_controls(result.formulations[0])


def test_invalid_target():
    with pytest.raises(ValueError):
        supervisor.correct({}, 'Retrieval')


def test_independent_runs():
    def screen(name):
        return supervisor.run_workflow(RunRequest(algae=name), SearchDouble())
    with ThreadPoolExecutor(2) as pool:
        a, b = pool.map(screen, ['spirulina', 'chlorella'])
    assert a.run_id != b.run_id and a.request.algae != b.request.algae
    assert a.formulations != b.formulations

