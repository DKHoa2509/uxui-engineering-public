"""Fix after Story 3.4b (AD-5): no code path prints `PASS` where the verify engine does not.

`tools/verify.py --mode consumer` printed the alpha.1 report status: `PASS` for a repo with a live exception
register entry, where `uxui verify` (engine, Story 3.4b) gives `NO_NEW_ISSUES` / `EXCEPTIONS_ACTIVE`. No Runtime
ships the shell since Story 3.2, so its consumer mode is removed (intentional change, CHANGELOG): it exits 2 and
points to `uxui verify`. Package mode is unchanged. Not a `test_verify*` module: the shell runs as a child process,
which the exec guard of those modules forbids.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from tests.exception_fixtures import live_expires  # Story 6.9: at most 365 days ahead
from tests.regression import build_fixtures
from uxui_cli.main import main

ROOT = Path(__file__).resolve().parents[1]
SHELL = ROOT / "tools" / "verify.py"
SHELL_TIMEOUT_SEC = 120
EXIT_USAGE = 2
EXCEPTION_CSS = "\n.test-exception { padding:13px; }\n"
EXCEPTION_ENTRY = {"id": "EX-TEST", "ruleId": "FND-001", "file": "src/app.css", "property": "padding", "value": "13px",
                   "reason": "Fixture", "owner": "A", "reviewer": "B", "expires": live_expires(), "mitigation": "Fixture"}
RAW_COLOR_CSS = "\n.test-invalid { color:#abc; }\n"


@pytest.fixture(scope="module")
def enterprise(tmp_path_factory: pytest.TempPathFactory) -> Path:
    _dist, fixtures = build_fixtures(ROOT, tmp_path_factory.mktemp("shell-never-pass"))
    return fixtures / "enterprise"


def _append(path: Path, text: str) -> None:
    path.write_text(path.read_text(encoding="utf-8") + text, encoding="utf-8")


def _live_exception(repo: Path) -> None:
    _append(repo / "src" / "app.css", EXCEPTION_CSS)
    cfg = json.loads((repo / "design.config.json").read_text(encoding="utf-8"))
    (repo / cfg["exceptionRegisterRef"]).write_text(json.dumps([EXCEPTION_ENTRY]) + "\n", encoding="utf-8")


def _raw_color(repo: Path) -> None:
    _append(repo / "src" / "app.css", RAW_COLOR_CSS)


def _uxui_verify(capsys: pytest.CaptureFixture[str], repo: Path) -> dict[str, Any]:
    code = main(["verify", "--project", str(repo), "--json"])
    env: dict[str, Any] = json.loads(capsys.readouterr().out)
    assert env["exitCode"] == code
    return env


def _shell(*argv: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, str(SHELL), *argv], cwd=ROOT, capture_output=True, encoding="utf-8",
                          timeout=SHELL_TIMEOUT_SEC)


@pytest.mark.parametrize(("case", "edit", "engine_status"), [
    ("live-exception", _live_exception, "NO_NEW_ISSUES"),
    ("raw-color", _raw_color, "FAIL"),
])
def test_fix_3_4b_shell_never_prints_pass_when_uxui_verify_does_not(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], case: str, edit: Any, engine_status: str) -> None:
    repo = Path(shutil.copytree(enterprise, tmp_path / case))
    edit(repo)
    assert _uxui_verify(capsys, repo)["status"] == engine_status
    proc = _shell("--mode", "consumer", "--root", str(repo))
    assert proc.returncode == EXIT_USAGE, proc.stdout + proc.stderr
    assert "PASS" not in proc.stdout and proc.stdout.strip() == ""
    assert "uxui verify" in proc.stderr


def test_fix_3_4b_consumer_mode_is_refused_even_where_uxui_verify_passes(
        enterprise: Path, capsys: pytest.CaptureFixture[str]) -> None:
    # The shell has no status of its own any more: it never repeats a verdict, not even a true PASS.
    assert _uxui_verify(capsys, enterprise)["status"] == "PASS"
    proc = _shell("--mode", "consumer", "--root", str(enterprise))
    assert (proc.returncode, proc.stdout) == (EXIT_USAGE, ""), proc.stderr
