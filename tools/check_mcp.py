"""Exercise all five MCP tools over loopback with a temporary experiment database."""
import asyncio
import os
from pathlib import Path
import socket
import tempfile
from uuid import uuid4

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
import uvicorn


async def check(url):
    async with streamable_http_client(url) as (reader, writer, _), ClientSession(reader, writer) as client:
        await client.initialize()
        print("Discovered:", [tool.name for tool in (await client.list_tools()).tools])

        async def call(name, **arguments):
            reply = await client.call_tool(name, arguments)
            if reply.isError:
                raise RuntimeError(f"{name}: {reply.content}")
            return reply

        search = await call("search_evidence", query={"query": "spirulina grassy off-flavour"})
        assert search.structuredContent["hits"]
        inputs = {"formulation": {"algae": "spirulina"}}
        assert (await call("preflight_formulation", **inputs)).structuredContent["can_run"]
        inputs["idempotency_key"] = str(uuid4())
        run = (await call("screen_formulations", **inputs)).structuredContent
        assert run["status"] == "report_ready" and run["formulations"]
        if os.getenv("ALGAMASK_TEST_LOCAL_LLM") == "1":
            generation = run["generation"]
            assert generation["provider"] == "ollama" and generation["model_digest"]
            assert generation["inference"][-1]["eval_count"]
            print("Verified local model:", generation["model"], generation["model_digest"])
        run_id = run["run_id"]
        assert (await call("screen_formulations", **inputs)).structuredContent["run_id"] == run_id
        saved = (await call("get_run", run_id=run_id)).structuredContent
        assert saved["timeline"] == run["timeline"] and saved["formulations"] == run["formulations"]
        assert "<html" in (await call("get_report", run_id=run_id)).content[0].text.lower()
        print("Verified evidence, preflight, screening, replay, saved run and HTML report.")


async def main():
    with tempfile.TemporaryDirectory() as tmp, socket.socket() as sock:
        provider = "ollama" if os.getenv("ALGAMASK_TEST_LOCAL_LLM") == "1" else "extractive"
        os.environ.update(ALGAMASK_MODE="development", ALGAMASK_GENERATION_PROVIDER=provider,
                          ALGAMASK_RUN_DB=str(Path(tmp) / "runs.sqlite3"))
        os.environ.setdefault("ALGAMASK_EMBEDDING_BACKEND", "onnx")
        from algamask.mcp_server import server

        sock.bind(("127.0.0.1", 0))
        http = uvicorn.Server(uvicorn.Config(server.streamable_http_app(), log_level="warning"))
        task = asyncio.create_task(http.serve(sockets=[sock]))
        try:
            async with asyncio.timeout(180):
                while not http.started:
                    if task.done():
                        await task
                        raise RuntimeError("MCP server did not start")
                    await asyncio.sleep(0.05)
                await check(f"http://127.0.0.1:{sock.getsockname()[1]}/mcp")
        finally:
            http.should_exit = True
            await task


if __name__ == "__main__":
    asyncio.run(main())
