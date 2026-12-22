"""Loopback receipt store. Only accept bounded metadata from the workflow."""
import json
import secrets
import sqlite3
import threading
from contextlib import closing, contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

DB = Path(__file__).resolve().parents[1] / ".local" / "receipts.sqlite3"
FIELDS = set("""execution_id workflow version started_at completed_at duration_ms stage_ms
retry_count polling_count completed_stages request_id run_id job_id automation_status
screening_status failed_stage error_code report_available""".split())
STAGES = set("validation health storage preflight screening poll result report".split())


def save(record):
    if not isinstance(record, dict) or record.keys() - FIELDS:
        raise ValueError
    for key, value in record.items():
        if key == "stage_ms":
            if not isinstance(value, dict) or value.keys() - STAGES or any(type(v) is not int for v in value.values()):
                raise ValueError
        elif key == "completed_stages":
            if not isinstance(value, list) or set(value) - STAGES:
                raise ValueError
        elif value is not None and (type(value) not in (bool, str, int) or len(str(value)) > 128):
            raise ValueError
    if not str(record["execution_id"]).isdigit():
        raise ValueError
    with closing(sqlite3.connect(DB)) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS events (id TEXT UNIQUE, payload TEXT)")
        db.execute("INSERT OR IGNORE INTO events VALUES (?,?)", (record["execution_id"], json.dumps(record)))
        db.execute("DELETE FROM events WHERE rowid NOT IN (SELECT rowid FROM events ORDER BY rowid DESC LIMIT 50)")


def history():
    if not DB.exists():
        return []
    with closing(sqlite3.connect(DB.as_uri() + "?mode=ro", uri=True)) as db:
        return [json.loads(row[0]) for row in db.execute("SELECT payload FROM events ORDER BY rowid DESC")]


@contextmanager
def recorder(port, key):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            if self.path != "/receipt" or not secrets.compare_digest(
                self.headers.get("X-AlgaMask-Key", "").encode(), key.encode()
            ):
                self.send_error(403)
                return
            try:
                size = int(self.headers["Content-Length"])
                if not 0 < size <= 4096:
                    raise ValueError
                save(json.loads(self.rfile.read(size)))
            except (ValueError, TypeError, KeyError, sqlite3.Error):
                self.send_error(400)
                return
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b'{"recorded":true}')

    with ThreadingHTTPServer(("127.0.0.1", port), Handler) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            yield
        finally:
            server.shutdown()


if __name__ == "__main__":
    print(json.dumps(history(), indent=2))
