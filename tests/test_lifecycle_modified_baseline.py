"""LC-02 regression (Story 2.5; FR-2; AD-6, AD-8): `rollback` never overwrites a Modified managed file.

`baseline-cli` proof: only `tests.ledger` helpers and alpha.1 commands and flags (`init`, `update`,
`rollback` with `--project`, `--agents`, `--artifact`, `--sha256`, `--to`, `--apply`, `--json`); Release
artifacts are fake alpha.1-format ZIPs from `tests/ledger/fake_release.py`. No `uxui_cli` import. On
a1e18fb `rollback` exits 0 and restores the alpha.1 Skill over the edit, so the marked assertion fails.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

from tests.ledger.cli import run_cli
from tests.ledger.constants import finding_marker
from tests.ledger.fake_release import build_fake_consumer_zip

R1_VERSION = "4.0.0-alpha.1"
R2_VERSION = "4.0.0-alpha.2"
SKILL_REL = ".claude/skills/uxui-fixture/SKILL.md"
CUSTOMER_LINE = b"MY CUSTOM NOTE\n"


def _envelope(proc: subprocess.CompletedProcess[str]) -> dict[str, Any]:
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError:
        return {"stdout": proc.stdout, "stderr": proc.stderr}


def test_LC_02_rollback_refuses_to_overwrite_a_modified_managed_skill(tmp_path: Path) -> None:
    marker = finding_marker("LC-02")
    r1_zip, r1_sha = build_fake_consumer_zip(tmp_path / "r1", R1_VERSION)
    r2_zip, r2_sha = build_fake_consumer_zip(tmp_path / "r2", R2_VERSION)
    project = tmp_path / "consumer"
    project.mkdir()
    init = run_cli("init", "--project", project, "--agents", "claude", "--artifact", r1_zip, "--sha256", r1_sha,
                   "--apply", "--json")
    assert init.returncode == 0, init.stdout + init.stderr
    update = run_cli("update", "--project", project, "--to", R2_VERSION, "--artifact", r2_zip, "--sha256", r2_sha,
                     "--apply", "--json")
    assert update.returncode == 0, update.stdout + update.stderr
    skill = project / SKILL_REL
    edited = skill.read_bytes() + CUSTOMER_LINE
    skill.write_bytes(edited)

    rollback = run_cli("rollback", "--project", project, "--to", R1_VERSION, "--apply", "--json")
    env = _envelope(rollback)
    observed = (rollback.returncode, env.get("reasonCode"), env.get("modifiedManagedFiles"), skill.read_bytes())
    assert observed == (4, "MODIFIED_MANAGED_FILE", [SKILL_REL], edited), f"{marker} {observed} {env}"
