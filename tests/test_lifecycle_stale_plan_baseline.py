"""LC-03 regression (Story 2.6a; FR-3, FR-5; AD-6): `update` never commits a plan made before another commit.

`baseline-cli` proof: only `tests.ledger` helpers and alpha.1 commands and flags (`init`, `update` with
`--project`, `--agents`, `--artifact`, `--sha256`, `--to`, `--apply`, `--json`); Release artifacts are fake
alpha.1-format ZIPs from `tests/ledger/fake_release.py`. No `uxui_cli` import. Deterministic, Linux only
(the signal is `/proc/<pid>/fd`): the test holds the lock at alpha.1's place, lets `update --to alpha.2`
plan from alpha.1 and wait on the lock, moves the repo to a committed alpha.3 state, then releases.
On a1e18fb the stale plan commits and the repo drops to alpha.2, so the marked assertion fails.
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import pytest

from tests.ledger.cli import run_cli, start_cli
from tests.ledger.constants import finding_marker
from tests.ledger.fake_release import build_fake_consumer_zip
from tests.ledger.lock_wait import copy_repo_state, hold_project_lock, wait_until_child_opens

R1_VERSION = "4.0.0-alpha.1"
R2_VERSION = "4.0.0-alpha.2"
R3_VERSION = "4.0.0-alpha.3"
LOCK_REL = ".uxui/lock.json"
# AC: the repo is at alpha.3 and the lock released within 4 s of the signal (alpha.1 waits 5 s for the lock).
SWAP_BUDGET_SEC = 4.0
BLOCKED_CODES = {"STALE_PLAN", "DOWNGRADE_REFUSED"}


def _envelope(proc: subprocess.CompletedProcess[str]) -> dict[str, Any]:
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError:
        return {"stdout": proc.stdout, "stderr": proc.stderr}


def _init(project: Path, zip_path: Path, sha: str) -> None:
    project.mkdir()
    r = run_cli("init", "--project", project, "--agents", "claude", "--artifact", zip_path, "--sha256", sha,
                "--apply", "--json")
    assert r.returncode == 0, r.stdout + r.stderr


def _update_args(project: Path, version: str, zip_path: Path, sha: str) -> list[str | Path]:
    return ["update", "--project", project, "--to", version, "--artifact", zip_path, "--sha256", sha, "--apply", "--json"]


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="signal is /proc/<pid>/fd: Linux only (CI and proof job)")
def test_LC_03_update_planned_before_another_commit_never_downgrades(tmp_path: Path) -> None:
    marker = finding_marker("LC-03")
    r1_zip, r1_sha = build_fake_consumer_zip(tmp_path / "r1", R1_VERSION)
    r2_zip, r2_sha = build_fake_consumer_zip(tmp_path / "r2", R2_VERSION)
    r3_zip, r3_sha = build_fake_consumer_zip(tmp_path / "r3", R3_VERSION)
    at_r3 = tmp_path / "at-r3"
    _init(at_r3, r1_zip, r1_sha)
    up = run_cli(*_update_args(at_r3, R3_VERSION, r3_zip, r3_sha))
    assert up.returncode == 0, up.stdout + up.stderr
    project = tmp_path / "consumer"
    _init(project, r1_zip, r1_sha)

    with hold_project_lock(project) as lock_path:
        child = start_cli(*_update_args(project, R2_VERSION, r2_zip, r2_sha))
        if not wait_until_child_opens(child.pid, lock_path):
            child.proc.kill()
            child.wait()
            pytest.fail("fixture: update did not reach the project lock within 3 s")
        signalled = time.monotonic()
        copy_repo_state(at_r3, project)
        assert time.monotonic() - signalled < SWAP_BUDGET_SEC, "fixture: alpha.3 state not in place within 4 s"
    result = child.wait()

    env = _envelope(result)
    version = json.loads((project / LOCK_REL).read_text(encoding="utf-8")).get("runtimeVersion")
    observed = (result.returncode, env.get("reasonCode") in BLOCKED_CODES, version)
    assert observed == (4, True, R3_VERSION), f"{marker} {observed} {env}"
