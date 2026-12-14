"""LC-01 and LC-06 regressions (Story 2.4; FR-1; AD-6, AD-8): write commands never overwrite customer files.

`baseline-cli` proof: only `tests.ledger` helpers and alpha.1 commands and flags (`init`, `update` with
`--project`, `--agents`, `--artifact`, `--sha256`, `--to`, `--apply`, `--json`); Release artifacts are
fake alpha.1-format ZIPs from `tests/ledger/fake_release.py`. No `uxui_cli` import. On a1e18fb both
commands exit 0 and overwrite the customer bytes, so the marked assertion fails.
"""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

from tests.ledger.cli import run_cli
from tests.ledger.constants import finding_marker
from tests.ledger.fake_release import FAKE_CONSUMER_ROOT, build_fake_consumer_zip

R1_VERSION = "4.0.0-alpha.1"
R2_VERSION = "4.0.0-alpha.2"
NEW_SKILL = "uxui-new"
CUSTOMER_SKILL_REL = f".claude/skills/{NEW_SKILL}/SKILL.md"
CUSTOMER_SKILL = b"CUSTOMER OWNED SKILL\n"
MARKER_START = '<!-- uxui:managed:start id="uxui-core" -->'
MARKER_END = '<!-- uxui:managed:end id="uxui-core" -->'
# A `uxui-core` block the team wrote by hand: the Ownership manifest does not track it (audit LC-06).
TEAM_CLAUDE_MD = f"# Team\n\n{MARKER_START}\nTEAM RULE: never delete this\n{MARKER_END}\n\ntail\n".encode("utf-8")


def _release_with_new_skill(base: Path, version: str) -> tuple[Path, str]:
    """The fake consumer data tree plus Skill `uxui-new`, packed as `version`."""
    src = base / f"src-{version}"
    shutil.copytree(FAKE_CONSUMER_ROOT, src)
    skill = src / "skills" / NEW_SKILL / "SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_bytes(f"---\nname: {NEW_SKILL}\ndescription: \"Framework Skill added in {version}.\"\n---\nframework\n".encode("utf-8"))
    return build_fake_consumer_zip(base / version, version, source=src)


def _envelope(proc: subprocess.CompletedProcess[str]) -> dict[str, Any]:
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError:
        return {"stdout": proc.stdout, "stderr": proc.stderr}


def test_LC_01_update_refuses_to_overwrite_a_customer_skill(tmp_path: Path) -> None:
    marker = finding_marker("LC-01")
    r1_zip, r1_sha = build_fake_consumer_zip(tmp_path / "r1", R1_VERSION)
    r2_zip, r2_sha = _release_with_new_skill(tmp_path, R2_VERSION)
    project = tmp_path / "consumer"
    project.mkdir()
    init = run_cli("init", "--project", project, "--agents", "claude", "--artifact", r1_zip, "--sha256", r1_sha,
                   "--apply", "--json")
    assert init.returncode == 0, init.stdout + init.stderr
    customer = project / CUSTOMER_SKILL_REL
    customer.parent.mkdir(parents=True)
    customer.write_bytes(CUSTOMER_SKILL)

    update = run_cli("update", "--project", project, "--to", R2_VERSION, "--artifact", r2_zip, "--sha256", r2_sha,
                     "--apply", "--json")
    env = _envelope(update)
    observed = (update.returncode, env.get("reasonCode"), CUSTOMER_SKILL_REL in str(env.get("error", "")),
                customer.read_bytes())
    assert observed == (4, "UNMANAGED_COLLISION", True, CUSTOMER_SKILL), f"{marker} {observed} {env}"


def test_LC_06_init_refuses_an_untracked_managed_block(tmp_path: Path) -> None:
    marker = finding_marker("LC-06")
    r1_zip, r1_sha = build_fake_consumer_zip(tmp_path / "r1", R1_VERSION)
    project = tmp_path / "consumer"
    project.mkdir()
    claude_md = project / "CLAUDE.md"
    claude_md.write_bytes(TEAM_CLAUDE_MD)

    init = run_cli("init", "--project", project, "--agents", "claude", "--artifact", r1_zip, "--sha256", r1_sha,
                   "--apply", "--json")
    env = _envelope(init)
    observed = (init.returncode, env.get("reasonCode"), claude_md.read_bytes())
    assert observed == (4, "UNMANAGED_COLLISION", TEAM_CLAUDE_MD), f"{marker} {observed} {env}"
