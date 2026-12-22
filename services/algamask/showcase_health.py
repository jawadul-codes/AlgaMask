"""Read-only process-local observations. Never submit a job or invoke a tool."""
from concurrent.futures import ThreadPoolExecutor, wait
from datetime import datetime, timezone
from http.client import HTTPConnection
import json
import os
from threading import Lock
from time import monotonic

_POOL = ThreadPoolExecutor(max_workers=3, thread_name_prefix="guide-health")
_LOCK = Lock()
_CACHE = {}
_LAST_OK = {}
TTL = 45
TOOLS = {"search_evidence", "preflight_formulation", "screen_formulations", "get_run", "get_report"}


def _request(port, path, message=None):
    # Fixed stack endpoints only. No implicit proxy, redirects or caller-supplied destinations.
    conn = HTTPConnection("127.0.0.1", port, timeout=0.6)
    try:
        headers = {"Accept": "application/json, text/event-stream"}
        if message is None:
            conn.request("GET", path, headers=headers)
        else:
            headers["Content-Type"] = "application/json"
            conn.request("POST", path, json.dumps(message), headers)
        response = conn.getresponse()
        if response.status == 202:
            return None
        if response.status != 200:
            raise ValueError("Unexpected service response")
        body = response.read(131073)
        if len(body) > 131072:
            raise ValueError("Discovery response too large")
        return json.loads(body)
    finally:
        conn.close()


def mcp():
    def rpc(method, params, number=None):
        message = dict(jsonrpc="2.0", method=method, params=params)
        if number is not None:
            message["id"] = number
        result = _request(8765, "/mcp", message)
        if number is not None:
            if result.get("id") != number or result.get("jsonrpc") != "2.0":
                raise ValueError("Invalid reply")
            return result["result"]

    try:
        info = rpc("initialize", dict(protocolVersion="2025-06-18", capabilities={},
                                    clientInfo=dict(name="field-guide", version="1")), 1)
        if not info.get("protocolVersion") or "tools" not in info["capabilities"]:
            return "Reachable · discovery unknown"
    except (ValueError, KeyError, TypeError, AttributeError):
        return "Reachable · protocol unverified"
    rpc("notifications/initialized", {})
    tools = rpc("tools/list", {}, 2)
    if TOOLS <= {tool["name"] for tool in tools["tools"]}:
        return "Protocol verified · five tools discovered"
    return "Protocol verified · incomplete tool set"


def n8n():
    result = _request(5678, "/healthz/readiness")
    return "Runtime reachable" if result.get("status") == "ok" else "Unknown"


def ollama(runtime):
    # Same tags and resident-model validation as /generation/ready. No chat or pull.
    info = runtime.generation_provider().readiness()
    if info.get("status") == "ready":
        return "Model loaded" if info.get("model_loaded") else "Model available · not loaded"
    return {"loading": "Model loading", "identity_changed": "Model identity changed",
            "model_missing": "Expected model unavailable",
            "unavailable": "Runtime unavailable"}.get(info.get("status"), "Unknown")


def _observe(probe):
    try:
        status = probe()
    except OSError:
        status = "Runtime unavailable"
    except Exception:
        status = "Unknown"
    return dict(status=status, checked=datetime.now(timezone.utc).isoformat())


def integrations(runtime, gateway):
    settings = getattr(runtime, "settings", None)
    probes = {}
    if getattr(settings, "generation_provider", None) == "ollama":
        probes["ollama"] = lambda: ollama(runtime)
    for name, probe in (("mcp", mcp), ("n8n", n8n)):
        if gateway or os.getenv(f"ALGAMASK_DOCS_CHECK_{name.upper()}") == "1":
            probes[name] = probe

    result = {name: dict(status="Not configured") for name in ("ollama", "mcp", "n8n")}
    pending = {}
    with _LOCK:
        now = monotonic()
        for name, probe in probes.items():
            identity = (settings, getattr(runtime, "verified_model_digest", None)) if name == "ollama" else None
            previous, started, future = _CACHE.get(name, (None, 0, None))
            if future is None or (future.done() and (previous != identity or now - started >= TTL)):
                future = _POOL.submit(_observe, probe)
                _CACHE[name] = identity, now, future
            elif previous != identity:
                result[name] = dict(status="Unknown")
                continue
            pending[name] = future
    if pending:
        wait(pending.values(), timeout=1.5)
    for name, future in pending.items():
        observed = future.result() if future.done() else dict(status="Unknown · check pending")
        with _LOCK:
            if observed["status"].startswith(("Model available", "Model loaded", "Protocol verified", "Runtime reachable")):
                _LAST_OK[name] = observed["checked"]
            result[name] = dict(observed, lastSuccess=_LAST_OK.get(name))
    return result


def verified_at(service):
    """Optional operator attestation, never evidence of current availability."""
    try:
        timestamp = datetime.fromisoformat(os.getenv(f"ALGAMASK_DOCS_{service}_VERIFIED_AT", ""))
        if timestamp.tzinfo and timestamp <= datetime.now(timezone.utc):
            return timestamp.isoformat()
    except ValueError:
        pass
    return None
