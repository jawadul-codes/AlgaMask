import asyncio
from uuid import uuid4

import httpx
import pytest
from fastapi import HTTPException

pytest.importorskip("mcp")
from algamask import gateway
from algamask.schemas import RunRequest


@pytest.mark.parametrize("case", ["ok", "mismatch", "extractive", "offline", "pending", "conflict", "blocked"])
def test_gateway(monkeypatch, case):
    monkeypatch.setenv("ALGAMASK_WEBHOOK_SECRET", "test")
    key = "05ca924f-d7c4-4d7b-ab6f-1f116872b314" if case == "ok" else "a" * 48
    ids = []
    run_id = str(uuid4())
    result = dict(run_id=run_id, status="report_ready", generation=dict(
        provider="extractive" if case == "extractive" else "ollama",
        model_digest="digest", inference=[dict(eval_count=4)]))

    async def post(self, url, *, json, headers):
        assert headers["X-AlgaMask-Key"] == "test"
        ids.append(json["request_id"])
        if case == "offline":
            raise httpx.ReadTimeout("unavailable")
        return httpx.Response({"pending": 202, "conflict": 409}.get(case, 200), json=dict(
            request_id=ids[-1], run_id=run_id, job_id=run_id, result=result, preflight={},
            automation_status=case if case in ("pending", "blocked") else "completed"))

    async def reopen(saved_id):
        assert saved_id == run_id
        return dict(result, run_id="different") if case == "mismatch" else result

    monkeypatch.setattr(httpx.AsyncClient, "post", post)
    monkeypatch.setattr(gateway, "reopen", reopen)
    if case == "ok":
        for _ in range(2):
            assert asyncio.run(gateway.integrated_run(RunRequest(), key)) == result
        assert asyncio.run(gateway.integrated_run(RunRequest(), key.upper())) == result
        assert ids[0] == ids[1] == ids[2]
    elif case == "pending":
        assert asyncio.run(gateway.integrated_run(RunRequest(), key)).status_code == 202
    else:
        with pytest.raises(HTTPException) as error:
            asyncio.run(gateway.integrated_run(RunRequest(), key))
        assert error.value.status_code == {"blocked": 422, "conflict": 409}.get(case, 503)
