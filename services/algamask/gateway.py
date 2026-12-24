"""Browser-facing process only. n8n must target the separate private worker."""
import asyncio
import logging
import os
from typing import Annotated
from uuid import UUID, uuid4, uuid5, NAMESPACE_URL

import httpx
from fastapi import Header, HTTPException
from fastapi.responses import JSONResponse
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

from .run_store import submission_key
from .schemas import RunRequest


async def reopen(run_id):
    async with streamable_http_client("http://127.0.0.1:8765/mcp") as streams:
        async with ClientSession(*streams[:2]) as session:
            await session.initialize()
            reply = await session.call_tool("get_run", {"run_id": run_id})
            if reply.isError:
                raise ValueError("MCP could not reopen the run")
            return reply.structuredContent


async def integrated_run(
    payload: RunRequest,
    idempotency_key: Annotated[str | None, Header(pattern=r"^[A-Za-z0-9_-]{16,128}$")] = None,
):
    secret = os.environ.get("ALGAMASK_WEBHOOK_SECRET")
    if not secret:
        raise HTTPException(503, "Screening automation is not configured.")
    key = str(uuid5(NAMESPACE_URL, "algamask/web/" + submission_key(idempotency_key)) if idempotency_key else uuid4())
    envelope = dict(request_id=key, formulation=payload.model_dump(mode="json"), include_report=True)
    try:
        async with asyncio.timeout(110):
            async with httpx.AsyncClient(trust_env=False, timeout=105) as client:
                response = await client.post(
                    "http://127.0.0.1:5678/webhook/algamask/screen",
                    json=envelope, headers={"X-AlgaMask-Key": secret},
                )
            data = response.json()
            if data["request_id"] != key:
                raise ValueError("Wrong workflow request")
            if response.status_code == 409:
                raise HTTPException(409, {"code": "submission_conflict"})
            if data["automation_status"] == "blocked":
                raise HTTPException(422, {"code": "configuration_blocked", "preflight": data["preflight"]})
            if response.status_code == 202 and data["automation_status"] == "pending":
                return JSONResponse({"job": {"job_id": str(UUID(data["job_id"])), "state": "running"}},
                                    status_code=202, headers={"Retry-After": "3"})
            if response.status_code != 200 or data["automation_status"] not in ("completed", "partial"):
                raise ValueError("Workflow unavailable")
            run_id = str(UUID(data["run_id"]))
            saved = await reopen(run_id)
            if saved["run_id"] != run_id or saved != data["result"]:
                raise ValueError("Workflow and saved experiment differ")
            if saved["status"] == "report_ready":
                generation = saved["generation"]
                if (generation["provider"] != "ollama" or not generation["model_digest"]
                        or not generation["inference"][-1]["eval_count"]):
                    raise ValueError("Missing local inference")
            return saved
    except HTTPException:
        raise
    except Exception as exc:
        logging.warning("Screening gateway failure: %s", type(exc).__name__)
        raise HTTPException(503, "Check history or retry with the same inputs.") from None
