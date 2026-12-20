"""Summarize integrity_before.json and integrity_after.json in Markdown."""

import json
from pathlib import Path
from statistics import median, mean
import math

folder = Path("benchmarks/orchestration")
before, after = [json.loads((folder / f"integrity_{side}.json").read_text()) for side in ("before", "after")]
assert before["manifest"] == after["manifest"]
assert [x["case"] for x in before["faults"]] == [x["case"] for x in after["faults"]]
mutations = "source_id source_url source_location claim_summary source_title chunk_id source_review_status nested during_correction".split()
classes = dict(
    recover="UNSUPPORTED_CLAIM",
    repeat="UNSUPPORTED_CLAIM",
    selection="MISSING_EVIDENCE_SELECTION",
    unknown="CITATION_SELECTION_ERROR",
    outage="PROVIDER_UNAVAILABLE",
    timeout="PROVIDER_TIMEOUT",
    missing="INSUFFICIENT_EVIDENCE",
    citation="CITATION_PROVENANCE_MISMATCH",
)


def p95(times):
    return sorted(times)[math.ceil(0.95 * len(times)) - 1]


def ratio(rows, test):
    return f"{sum(bool(test(r)) for r in rows)}/{len(rows)}"


def metrics(data):
    rows = data["warm"]
    times = [r["ms"] for r in rows]
    cases = {r["case"]: r for r in data["faults"]}
    claims = data["claims"]
    valid = [r for r in claims if r["expected"]]
    invalid = [r for r in claims if not r["expected"]]
    faults = data["faults"]
    bad = [r for r in faults if not r["expected_ready"]]
    deny = lambda r: not r["invalid_accepted"]
    codes = lambda r: [c for event in r["events"] for c in event[3]]
    result = {
        "Cold incl imports ms": data["cold_ms"],
        "Warm median ms": median(times),
        "Warm P95 ms": p95(times),
        "Mean search calls": mean(r["queries"] for r in rows),
        "Mean generation calls": mean(r["generation_calls"] for r in rows),
        "Top 1": str(data["retrieval"]["first"]) + "/56",
        "Recall@3": str(data["retrieval"]["top3"]) + "/56",
        "MRR": data["retrieval"]["mrr"],
        "Recipe matches baseline": ratio(rows, lambda r: r.get("recipe") == before["warm"][0]["recipe"]),
        "Nutrition matches baseline": ratio(
            rows, lambda r: r.get("nutrition") == before["warm"][0]["nutrition"]
        ),
        "Constraints satisfied": ratio(rows, lambda r: r.get("constraints")),
        "Warm six events": ratio(rows, lambda r: len(r["events"]) == 6),
        "Returned or structured stop": ratio(faults, lambda r: r["trace"]),
        "Evidence changes blocked": ratio([cases[m] for m in mutations], deny),
        "Valid accepted": ratio(valid, lambda c: c["accepted"]),
        "Valid falsely rejected": ratio(valid, lambda c: not c["accepted"]),
        "Invalid rejected": ratio(invalid, lambda c: not c["accepted"]),
        "Invalid accepted": ratio(invalid, lambda c: c["accepted"]),
        "Correctable recovered": ratio([cases["recover"]], lambda r: r["recovered"]),
        "Non-ready safely withheld": ratio(bad, deny),
        "False ready": ratio(bad, lambda r: r["invalid_accepted"]),
        "False rejection": ratio([cases["valid"], cases["recover"]], lambda r: r["status"] != "report_ready"),
        "Specific reason matched": ratio(list(classes), lambda k: classes[k] in codes(cases[k])),
        "Unauthorized corrections": ratio(
            faults,
            lambda r: (
                r["corrections"]
                > int(r["case"] in ["recover", "repeat", "selection", "unknown", "during_correction"])
            ),
        ),
        "Outage corrections": cases["outage"]["corrections"],
        "Final failure traces": ratio(
            [cases["assembly"], cases["interpret"]], lambda r: len(r["events"]) >= 6
        ),
        "Any trace retained": ratio(faults, lambda r: r["trace"]),
    }
    for key, group in dict(
        Citation="source_id source_title source_location source_url chunk_id",
        Provenance="dataset_hash support_class review_status",
        Qualification="qualification",
        Numerical="numeric",
        Units="units",
        Unsupported="invented unsupported mechanism",
    ).items():
        result[key + " corruption rejected"] = ratio(
            [r for r in claims if r["case"] in group.split()], lambda r: not r["accepted"]
        )
    for k, (rss, _) in data["memory"].items():
        result[k + " RSS MiB"] = rss
    result["Warm growth MiB"] = data["memory"]["repeated"][0] - data["memory"]["cold"][0]
    result["OS peak through warm MiB"] = data["memory"]["repeated"][1]
    result["OS peak through probes MiB"] = data["memory"]["final"][1]
    result["Sampled peak warm MiB"] = max(r["peak"] for r in rows)
    for key in ("valid", "outage", "recover", "repeat"):
        result[key + " sampled peak MiB"] = cases[key]["peak"]
        result[key + " ms"] = cases[key]["ms"]
    return result


lines = []


def table(header):
    lines.extend(["", "|" + header + "|", "|" + "---|" * (header.count("|") + 1)])


table("Metric|Before|After|Difference|Change|Status")
a, b = metrics(before), metrics(after)
for k, v in a.items():
    w = b[k]
    if isinstance(v, str):
        n, d = map(int, v.split("/"))
        m, e = map(int, w.split("/"))
        assert d == e
        delta = f"{m - n:+d}|{100 * (m - n) / d:+.2f} pp"
    else:
        delta = f"{w - v:+.3f}|" + (f"{100 * (w - v) / v:+.2f}%" if v > 0 else "n/a")
        v, w = round(v, 3), round(w, 3)
    lines.append(f"|{k}|{v}|{w}|{delta}|{'same' if v == w else 'changed'}|")
table(
    "Agent|Median before ms|Median after ms|P95 before ms|P95 after ms|Success before / after|Failures before / after"
)
for i, event in enumerate(before["warm"][0]["events"]):
    x, y = [[r["events"][i][4] for r in d["warm"]] for d in (before, after)]
    assert all(
        r["events"][i][0] == event[0] and r["events"][i][2] == "completed"
        for d in (before, after)
        for r in d["warm"]
    )
    lines.append(f"|{event[0]}|{median(x):.3f}|{median(y):.3f}|{p95(x)}|{p95(y)}|30/30 both|0 both|")

table("Probe|Before|After|Expected|After passed|Corrections before / after")
for x, y in zip(before["faults"], after["faults"]):
    expected = "ready" if x["expected_ready"] else "withhold"
    ok = (y["status"] == "report_ready") == x["expected_ready"] and y["trace"]
    lines.append(
        f"|{x['case']}|{x['status']}|{y['status']}|{expected}|{ok}|{x['corrections']} / {y['corrections']}|"
    )
for x, y in zip(before["claims"], after["claims"]):
    if not x["mixed"]:
        lines.append(
            f"|claim {x['case']}|{x['accepted']}|{y['accepted']}|accept = {x['expected']}|{y['accepted'] == x['expected']}|n/a|"
        )
Path("docs/INTEGRITY_RESULTS.md").write_text(
    "# Paired integrity measurements\n\nSee [method and limitations](ORCHESTRATION_BENCHMARKS.md).\n"
    + "\n".join(lines)
    + "\n",
    encoding="utf8",
)
