"""LC-07 and LC-15 regressions (Story 2.9; FR-6; AD-6, AD-22): Backup slots only from committed Transactions,
`rollback --to` only a full SemVer.

`baseline-cli` proof: only `tests.ledger` helpers and alpha.1 commands and flags (`init`, `update`, `rollback`,
`status` with `--project`, `--agents`, `--artifact`, `--sha256`, `--to`, `--apply`, `--dry-run`, `--json`); Release
artifacts are fake alpha.1-format ZIPs (`tests/ledger/fake_release.py`). No `uxui_cli` import.
- LC-07: alpha.3 adds a Skill whose directory the repo holds read-only (POSIX), so the file write of `update` fails
  however the file is written. alpha.1 keeps (and prunes) a slot before it commits: each failed `update` adds an
  alpha.2 slot and pushes the alpha.1 slot out, so `rollback --to 4.0.0-alpha.1` finds nothing.
- LC-15: alpha.1 matches `--to` as a suffix of the slot directory name, so `--to alpha.1` rolls back (exit 0).
"""
from __future__ import annotations

import json
import os
import shutil
import stat
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from tests.ledger.cli import run_cli
from tests.ledger.constants import finding_marker
from tests.ledger.fake_release import FAKE_CONSUMER_ROOT, build_fake_consumer_zip

R1_VERSION = "4.0.0-alpha.1"
R2_VERSION = "4.0.0-alpha.2"
R3_VERSION = "4.0.0-alpha.3"
LOCK_REL = ".uxui/lock.json"
BACKUPS_REL = ".uxui/transactions/backups"
# Skill alpha.3 adds; its projection directory is made read-only before the failing updates.
EXTRA_SKILL = "uxui-extra"
EXTRA_SKILL_DIR_REL = f".claude/skills/{EXTRA_SKILL}"
READ_ONLY_DIR_MODE = stat.S_IRUSR | stat.S_IXUSR | stat.S_IRGRP | stat.S_IXGRP | stat.S_IROTH | stat.S_IXOTH
FAILED_UPDATE_RUNS = 3

POSIX_NON_ROOT = sys.platform != "win32" and hasattr(os, "geteuid") and os.geteuid() != 0


def _envelope(proc: subprocess.CompletedProcess[str]) -> dict[str, Any]:
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError:
        return {"stdout": proc.stdout, "stderr": proc.stderr}


def _ok(proc: subprocess.CompletedProcess[str]) -> None:
    assert proc.returncode == 0, proc.stdout + proc.stderr


def _release_with_extra_skill(base: Path, version: str) -> tuple[Path, str]:
    src = base / f"src-{version}"
    shutil.copytree(FAKE_CONSUMER_ROOT, src)
    skill = src / "skills" / EXTRA_SKILL / "SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_bytes(f"---\nname: {EXTRA_SKILL}\ndescription: \"Added in {version}.\"\n---\nframework\n".encode("utf-8"))
    return build_fake_consumer_zip(base / version, version, source=src)


def _at_r2_with_r1_slot(tmp_path: Path) -> Path:
    r1_zip, r1_sha = build_fake_consumer_zip(tmp_path / "r1", R1_VERSION)
    r2_zip, r2_sha = build_fake_consumer_zip(tmp_path / "r2", R2_VERSION)
    project = tmp_path / "consumer"
    project.mkdir()
    _ok(run_cli("init", "--project", project, "--agents", "claude", "--artifact", r1_zip, "--sha256", r1_sha,
                "--apply", "--json"))
    _ok(run_cli("update", "--project", project, "--to", R2_VERSION, "--artifact", r2_zip, "--sha256", r2_sha,
                "--apply", "--json"))
    return project


def _slots(project: Path) -> list[str]:
    backups = project / BACKUPS_REL
    return sorted(p.name for p in backups.iterdir()) if backups.is_dir() else []


@pytest.mark.skipif(not POSIX_NON_ROOT, reason="read-only directory needs POSIX permissions and a non-root user")
def test_LC_07_three_failed_updates_keep_the_alpha1_slot_and_rollback_succeeds(tmp_path: Path) -> None:
    marker = finding_marker("LC-07")
    project = _at_r2_with_r1_slot(tmp_path)
    r3_zip, r3_sha = _release_with_extra_skill(tmp_path / "r3", R3_VERSION)
    slots_before = _slots(project)
    assert len(slots_before) == 1 and slots_before[0].endswith(R1_VERSION), slots_before  # fixture
    read_only = project / EXTRA_SKILL_DIR_REL
    read_only.mkdir(parents=True)
    read_only.chmod(READ_ONLY_DIR_MODE)
    try:
        for run in range(FAILED_UPDATE_RUNS):
            up = run_cli("update", "--project", project, "--to", R3_VERSION, "--artifact", r3_zip, "--sha256", r3_sha,
                         "--apply", "--json")
            assert up.returncode != 0, f"fixture: update {run + 1} did not fail: {up.stdout}"
            assert _slots(project) == slots_before, f"{marker} update {run + 1} changed the slots: {_slots(project)}"
        rb = run_cli("rollback", "--project", project, "--to", R1_VERSION, "--apply", "--json")
        version = json.loads((project / LOCK_REL).read_text(encoding="utf-8")).get("runtimeVersion")
        status = run_cli("status", "--project", project, "--json")
        observed = (rb.returncode, version, status.returncode)
        assert observed == (0, R1_VERSION, 0), f"{marker} {observed} {_envelope(rb)} {_envelope(status)}"
    finally:
        read_only.chmod(stat.S_IRWXU)


@pytest.mark.parametrize("to", ["alpha.1", "4.0"])
def test_LC_15_rollback_to_a_partial_version_is_invalid_semver(to: str, tmp_path: Path) -> None:
    marker = finding_marker("LC-15")
    project = _at_r2_with_r1_slot(tmp_path)
    proc = run_cli("rollback", "--project", project, "--to", to, "--dry-run", "--json")
    env = _envelope(proc)
    observed = (proc.returncode, env.get("status"), env.get("reasonCode"))
    assert observed == (2, "ERROR", "INVALID_SEMVER"), f"{marker} {observed} {env}"
