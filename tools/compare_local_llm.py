"""Summarize three benchmark logs, retaining failures in all latency statistics."""
import argparse
import hashlib
import json
from math import ceil
from pathlib import Path
from statistics import median


def summarize(rows, reference):
    reference = reference[:len(rows)]
    if [(r["case"], r["evidence"]) for r in rows] != [(r["case"], r["evidence"]) for r in reference]:
        raise ValueError("Different retrieved evidence or sample counts")
    warm = rows[1:]
    chats = [m for r in warm for m in r["transport"] if m["route"] == "chat"]
    successful = [(r, a) for r, a in zip(rows, reference) if r["grounded"]]
    summary = dict(first_ms=rows[0]["chemistry_ms"], first_screening_ms=rows[0]["screening_ms"],
                   subsequent=len(warm), status_equal=sum(r["status"] == a["status"] for r, a in zip(rows, reference)),
                   grounded=len(successful), total=len(rows),
                   first_pass=sum(r["attempts"] == 1 and r["grounded"] for r in rows),
                   corrections=sum(r["attempts"] == 2 for r in rows),
                   recovered=sum(r["attempts"] == 2 and r["grounded"] for r in rows),
                   timeouts=sum("PROVIDER_TIMEOUT" in str(r["errors"]) for r in rows),
                   calls=sum(r["attempts"] for r in rows),
                   retrieval_calls=sum(r["retrieval_calls"] for r in rows),
                   peak_mib=max(r["peak_mib"] for r in rows),
                   selected=sum(len(r["selected"]) for r in rows),
                   available=sum(len(r["evidence"]) for r in rows),
                   recipes_equal=sum(r["recipes"] == a["recipes"] for r, a in successful),
                   nutrition_equal=sum(r["nutrition"] == a["nutrition"] for r, a in successful))
    for key in ("chemistry_ms", "screening_ms"):
        values = sorted(r[key] for r in warm)
        summary[key] = dict(median=median(values), p95=values[ceil(.95 * len(values)) - 1])
    for key in ("prompt_eval_count", "eval_count", "load_duration", "prompt_eval_duration", "eval_duration"):
        values = [m[key] for m in chats if key in m]
        summary[key] = median(values) if values else None
    speeds = [m["eval_count"] * 1e9 / m["eval_duration"] for m in chats
              if "eval_count" in m and m.get("eval_duration")]
    summary["tokens_per_second"] = round(median(speeds), 2) if speeds else None
    return summary


def measurements(files, names):
    """Keep reproducible per-run comparisons without duplicating full nutrition records."""
    for name, (header, *rows) in zip(names, files):
        yield dict(configuration=name, **header)
        for sequence, row in enumerate(rows):
            nutrition = json.dumps(row["nutrition"], sort_keys=True, allow_nan=False).encode()
            yield dict(sequence=sequence, nutrition_sha256=hashlib.sha256(nutrition).hexdigest(),
                       **{k: v for k, v in row.items() if k not in {"nutrition", "timeline", "limitations"}})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("logs", type=Path, nargs=3, help="extractive, original, upgraded")
    parser.add_argument("--matched", action="store_true", help="Require equal before/after sample counts")
    parser.add_argument("--measurements", type=Path, help="Write a new compact JSONL archive")
    args = parser.parse_args()
    files = [[json.loads(line) for line in p.read_text(encoding="utf8").splitlines()] for p in args.logs]
    if args.matched and len(set(map(len, files))) != 1:
        parser.error("Different sample counts")
    if [f[0]["provider"] for f in files] != ["local_evidence_summary", "ollama", "ollama"]:
        parser.error("Expected extractive followed by two Ollama logs")
    if any(len(f) < 3 for f in files):
        parser.error("Each log needs an initial and a subsequent screening")
    if files[1][0]["model"] != files[2][0]["model"]:
        parser.error("Different model tags")
    for key in ("dataset", "index", "cases"):
        if any(f[0][key] != files[0][0][key] for f in files):
            parser.error("Different " + key)
    if len({r["digest"] for f in files[1:] for r in f[1:]}) != 1 or not files[1][1]["digest"]:
        parser.error("Missing or inconsistent model identity")
    names = ("extractive", "before_fix", "after_fix") if args.matched else ("extractive", "original", "upgraded")
    result = {name: summarize(f[1:], files[0][1:]) for name, f in zip(names, files)}
    if args.matched:
        result["same_selection"] = sum(a["grounded"] and b["grounded"] and a["selected"] == b["selected"]
                                       for a, b in zip(files[1][1:], files[2][1:]))
    if args.measurements:
        with args.measurements.open("x", encoding="utf8") as output:
            for row in measurements(files, names):
                print(json.dumps(row, allow_nan=False), file=output)
    print(json.dumps(result, indent=2))
