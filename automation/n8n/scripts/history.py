"""Print only the local AlgaMask workflow's bounded, sanitized metadata."""
import json
import sqlite3
from contextlib import closing
from pathlib import Path


def history():
    db = Path(__file__).resolve().parents[1] / ".local" / ".n8n" / "database.sqlite"
    with closing(sqlite3.connect(db.as_uri() + "?mode=ro", uri=True)) as conn:
        row = conn.execute(
            'SELECT "staticData" FROM workflow_entity WHERE id = ?', ("AlgaMaskScreen01",)
        ).fetchone()
    if row is None:
        raise SystemExit("Provision AlgaMask before inspecting workflow history.")
    return (json.loads(row[0] or "{}") or {}).get("global", {}).get("history", [])


if __name__ == "__main__":
    print(json.dumps(history(), indent=2))
