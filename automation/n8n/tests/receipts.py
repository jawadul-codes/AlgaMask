"""Exercise the local history store independently of workflow execution."""
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import history

with tempfile.TemporaryDirectory() as directory:
    history.DB = Path(directory) / "test.db"
    def record(i):
        history.save({"execution_id": str(i), "stage_ms": {"health": 7}})
    with ThreadPoolExecutor(8) as pool:
        list(pool.map(record, range(50)))
    assert {item["execution_id"] for item in history.history()} == set(map(str, range(50)))
    record(50)
    record(50)
    assert len(history.history()) == 50 and history.history()[0]["execution_id"] == "50"
    for field in ("headers", "formulation", "result", "credentials"):
        try:
            history.save({"execution_id":"55", field:"discard"})
        except ValueError:
            continue
        raise AssertionError(field)
    print("Concurrent writes, 50-record retention, replay and restricted fields passed.")
