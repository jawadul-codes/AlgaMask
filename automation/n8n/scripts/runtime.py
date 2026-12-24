"""Isolated, loopback-only n8n installation and CLI provisioning."""

import argparse
from history import recorder
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import socket
import subprocess
import tempfile
import urllib.request
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
LOCAL = ROOT / ".local"
PREFIX = LOCAL / "runtime"
PACKAGE = PREFIX / "node_modules" / "n8n"
CLI = PACKAGE / "bin" / "n8n"
VERSION = "2.50.17"
WORKFLOW = ROOT / "workflows" / "algamask-screening.json"


def configure():
    LOCAL.mkdir(exist_ok=True, mode=0o700)
    path = ROOT / ".env"
    text = (path if path.exists() else ROOT / ".env.example").read_text(encoding="utf-8-sig")
    settings = {}
    for line in text.splitlines():
        if line.strip() and not line.lstrip().startswith("#"):
            key, value = line.split("=", 1)
            settings[key.strip()] = value.strip()
    changed = not path.exists()
    for key in ("N8N_ENCRYPTION_KEY", "ALGAMASK_WEBHOOK_SECRET"):
        if not settings.get(key):
            settings[key] = secrets.token_hex(32)
            changed = True
    if changed:
        with tempfile.NamedTemporaryFile("w", dir=LOCAL, delete=False) as output:
            for name, value in settings.items():
                print(f"{name}={value}", file=output)
        os.replace(output.name, path)
    settings.update({k: os.environ[k] for k in settings if k in os.environ})
    base = settings["ALGAMASK_API_BASE_URL"].rstrip("/")
    if not re.fullmatch(r"http://127\.0\.0\.1:[0-9]{1,5}", base):
        raise SystemExit("Use a loopback API address with explicit port.")
    port = int(settings["N8N_PORT"])
    if settings["ALGAMASK_WEBHOOK_SECRET"] == settings["N8N_ENCRYPTION_KEY"] or any(
        len(settings[k]) < 24 for k in ("ALGAMASK_WEBHOOK_SECRET", "N8N_ENCRYPTION_KEY")
    ):
        raise SystemExit("Use independent secrets of at least 24 characters.")
    env = {k: v for k, v in os.environ.items() if not k.startswith(("N8N_", "DB_", "ALGAMASK_"))}
    env.update(
        N8N_USER_FOLDER=str(LOCAL), N8N_HOST="127.0.0.1", N8N_LISTEN_ADDRESS="127.0.0.1",
        N8N_PORT=str(port), WEBHOOK_URL=f"http://127.0.0.1:{port}/",
        N8N_ENCRYPTION_KEY=settings["N8N_ENCRYPTION_KEY"],
        GENERIC_TIMEZONE=settings["GENERIC_TIMEZONE"],
        N8N_DIAGNOSTICS_ENABLED="false", N8N_VERSION_NOTIFICATIONS_ENABLED="false",
        N8N_BLOCK_ENV_ACCESS_IN_NODE="true", N8N_PERSONALIZATION_ENABLED="false",
        N8N_PAYLOAD_SIZE_MAX="1", EXECUTIONS_DATA_PRUNE="true",
        EXECUTIONS_DATA_MAX_AGE="72", EXECUTIONS_DATA_PRUNE_MAX_COUNT="500",
        EXECUTIONS_DATA_SAVE_ON_SUCCESS="none", EXECUTIONS_DATA_SAVE_ON_ERROR="none",
        EXECUTIONS_DATA_SAVE_MANUAL_EXECUTIONS="false",
    )
    return settings, env, port, base


def install():
    if not CLI.exists() or json.loads((PACKAGE / "package.json").read_text())["version"] != VERSION:
        npm = shutil.which("npm.cmd" if os.name == "nt" else "npm")
        if not npm:
            raise SystemExit("Install Node.js 24 with npm first.")
        subprocess.run([npm, "install", "--prefix", str(PREFIX), "--no-audit", "--no-fund",
                        f"n8n@{VERSION}"], check=True)


def warm_workflow(settings, port):
    """Exercise the runner, storage and preflight without submitting a screening."""
    probe = {"request_id": str(uuid4()), "include_report": False,
             "formulation": {"serving_g": 44, "min_protein_g": 50}}
    request = urllib.request.Request(
        f"http://127.0.0.1:{port}/webhook/algamask/screen",
        data=json.dumps(probe).encode(),
        headers={"Content-Type": "application/json", "X-AlgaMask-Key": settings["ALGAMASK_WEBHOOK_SECRET"]},
    )
    # No proxy or redirects for the local authenticated probe.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    with opener.open(request, timeout=120) as response:
        result = json.load(response)
    if (result.get("request_id") != probe["request_id"]
            or result.get("automation_status") != "blocked"
            or result.get("error_code") != "PREFLIGHT_BLOCKED"
            or result.get("screening_submitted") is not False
            or result.get("history_recorded") is not True):
        raise SystemExit("Workflow not ready. Check backend readiness and metadata recording.")
    print("Workflow ready. Authenticated preflight recorded, no screening submitted.")


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["start", "status", "warm", "install", "provision", "serve"])
    action = parser.parse_args().action
    settings, env, port, base = configure()
    if action == "warm":
        return warm_workflow(settings, port)
    if action == "status":
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/healthz/readiness", timeout=4) as response:
            print(response.status, response.read().decode())
        return
    install()
    if action == "install":
        return
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", port))

    def run(*args):
        subprocess.run(["node", str(CLI), *args], cwd=LOCAL, env=env, check=True)

    if action in ("start", "provision"):
        workflow = json.loads(WORKFLOW.read_text(encoding="utf-8-sig").replace("http://127.0.0.1:8000", base).replace("http://127.0.0.1:5679/receipt", f"http://127.0.0.1:{port + 11}/receipt"))
        with tempfile.TemporaryDirectory(dir=LOCAL) as temp:
            cred = Path(temp) / "credential.json"
            cred.write_text(json.dumps([{
                "id": "AlgaMaskHeader01", "name": "AlgaMask Header", "type": "httpHeaderAuth",
                "data": {"name": "X-AlgaMask-Key", "value": settings["ALGAMASK_WEBHOOK_SECRET"]},
            }]))
            run("import:credentials", f"--input={cred}")
            cred.unlink()
            export = Path(temp) / "workflow.json"
            export.write_text(json.dumps(workflow))
            run("import:workflow", f"--input={export}")
            run("publish:workflow", "--id=" + workflow["id"])
    if action in ("start", "serve"):
        try:
            with recorder(port + 11, settings["ALGAMASK_WEBHOOK_SECRET"]):
                run("start")
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
