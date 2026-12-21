"""Time direct API and published webhook calls on isolated local development servers."""
import argparse
import hashlib
import json
import math
import os
import platform
import statistics
import subprocess
import time
import uuid
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "benchmarks/automation"
FORM = dict(algae="spirulina", inclusion_pct=7, serving_g=44, flavour="citrus",
            protein_source="auto", min_protein_g=8, max_energy_kcal=150, exclusions=[])


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()


def measure(client, key, automatic):
    timings = {}

    def call(stage, path, **kw):
        start = time.perf_counter()
        response = client.request("POST" if "json" in kw else "GET", path, **kw)
        timings[stage] = round((time.perf_counter() - start) * 1000, 2)
        response.raise_for_status()
        return response

    start = time.perf_counter()
    if automatic:
        data = call("webhook", "/webhook/algamask/screen",
                    headers={"X-AlgaMask-Key": os.environ["ALGAMASK_WEBHOOK_SECRET"]},
                    json={"request_id": key, "formulation": FORM, "include_report": True}).json()
        if not data.get("report", {}).get("available"):
            raise ValueError(data.get("error_code") or data.get("automation_status"))
        result = data["result"]
        timings.update(data["automation"]["stage_ms"])
        execution = data["automation"]["execution_id"]
    else:
        call("health", "/health")
        if not call("preflight", "/runs/preflight", json=FORM).json()["can_run"]:
            raise ValueError("Blocked by preflight")
        run = call("submit", "/runs", json=FORM, headers={"Idempotency-Key": key}).json()
        path = "/runs/" + run["run_id"]
        result = call("result", path).json()
        report = call("report", path + "/report")
        if "text/html" not in report.headers["content-type"] or not report.content:
            raise ValueError("Missing report")
        execution = None
    elapsed = round((time.perf_counter() - start) * 1000, 2)
    if result["mode"] == "mock" or result["status"] != "report_ready":
        raise ValueError(result["status"])
    return dict(ms=elapsed, stages_ms=timings, execution=execution,
                run=result["run_id"][:8], trace_steps=len(result["trace"]),
                scientific={k: digest(result[k]) for k in ("request", "formulations", "evidence", "controls")})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["baseline", "automated"])
    parser.add_argument("--samples", type=int, default=30)
    parser.add_argument("--port", type=int)
    args = parser.parse_args()
    auto = args.mode == "automated"
    port = args.port or (5678 if auto else 18081)
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    with httpx.Client(base_url=f"http://127.0.0.1:{port}", timeout=300, trust_env=False) as client:
        for i in range(args.samples + 1):
            key = str(uuid.uuid4())
            row = measure(client, key, auto)
            print(i, row["ms"], flush=True)
            rows.append(row)
        replay = measure(client, key, auto)
    times = sorted(r["ms"] for r in rows[1:])
    output = dict(commit=subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),
                  python=platform.python_version(), os=platform.system(), cores=os.cpu_count(),
                  input=FORM, client_calls=1 if auto else 5, first=rows[0], warm=rows[1:],
                  median_ms=statistics.median(times), p95_ms=times[math.ceil(.95*len(times))-1],
                  replay_same_run=replay["run"] == rows[-1]["run"])
    (OUT / (args.mode + ".json")).write_text(json.dumps(output, indent=2)+"\n")


if __name__ == "__main__":
    main()
