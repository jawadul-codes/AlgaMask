import asyncio
from uuid import uuid4

import httpx
import pytest

pytest.importorskip("mcp")
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

from algamask.mcp_server import app, server, screen_formulations, ToolError
from algamask.schemas import RunRequest
from algamask.runtime import RetrievalRuntime, Settings
from test_rag_workflow import SearchDouble


async def exercise():
    endpoint = server.streamable_http_app()
    url = "http://127.0.0.1:8765/mcp"
    async with endpoint.router.lifespan_context(endpoint), httpx.AsyncClient(
        transport=httpx.ASGITransport(app=endpoint)
    ) as http:
        async with streamable_http_client(url, http_client=http) as (read, write, _), ClientSession(read, write) as session:
            await session.initialize()
            tools = {t.name: t.annotations.readOnlyHint for t in (await session.list_tools()).tools}
            assert tools == dict(search_evidence=True, preflight_formulation=True,
                                 screen_formulations=False, get_run=True, get_report=True)
            async def call(name, **kwargs):
                reply = await session.call_tool(name, kwargs)
                assert not reply.isError, reply.content
                return reply

            result = await call("search_evidence", query={"query": "spirulina", "chunk_tag": "diagnosis"})
            assert result.structuredContent["hits"][0]["source_id"]
            inputs = {"formulation": {"algae": "spirulina"}}
            assert (await call("preflight_formulation", **inputs)).structuredContent["can_run"]
            inputs["idempotency_key"] = str(uuid4())
            result = (await call("screen_formulations", **inputs)).structuredContent
            assert result["status"] == "report_ready" and len(result["timeline"]) == 6
            run_id = result["run_id"]
            assert (await call("screen_formulations", **inputs)).structuredContent["run_id"] == run_id
            saved = (await call("get_run", run_id=run_id)).structuredContent
            assert saved["formulations"] == result["formulations"]
            assert saved["interpretation"] == result["interpretation"]
            assert "<html" in (await call("get_report", run_id=run_id)).content[0].text.lower()
            inputs["formulation"]["algae"] = "chlorella"
            assert (await session.call_tool("screen_formulations", inputs)).isError
            assert (await session.call_tool("get_run", {"run_id": "../jobs"})).isError
            assert (await session.call_tool("get_report", {"run_id": str(uuid4())})).isError
            assert (await session.call_tool("preflight_formulation", {"formulation": {"serving_g": -1}})).isError
            assert (await session.call_tool("screen_formulations", {"formulation": {}})).isError
            assert (await session.call_tool("screen_formulations", {
                "formulation": {"min_protein_g": 50}, "idempotency_key": str(uuid4())
            })).isError


def test_mcp_protocol(monkeypatch):
    runtime = RetrievalRuntime(Settings(mode="development"))
    runtime._search = SearchDouble()
    monkeypatch.setattr(app.state, "retrieval_runtime", runtime)
    asyncio.run(exercise())


def test_mcp_blocks_mock_screens(monkeypatch):
    monkeypatch.setattr(app.state, "retrieval_runtime", RetrievalRuntime(Settings(mode="mock")))
    with pytest.raises(ToolError, match="development"):
        asyncio.run(screen_formulations(RunRequest(), str(uuid4())))
