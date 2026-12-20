"""Count provider calls separately from Critic decisions and service transport calls."""
import io
from urllib.error import URLError

import pytest

from algamask.agents.supervisor import run_workflow
from algamask.generation import ExtractiveProvider, Failure, OllamaProvider
from algamask.schemas import RunRequest
from test_rag_workflow import SearchDouble


class Provider(ExtractiveProvider):
    def __init__(self, *effects):
        self.effects = iter(effects)
        self.calls = 0

    def generate(self, payload):
        self.calls += 1
        effect = next(self.effects, None)
        if isinstance(effect, Exception):
            raise effect
        if effect:
            return effect
        return super().generate(payload)


def run(provider=None):
    return run_workflow(RunRequest(), SearchDouble(), provider)


@pytest.mark.parametrize("exc, code", [
    (OSError("hidden"), Failure.PROVIDER),
    (ConnectionRefusedError("hidden"), Failure.CONNECTION),
    (URLError(ConnectionRefusedError("hidden")), Failure.CONNECTION),
    (TimeoutError("hidden"), Failure.TIMEOUT),
    (URLError(TimeoutError("hidden")), Failure.TIMEOUT),
    (RuntimeError("hidden"), Failure.INTERNAL),
    (Exception("hidden"), Failure.INTERNAL),
])
def test_provider_failure_is_terminal_and_sanitized(exc, code):
    provider = Provider(exc)
    result = run(provider)
    assert result.status == "generation_failed"
    assert provider.calls == result.generation.attempts == 1
    assert result.generation.failure_code == code
    assert [e.agent for e in result.timeline] == ["Profile", "Retrieval", "Chemistry", "Critic"]
    assert all(e.correction_attempt == 0 for e in result.timeline)
    assert result.timeline[-1].reason_codes == [code.value]
    assert "hidden" not in result.model_dump_json()
    assert not result.formulations and not result.generation.claims


def test_missing_model_has_no_chat_request(monkeypatch):
    provider = OllamaProvider("missing")
    calls = []

    def tags(url, timeout):
        calls.append(url)
        return io.BytesIO(b'{"models":[]}')

    monkeypatch.setattr(provider._opener, "open", tags)
    result = run(provider)
    assert calls == ["http://127.0.0.1:11434/api/tags"]
    assert result.generation.failure_code == Failure.MODEL
    assert result.generation.attempts == 1
    assert not any(e.correction_attempt for e in result.timeline)


@pytest.mark.parametrize("draft, code", [
    ({"claims": []}, Failure.MISSING),
    ({"bad": "hidden"}, Failure.STRUCTURE),
    ({"claims": [{"chunk_id": "unknown", "text": "hidden"}]}, Failure.CITATION),
])
def test_recoverable_selection_and_exhaustion(draft, code):
    provider = Provider(draft)
    result = run(provider)
    assert result.status == "report_ready"
    assert result.generation.failure_code is None and provider.calls == 2
    assert result.timeline[3].decision == "CORRECTION_REQUESTED"
    assert result.timeline[3].reason_codes == [code.value]
    provider = Provider(draft, draft)
    result = run(provider)
    assert result.generation.failure_code == code and provider.calls == 2
    assert result.timeline[-1].reason_codes == [code.value, "CORRECTION_EXHAUSTED"]
    assert "hidden" not in result.model_dump_json()


def test_failure_does_not_poison_next_run():
    provider = Provider(OSError())
    failed = run(provider)
    recovered = run(provider)
    assert failed.run_id != recovered.run_id
    assert recovered.status == "report_ready"
    assert recovered.generation.attempts == 1 and provider.calls == 2
    assert not recovered.generation.validation_errors
    assert run().generation.method == "extractive"
