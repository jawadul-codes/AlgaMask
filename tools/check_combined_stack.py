"""Run one real local experiment through n8n and replay it through MCP and FastAPI.

Requires an isolated shared run DB, default loopback ports and Ollama generation.
"""
import asyncio
import os
from pathlib import Path
from uuid import uuid4

import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


async def main():
    config = Path(__file__).resolve().parents[1] / "automation/n8n/.env"
    settings = dict(line.split("=", 1) for line in config.read_text().splitlines()
                    if line and not line.startswith("#"))
    key = os.getenv("ALGAMASK_WEBHOOK_SECRET") or settings["ALGAMASK_WEBHOOK_SECRET"]
    hook = "http://127.0.0.1:5678/webhook/algamask/screen"
    request_id = str(uuid4())
    brief = dict(algae="spirulina", inclusion_pct=7, serving_g=44, flavour="citrus",
                 min_protein_g=8, max_energy_kcal=150)
    envelope = dict(request_id=request_id, formulation=brief, include_report=True)
    async with httpx.AsyncClient(base_url="http://127.0.0.1:8000", trust_env=False, timeout=240) as api:
        for path in ("/health", "/storage/ready", "/rag/ready", "/generation/ready"):
            info = (await api.get(path)).raise_for_status().json()
            print(path, info.get("status"), flush=True)
        assert info["provider"] == "ollama" and info["generation_ready"]
        assert (await api.post(hook, json={})).status_code in (401, 403)
        async with streamable_http_client("http://127.0.0.1:8765/mcp") as streams, ClientSession(*streams[:2]) as client:
            await client.initialize()

            async def call(name, **args):
                reply = await client.call_tool(name, args)
                assert not reply.isError, name
                print(name, "OK", flush=True)
                return reply

            assert (await call("search_evidence", query={"query": "spirulina grassy off-flavour"})).structuredContent["hits"]
            assert (await call("preflight_formulation", formulation=brief)).structuredContent["can_run"]
            response = await api.post(hook, json=envelope, headers={"X-AlgaMask-Key": key})
            result = response.raise_for_status().json()
            print("webhook", response.status_code, result.get("automation_status"),
                  result.get("screening_status"), result.get("error_code"), response.elapsed)
            assert result["automation_status"] == "completed" and result["report"]["available"]
            run_id = result["run_id"]
            saved = (await api.get("/runs/" + run_id)).raise_for_status().json()
            assert saved["status"] == "report_ready" and saved["formulations"]
            generation = saved["generation"]
            assert generation["provider"] == "ollama" and generation["model_digest"]
            assert generation["inference"][-1]["eval_count"] and generation["claims"]
            hits = {hit["chunk_id"]: hit for hit in saved["evidence"]}
            for claim in generation["claims"]:
                assert claim["text"] == hits[claim["citation"]["chunk_id"]]["claim_summary"]
            assert {event["agent"] for event in saved["timeline"]} == {
                "Profile", "Retrieval", "Chemistry", "Recipe", "Critic", "Impact"}
            replay = await call("screen_formulations", formulation=brief, idempotency_key=request_id)
            reopened = await call("get_run", run_id=run_id)
            for copy in (result["result"], replay.structuredContent, reopened.structuredContent):
                for field in ("run_id", "formulations", "timeline", "generation"):
                    assert copy[field] == saved[field], field
            assert run_id in (await call("get_report", run_id=run_id)).content[0].text
            print("PASS", run_id, generation["model"], len(saved["formulations"]), "candidates")


if __name__ == "__main__":
    asyncio.run(main())
