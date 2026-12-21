"""Malformed transport must never reach the scientific correction path."""
import json
from http.client import IncompleteRead
from urllib.error import HTTPError

import pytest

from algamask.generation import Failure
from test_generation_failures import run
from test_local_llm import MODEL, TAGS, VALID, chat, wire


@pytest.mark.parametrize("fields,expected", [
    ({"error": "private"}, Failure.PROVIDER),
    ({"done_reason": "error"}, Failure.PROVIDER),
    ({"message": {"role": "user", "content": json.dumps(VALID)}}, Failure.TRANSPORT),
    ({"eval_count": 10**400}, Failure.TRANSPORT),
], ids=["explicit-error", "abnormal-stop", "user-role", "overflow"])
def test_review_regressions(fields, expected):
    provider, calls = wire(TAGS, chat(VALID) | fields, TAGS)
    result = run(provider)
    assert result.generation.failure_code == expected
    assert result.status == "generation_failed" and result.generation.attempts == 1
    assert not result.generation.claims and not result.formulations and not result.generation.inference
    assert len(calls) == 2 and "private" not in result.model_dump_json()


def check_response(response, code, inventory=TAGS):
    provider, _ = wire(TAGS, response, inventory)
    if code is None:
        provider.generate({"evidence": NOTES})
        return provider.inference[-1]
    with pytest.raises(ValueError) as caught:
        provider.generate({"evidence": NOTES})
    assert caught.value.code == code
    assert "private" not in str(caught.value)


NOTES = [dict(chunk_id=key, chunk_tag=group, matrix="bar", claim_summary="No difference.")
         for group, key in VALID.items()]


def test_provider_errors_and_failed_correction():
    for error in ("private", "", None, {}, [], False):
        for response in (chat(VALID), {"done": False}, {"done": True}, {}):
            check_response(dict(response, error=error), Failure.PROVIDER)
    provider, calls = wire(TAGS, chat({}), TAGS, dict(chat(VALID), error="private"))
    result = run(provider)
    assert result.generation.failure_code == Failure.PROVIDER and len(calls) == 4
    assert result.generation.attempts == 2 and not result.formulations
    assert "private" not in result.model_dump_json()


def test_completion_contract():
    data = chat(VALID)
    check_response(data, None)
    for reason in ("error", "cancelled", "canceled", "unknown", "load", "", None, 1, {}, []):
        check_response(dict(data, done_reason=reason), Failure.PROVIDER)
    check_response(dict(data, done_reason="length"), Failure.CONTEXT)
    for done in (False, "true", 1, None):
        check_response(dict(data, done=done), Failure.PROVIDER)
    data.pop("done")
    check_response(data, Failure.PROVIDER)
    data = chat(VALID)
    data.pop("done_reason")
    check_response(data, None)


def test_message_contract():
    for role in ("user", "system", "tool", "other", "", None, 1, {}, []):
        check_response(dict(chat(VALID), message=dict(chat(VALID)["message"], role=role)), Failure.TRANSPORT)
    for message in ({}, None, [], {"content": json.dumps(VALID)}, {"role": "assistant"},
                    {"role": "assistant", "content": " "}, {"role": "assistant", "content": 1}):
        check_response(dict(chat(VALID), message=message), Failure.TRANSPORT)
    check_response(chat("no json"), Failure.JSON)


def test_metric_contract():
    fields = ("total_duration", "load_duration", "prompt_eval_count", "prompt_eval_duration",
              "eval_count", "eval_duration", "tokens_per_second")
    for field in fields:
        for invalid in [10**400, -1, True, "3", float("nan"), float("inf"), -float("inf"), {}, []]:
            check_response(dict(chat(VALID), **{field: invalid}), Failure.TRANSPORT)
        if field != "tokens_per_second":
            check_response(dict(chat(VALID), **{field: 1.25}), Failure.TRANSPORT)
    for key, value in (("eval_count", 257), ("prompt_eval_count", 5121), ("total_duration", 2**63)):
        check_response(dict(chat(VALID), **{key: value}), Failure.TRANSPORT)
    no_metrics = {k: v for k, v in chat(VALID).items() if k not in fields}
    for data in (no_metrics, dict(no_metrics, **dict.fromkeys(fields)), dict(chat(VALID), eval_duration=0)):
        assert check_response(data, None).tokens_per_second is None
    assert check_response(dict(chat(VALID), eval_count=0), None).tokens_per_second == 0
    high = check_response(dict(chat(VALID), total_duration=44_000_000_000, tokens_per_second=99), None)
    assert json.loads(high.model_dump_json())["tokens_per_second"] == 20


def test_transport_and_inventory():
    for raw in (b'{"done":true,"done":true}', b'{', [], None, 1, IncompleteRead(b"private")):
        check_response(raw, Failure.TRANSPORT)
    for status in (404, 408, 413, 429, 500, 502, 503, 504):
        expected = {404: Failure.MODEL, 408: Failure.TIMEOUT, 413: Failure.CONTEXT, 504: Failure.TIMEOUT}
        check_response(HTTPError("local", status, "private", {}, None), expected.get(status, Failure.PROVIDER))
    model = TAGS["models"][0]
    for inventory in ({}, {"models": [model, model]}, {"models": [dict(model, remote_host="private")]},
                      {"models": [dict(model, name="")]}, {"models": [dict(model, digest="")]}):
        check_response(chat(VALID), Failure.TRANSPORT, inventory)
    check_response(chat(VALID), Failure.IDENTITY, {"models": [dict(model, digest="b" * 64)]})
    check_response(chat(VALID), Failure.MODEL, {"models": []})
    check_response(dict(chat(VALID), model=""), Failure.IDENTITY)
    check_response(dict(chat(VALID), digest="b" * 64), Failure.IDENTITY)
