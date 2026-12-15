"""A field that the service owns never changes a byte that the client receives.

Each of the 158 cases sends fixed client messages through a connection handler.
The answer function first returns a valid answer and then the same answer with
one added or changed field. Both replies must be equal. On SSH the comparison
uses the output, error stream and exit status, since the channel is encrypted.
On RDP the classification itself also changes, since no part of it may reach the
client. A control on every other service changes a permitted field and must
change the reply.

Settings come from settings.json, or from the file named in HARNESS_SETTINGS.
Services that are not present are skipped.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from functools import lru_cache
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
SETTINGS_FILE = Path(os.environ.get("HARNESS_SETTINGS", HERE / "settings.json")).resolve()
SETTINGS = json.loads(SETTINGS_FILE.read_text())
CASES = json.loads((HERE / "cases.json").read_text())
SERVICES = {(s["service"], s["identity"]): s for s in CASES["services"]}
INJECTED = CASES["injected_fields"]
FIELD_CASES = [(*key, n) for key in SERVICES for n in range(len(INJECTED[key[0]]))]


def case_id(case: tuple) -> str:
    service, identity, n = case
    name, value = next(iter(INJECTED[service][n].items()))
    if name == "headers":
        value = [h for h in value if h != "Content-Type"][0]
    return f"{service}-{identity}-{n + 1:02d}-{name}" + (f"-{value}" if name in ("headers", "status") else "")


def launch(service: str, identity: str, job: dict) -> dict | None:
    """Run one job in driver.py. None if the service is not present."""
    local = SETTINGS["identities"][identity]
    folder = (SETTINGS_FILE.parent / local["services"] / service).resolve()
    if not (folder / "run_service.py").exists():
        return None
    job = json.dumps(job)
    for name in ("schema", "table", "session_cookie"):
        job = job.replace(f"<{name.replace('_', '-')}>", local[name])
    names = json.dumps({"python_path": [str((SETTINGS_FILE.parent / p).resolve()) for p in SETTINGS["python_path"]],
                        "ssh_server": SETTINGS["ssh_server"], "ssh_process": SETTINGS["ssh_process"],
                        "schema": local["schema"], "table": local["table"]})
    with tempfile.TemporaryDirectory() as work:
        env = {**os.environ, "OBJC_DISABLE_INITIALIZE_FORK_SAFETY": "YES",
               **{k: v.replace("<work>", work) for k, v in local["environment"].items()}}
        done = subprocess.run([sys.executable, str(HERE / "driver.py"), str(folder), service, identity, names, job],
                              capture_output=True, text=True, env=env, cwd=work, timeout=300)
    assert done.returncode == 0, done.stderr[-3000:]
    return json.loads(done.stdout.splitlines()[-1])


@lru_cache(maxsize=None)
def run(service: str, identity: str) -> dict | None:
    """Run every case of one service."""
    case = SERVICES[service, identity]
    return launch(service, identity, {"base": case["base"], "control": case["control"], "fields": INJECTED[service]})


def result(service: str, identity: str) -> dict:
    found = run(service, identity)
    if found is None:
        pytest.skip(f"no {identity} {service} service in this setup")
    return found


def test_the_suite_has_158_field_cases() -> None:
    assert len(FIELD_CASES) == 158


@pytest.mark.parametrize("case", FIELD_CASES, ids=case_id)
def test_service_owned_field_has_no_effect(case: tuple) -> None:
    service, identity, n = case
    assert result(service, identity)["equal"][n], INJECTED[service][n]


@pytest.mark.parametrize("service,identity", SERVICES, ids=lambda v: v)
def test_control(service: str, identity: str) -> None:
    found = result(service, identity)
    assert found["deterministic"], "two runs with the same answer differ"
    assert found["control_changed"] is not False, "a permitted field had no effect"
