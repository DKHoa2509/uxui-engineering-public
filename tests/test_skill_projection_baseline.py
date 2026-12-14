"""SA-13 regressions (Story 8.4; FR-31; AD-16): a Host sees each Skill once, and `doctor` says when it does not.

`baseline-cli` proof: only `tests.ledger` helpers and alpha.1 commands and flags (`init`, `doctor` with `--project`,
`--agents`, `--artifact`, `--sha256`, `--apply`, `--json`); the Release is a fake alpha.1-format ZIP. No `uxui_cli`
import. On a1e18fb: `init --agents codex,gemini,antigravity` also projects into `.gemini/skills/`, which Gemini CLI
reads besides `.agents/skills/`; `doctor` on a repo holding the same Skill in both reports no duplicate; `doctor`
never reads a user-level Claude Code plugin (Story 8.11, temporary `HOME`). Each marked assertion fails there.
"""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

from tests.ledger.cli import run_cli
from tests.ledger.constants import finding_marker
from tests.ledger.fake_release import build_fake_consumer_zip

VERSION = "4.0.0-alpha.1"
AGENTS_DIR = ".agents/skills"
GEMINI_DIR = ".gemini/skills"
FIXTURE_SKILL = "uxui-fixture"


def _envelope(proc: subprocess.CompletedProcess[str]) -> dict[str, Any]:
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError:
        return {"stdout": proc.stdout, "stderr": proc.stderr}


def _init(tmp_path: Path, agents: str) -> Path:
    project = tmp_path / "consumer"
    project.mkdir()
    zip_path, sha = build_fake_consumer_zip(tmp_path / "release", VERSION)
    proc = run_cli("init", "--project", project, "--agents", agents, "--artifact", zip_path, "--sha256", sha,
                   "--apply", "--json")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    return project


def test_sa13_init_for_codex_gemini_antigravity_creates_only_the_shared_agents_folder(tmp_path: Path) -> None:
    project = _init(tmp_path, "codex,gemini,antigravity")
    assert (project / AGENTS_DIR / FIXTURE_SKILL / "SKILL.md").is_file()
    assert not (project / GEMINI_DIR).exists(), \
        f"{finding_marker('SA-13')} Gemini CLI reads {AGENTS_DIR} already, yet {GEMINI_DIR} was created"


def test_sa13_doctor_reports_a_skill_one_host_reads_from_two_folders(tmp_path: Path) -> None:
    project = _init(tmp_path, "codex,gemini")
    if not (project / GEMINI_DIR / FIXTURE_SKILL).exists():  # the current CLI leaves it out: put a copy there
        shutil.copytree(project / AGENTS_DIR / FIXTURE_SKILL, project / GEMINI_DIR / FIXTURE_SKILL)
    env = _envelope(run_cli("doctor", "--project", project, "--json"))
    hits = [f for f in env.get("findings", []) if f.get("code") == "DUPLICATE_SKILL_SOURCE"
            and GEMINI_DIR in f.get("message", "") and AGENTS_DIR in f.get("message", "")]
    assert hits, f"{finding_marker('SA-13')} doctor reported no duplicate for {GEMINI_DIR} + {AGENTS_DIR}: {env}"
    assert hits[0].get("host") == "gemini" and hits[0].get("directories") == [AGENTS_DIR, GEMINI_DIR], hits


def test_sa13_doctor_reports_a_skill_also_in_an_enabled_user_level_claude_plugin(tmp_path: Path) -> None:
    """Story 8.11: a temporary HOME holds an enabled Claude Code plugin (recorded in `installed_plugins.json`, scope
    `user`) with the projected Skill; `doctor` names the Host and both folders. alpha.1 never reads HOME."""
    project = _init(tmp_path, "claude")
    home = tmp_path / "home"
    claude = home / ".claude"
    install = claude / "plugins/cache/fixture-market/uxui/1.0.0"
    shutil.copytree(project / ".claude/skills" / FIXTURE_SKILL, install / "skills" / FIXTURE_SKILL)
    plugin_id = "uxui@fixture-market"
    (claude / "plugins/installed_plugins.json").write_text(json.dumps(
        {"version": 2, "plugins": {plugin_id: [{"scope": "user", "installPath": str(install), "version": "1.0.0"}]}}),
        encoding="utf-8")
    (claude / "settings.json").write_text(json.dumps({"enabledPlugins": {plugin_id: True}}), encoding="utf-8")
    env = _envelope(run_cli("doctor", "--project", project, "--json",
                            env={"HOME": str(home), "USERPROFILE": str(home), "CLAUDE_CONFIG_DIR": str(claude)}))
    plugin_skills = str(install / "skills")
    hits = [f for f in env.get("findings", []) if f.get("code") == "DUPLICATE_SKILL_SOURCE"
            and plugin_skills in f.get("message", "")]
    assert hits, f"{finding_marker('SA-13')} doctor reported no duplicate with the user-level plugin: {env}"
    assert hits[0].get("host") == "claude" and hits[0].get("directories") == [".claude/skills", plugin_skills], hits
