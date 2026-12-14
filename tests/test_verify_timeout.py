"""Story 3.4a (FR-12, AD-5, AD-24, audit MV-15): verify timeout and internal errors.

A fake Source adapter is put in `verify.SOURCE_ADAPTERS` (the seam of the engine): one that sleeps longer
than `verify.timeoutSeconds`, one that raises a non-`UxuiError` exception. Each case runs in process and in a
child process of the CLI, where stdout must hold exactly one JSON Envelope and diagnostics go to stderr.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import pytest

from tests.regression import build_fixtures
from uxui_cli import verify
from uxui_cli.config import DEFAULT_VERIFY_TIMEOUT_SECONDS, convert_config, load_schema, verify_timeout_seconds
from uxui_cli.kernel import UxuiError
from uxui_cli.main import main

ROOT = Path(__file__).resolve().parents[1]
TIMEOUT_SEC = 1
SLOW_ADAPTER_SEC = 5
# AC: the process ends within the timeout plus this margin.
HANG_MARGIN_SEC = 5
CHILD_TIMEOUT_SEC = 120
BOOM = "check exploded"

# Child prelude: replace the CSS adapter, then run the real CLI entry point.
_CHILD = """
import sys, time
from uxui_cli import verify
from uxui_cli.main import main
def slow(*a): time.sleep({slow})
def boom(*a): raise RuntimeError({boom!r})
verify.SOURCE_ADAPTERS[".css"] = {kind}
sys.exit(main(sys.argv[1:]))
"""


@pytest.fixture(scope="module")
def enterprise_v2(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Staged `enterprise` with its config converted to schema v2 and `verify.timeoutSeconds` = 1."""
    _dist, fixtures = build_fixtures(ROOT, tmp_path_factory.mktemp("s34a-timeout"))
    repo = fixtures / "enterprise"
    p = repo / "design.config.json"
    cfg, _notes = convert_config(json.loads(p.read_text(encoding="utf-8")))
    cfg["verify"] = {"timeoutSeconds": TIMEOUT_SEC}
    p.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
    return repo


def _child(kind: str, *argv: str) -> tuple[subprocess.CompletedProcess[str], float]:
    code = _CHILD.format(slow=SLOW_ADAPTER_SEC, boom=BOOM, kind=kind)
    start = time.monotonic()
    r = subprocess.run([sys.executable, "-c", code, *argv], capture_output=True, text=True, timeout=CHILD_TIMEOUT_SEC, cwd=ROOT)
    return r, time.monotonic() - start


def _tree(root: Path) -> set[str]:
    return {p.relative_to(root).as_posix() for p in root.rglob("*")}


def test_story_3_4a_timeout_key_in_config_schema() -> None:
    sub = load_schema(2)["properties"]["verify"]
    assert sub["properties"]["timeoutSeconds"] == {**sub["properties"]["timeoutSeconds"], "type": "integer", "minimum": 1}
    assert verify_timeout_seconds({}) == DEFAULT_VERIFY_TIMEOUT_SECONDS == 90
    assert verify_timeout_seconds({"verify": {"timeoutSeconds": 7}}) == 7
    for bad in (0, -1, 1.5, "9", True, None):
        with pytest.raises(UxuiError) as e:
            verify_timeout_seconds({"verify": {"timeoutSeconds": bad}})
        assert e.value.reason_code == "CONFIG_INVALID"
    with pytest.raises(UxuiError):
        verify_timeout_seconds({"verify": {"other": 1}})


def test_story_3_4a_slow_adapter_times_out_in_process(
        enterprise_v2: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(verify.SOURCE_ADAPTERS, ".css", lambda *a: time.sleep(SLOW_ADAPTER_SEC) or [])
    start = time.monotonic()
    code = main(["verify", "--project", str(enterprise_v2), "--json"])
    elapsed = time.monotonic() - start
    env = json.loads(capsys.readouterr().out)
    assert (code, env["status"], env["reasonCode"], env["exitCode"]) == (3, "NOT_RUN", "TIMEOUT", 3)
    assert elapsed < TIMEOUT_SEC + HANG_MARGIN_SEC


def test_story_3_4a_slow_adapter_times_out_in_cli_process(enterprise_v2: Path) -> None:
    r, elapsed = _child("slow", "verify", "--project", str(enterprise_v2), "--json")
    env: dict[str, Any] = json.loads(r.stdout)  # stdout holds only the Envelope
    assert (r.returncode, env["status"], env["reasonCode"]) == (3, "NOT_RUN", "TIMEOUT")
    assert elapsed < TIMEOUT_SEC + HANG_MARGIN_SEC


def test_story_3_4a_check_raising_non_uxui_error_is_internal_error(enterprise_v2: Path, tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    shutil.copytree(enterprise_v2, repo)
    before = _tree(repo)
    r, _ = _child("boom", "verify", "--project", str(repo), "--json")
    env = json.loads(r.stdout)
    assert (r.returncode, env["status"], env["reasonCode"], env["exitCode"]) == (5, "ERROR", "INTERNAL_ERROR", 5)
    assert BOOM in r.stderr and "Traceback" not in r.stderr
    for argv in (("--verbose", "verify", "--project", str(repo), "--json"), ("verify", "--project", str(repo), "--json", "--verbose")):
        r, _ = _child("boom", *argv)
        assert json.loads(r.stdout)["reasonCode"] == "INTERNAL_ERROR" and r.returncode == 5
        assert "Traceback" in r.stderr and BOOM in r.stderr and "Traceback" not in r.stdout
    assert _tree(repo) == before  # no log file written
