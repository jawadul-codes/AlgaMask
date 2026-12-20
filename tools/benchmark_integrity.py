"""Paired offline correction benchmark. See docs/ORCHESTRATION_BENCHMARKS.md."""

import ctypes
import hashlib
import json
import os
import platform
import sys
import threading
import time
from pathlib import Path
from unittest.mock import patch

ROOT = Path.cwd()
OUT = ROOT / "benchmarks/orchestration"
INDEX = ROOT / "indexes/reviewed_evidence/0.1.0-dev.11"
DATA = ROOT / "data/candidates/0.1.0-rc.12"


def rss():
    if sys.platform == "win32":
        counters = (ctypes.c_size_t * 12)()
        if not ctypes.windll.psapi.GetProcessMemoryInfo(
            ctypes.c_void_p(-1), ctypes.byref(counters), ctypes.sizeof(counters)
        ):
            raise ctypes.WinError()
        return [round(x / 1048576, 3) for x in counters[2:0:-1]]
    fields = dict(line.split(":", 1) for line in Path("/proc/self/status").read_text().splitlines())
    return [int(fields[k].split()[0]) / 1024 for k in ("VmRSS", "VmHWM")]


def claims():
    from algamask.generation import generate_explanation, critique_explanation

    docs = {r["chunk_id"]: r for r in json.loads((INDEX / "documents.json").read_text("utf8"))}
    hit = dict(docs["CHK-FST-2020-06719-SPI"], score=1.0)
    companion = dict(docs["CHK-NO-MASK"], score=1.0)
    text = hit["claim_summary"]
    changes = {
        "valid": text,
        "claim_summary": text + "!",
        "numeric": text.replace("6 g", "9 g"),
        "units": text.replace("6 g", "6 mg"),
        "qualification": text.split(" The result")[0],
        "negative": text.replace("No difference", "A difference"),
        "species": text.replace("spirulina", "chlorella"),
        "invented": "The trial showed complete masking.",
        "mechanism": "Cocoa blocks taste receptors.",
        "unsupported": text + " This proves masking.",
    }
    fields = [
        "source_id",
        "source_url",
        "source_title",
        "source_location",
        "matrix",
        "review_status",
        "support_class",
        "dataset_hash",
        "chunk_id",
    ]
    rows = []
    for size, evidence in enumerate(([hit], [hit, companion]), 1):
        for key in [*changes, *fields, "duplicate"]:
            result = generate_explanation({}, evidence, search.manifest["dataset_hash"])
            claim = result.claims[0]
            if key in changes:
                claim.text = changes[key]
                assert (claim.text == text) == (key == "valid")
            elif key == "duplicate":
                result.claims.append(claim.model_copy(deep=True))
            else:
                setattr(claim.citation, key, "corrupted")
            errors = critique_explanation(result, evidence, search.manifest["dataset_hash"])
            rows.append(
                dict(
                    case=key,
                    expected=key == "valid",
                    accepted=not errors,
                    size=len(result.claims),
                    mixed=size == 2,
                )
            )
    return rows


def attempt(case):
    from algamask import report_interpretation
    from algamask.generation import ExtractiveProvider
    from algamask.agents import supervisor as s
    from algamask.schemas import RunRequest
    from contextlib import ExitStack

    class Provider(ExtractiveProvider):
        calls = 0

        def generate(self, payload):
            self.calls += 1
            if case == "outage":
                raise OSError("offline")
            if case == "timeout":
                raise TimeoutError("timeout")
            draft = super().generate(payload)
            if case in ("recover", "during_correction", "repeat") and (self.calls == 1 or case == "repeat"):
                draft["claims"][0]["text"] = "Unsupported"
            if case == "unknown":
                draft["claims"][0]["chunk_id"] = "unknown"
            if case == "selection":
                draft["claims"] = []
            return draft

    provider = Provider()
    orig = s.chemistry.explain
    original_search = search.search
    original_screen = s.formulation_engine.screen

    def explain(req, evidence, *args, **kwargs):
        if case in (
            "source_id",
            "source_url",
            "source_location",
            "claim_summary",
            "source_title",
            "chunk_id",
            "source_review_status",
        ):
            evidence[0][case] = "altered"
        if case == "nested":
            evidence[0]["species"].append("altered")
        if case == "during_correction" and provider.calls:
            evidence[0]["source_id"] = "altered"
        gen = orig(req, evidence, *args, **kwargs)
        if case == "citation":
            gen.claims[0].citation.source_title = "altered"
        return gen

    def lookup(q):
        if case == "retrieval":
            raise RuntimeError("offline")
        response = original_search(q)
        if case == "missing" and q.chunk_tag == "diagnosis":
            response.hits = []
        if case == "provenance":
            response.dataset_hash = "a" * 64
        return response

    def screen(*args, **kwargs):
        formulas, controls, audit = original_screen(*args, **kwargs)
        formulas[0].id = "invalid"
        return formulas, controls, audit

    request = RunRequest(min_protein_g=50) if case == "impossible" else RunRequest()
    with ExitStack() as stack:
        spy = stack.enter_context(patch.object(search, "search", side_effect=lookup))
        stack.enter_context(patch.object(s.chemistry, "explain", explain))
        if case == "formulation":
            stack.enter_context(patch.object(s.formulation_engine, "screen", screen))
        if case == "interpret":
            stack.enter_context(patch.object(report_interpretation, "interpret", side_effect=RuntimeError))
        if case == "assembly":
            stack.enter_context(patch.object(s, "RunResult", side_effect=ValueError))
        start = time.perf_counter()
        result = None
        try:
            result = s.run_workflow(request, search, provider)
            status = result.status
            events = result.timeline
        except Exception as exc:
            status = getattr(exc, "code", type(exc).__name__)
            events = getattr(exc, "timeline", [])
        elapsed = round((time.perf_counter() - start) * 1000, 3)
    accepted = status == "report_ready"
    expected = case in ("valid", "recover")
    row = dict(
        case=case,
        expected_ready=expected,
        status=status,
        invalid_accepted=accepted and not expected,
        recoverable=case == "recover",
        recovered=accepted if case == "recover" else None,
        corrections=sum(e.decision == "CORRECTION_REQUESTED" for e in events),
        queries=spy.call_count,
        generation_calls=provider.calls,
        ms=elapsed,
        trace=bool(events),
        events=[[e.agent, e.decision, e.status, e.reason_codes, e.duration_ms] for e in events],
    )
    if accepted:
        raw = json.dumps([f.model_dump(mode="json") for f in result.formulations], sort_keys=True)
        nutrition = json.dumps(result.impact["nutrition"], sort_keys=True)
        row.update(
            recipe=hashlib.sha256(raw.encode()).hexdigest(),
            nutrition=hashlib.sha256(nutrition.encode()).hexdigest(),
            constraints=all(
                not s.formulation_engine.check_formula(f, request, search.snapshot)
                for f in result.formulations
            ),
        )
    return row


if __name__ == "__main__":
    side = sys.argv[1]
    assert side in ("before", "after")
    services = (ROOT / "var/base222" if side == "before" else ROOT) / "services"
    sys.path.insert(0, str(services))
    os.environ["HF_HUB_OFFLINE"] = "1"
    mem = {"initial": rss()}
    tick = time.perf_counter()
    from algamask.agents import supervisor

    assert Path(supervisor.__file__).is_relative_to(services)
    mem["graph"] = rss()
    from algamask.embeddings import LocalSentenceEmbeddings
    from algamask.rag import EvidenceSearch

    encoder = LocalSentenceEmbeddings()
    mem["encoder"] = rss()
    search = EvidenceSearch(DATA, INDEX, encoder, hybrid=True, development=True)
    mem["index"] = rss()
    stop = threading.Event()
    samples = []

    def monitor():
        while not stop.wait(0.005):
            samples.append(rss()[0])

    def run(case):
        samples.clear()
        before = rss()[0]
        row = attempt(case)
        after, high = rss()
        row.update(peak=max(before, after, *samples), end=after, process_peak=high)
        return row

    threading.Thread(target=monitor, daemon=True).start()
    cold = run("valid")
    cold_ms = round((time.perf_counter() - tick) * 1000, 3)
    mem["cold"] = rss()
    warm = [run("valid") for _ in range(30)]
    mem["repeated"] = rss()
    cases = "valid recover repeat selection missing unknown citation source_id source_url source_location claim_summary source_title chunk_id source_review_status nested during_correction provenance outage timeout retrieval formulation impossible assembly interpret".split()
    faults = [run(case) for case in cases]
    stop.set()
    mem["final"] = rss()
    from compare_retrieval import measure

    metrics = measure(search)
    report = dict(
        os=platform.platform(),
        cpu=platform.processor(),
        python=platform.python_version(),
        manifest=search.manifest,
        memory=mem,
        cold=cold,
        cold_ms=cold_ms,
        warm=warm,
        faults=faults,
        claims=claims(),
        retrieval=metrics["combined"],
    )
    (OUT / f"integrity_{side}.json").write_text(json.dumps(report, indent=2) + "\n")
