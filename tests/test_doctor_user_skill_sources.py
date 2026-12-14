"""Story 8.11 AC 2-5 (FR-31; AD-16, AD-23; SA-13): `doctor` reports a Framework Skill an installed Host reads both in
the project and in a user-level plugin or Skill folder.

Post-fix tests (they import `uxui_cli`). Every test runs under the empty temporary `HOME` / `CLAUDE_CONFIG_DIR` the
autouse fixture of `conftest.py` sets (`tests/home_guard.py`); fixtures go into that folder only, never into the
user's real profile. `doctor` must change no byte of the project or of `HOME` (NFR-3).
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
from pathlib import Path
from typing import Any

import pytest

from tests.conftest import _make_sample_web_repo
from uxui_cli import mcp
from uxui_cli.main import main

CODE = "DUPLICATE_SKILL_SOURCE"
PLUGIN_ID = "uxui@uxui-engineering"
BUILD, VERIFY = "uxui-build", "uxui-verify"


def _home() -> Path:
    return Path(os.environ["HOME"])


def _claude_dir() -> Path:
    return Path(os.environ["CLAUDE_CONFIG_DIR"])


def _tree_digest(root: Path) -> str:
    """Digest of every path, file byte and symlink target under `root`."""
    h = hashlib.sha256()
    for p in sorted(root.rglob("*")):
        h.update(p.relative_to(root).as_posix().encode())
        if p.is_symlink():
            h.update(b"L" + os.readlink(p).encode())
        elif p.is_file():
            h.update(b"F" + p.read_bytes())
    return h.hexdigest()


def _init(tmp_path: Path, capsys: pytest.CaptureFixture[str], agents: str) -> Path:
    project = _make_sample_web_repo(tmp_path).resolve()
    assert main(["init", "--project", str(project), "--agents", agents, "--apply", "--json"]) == 0
    capsys.readouterr()
    return project


def _doctor(project: Path, capsys: pytest.CaptureFixture[str]) -> dict[str, Any]:
    """`uxui doctor --json`, asserting it changed no byte of the project or `HOME` (AC 5, NFR-3)."""
    before = (_tree_digest(project), _tree_digest(_home()))
    main(["doctor", "--project", str(project), "--json"])
    env = json.loads(capsys.readouterr().out)
    assert (_tree_digest(project), _tree_digest(_home())) == before, "doctor changed a byte (NFR-3)"
    return env


def _dupes(env: dict[str, Any]) -> list[dict[str, Any]]:
    return [f for f in env["findings"] if f["code"] == CODE]


def _skill(base: Path, name: str) -> None:
    (base / name).mkdir(parents=True, exist_ok=True)
    (base / name / "SKILL.md").write_text(f"---\nname: {name}\ndescription: fixture\n---\n", encoding="utf-8")


def _plugin(enabled: object = True, scope: str = "user", project_path: str | None = None,
            record: bool = True) -> Path:
    """A Claude Code plugin holding `uxui-build` under the temporary plugin cache, its install record and setting."""
    install = _claude_dir() / "plugins/cache/uxui-engineering/uxui/4.0.0"
    _skill(install / "skills", BUILD)
    if record:
        rec: dict[str, Any] = {"scope": scope, "installPath": str(install), "version": "4.0.0"}
        if project_path is not None:
            rec["projectPath"] = project_path
        (_claude_dir() / "plugins/installed_plugins.json").write_text(
            json.dumps({"version": 2, "plugins": {PLUGIN_ID: [rec]}}), encoding="utf-8")
    flags = {} if enabled is None else {PLUGIN_ID: enabled}  # None: the plugin is not named in `enabledPlugins`
    (_claude_dir() / "settings.json").write_text(json.dumps({"enabledPlugins": flags}), encoding="utf-8")
    return install / "skills"


def test_story_8_11_ac2_enabled_user_plugin_duplicate_names_skill_host_and_both_paths(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    project = _init(tmp_path, capsys, "claude")
    assert (project / ".claude/skills" / BUILD / "SKILL.md").is_file()
    plugin_skills = _plugin()
    env = _doctor(project, capsys)
    assert env["status"] == "ISSUES_FOUND"
    hits = _dupes(env)
    assert len(hits) == 1, hits
    assert hits[0]["host"] == "claude" and hits[0]["skills"] == [BUILD]
    assert hits[0]["directories"] == [".claude/skills", str(plugin_skills)]
    assert BUILD in hits[0]["message"] and "Claude Code" in hits[0]["message"]


@pytest.mark.parametrize("case", ["disabled", "not-recorded", "not-in-enabled", "other-project", "garbage-json",
                                  "missing-files"])
def test_story_8_11_ac2_plugin_not_loaded_here_gives_no_duplicate(
    case: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    project = _init(tmp_path, capsys, "claude")
    if case == "disabled":
        _plugin(enabled=False)
    elif case == "not-recorded":  # a folder under plugins/cache/ alone: never globbed
        _plugin(record=False)
    elif case == "not-in-enabled":
        _plugin(enabled=None)
    elif case == "other-project":
        _plugin(scope="project", project_path=str(tmp_path / "another-repo"))
    elif case == "garbage-json":
        _plugin()
        (_claude_dir() / "plugins/installed_plugins.json").write_text("{not json", encoding="utf-8")
    else:
        _plugin()
        shutil.rmtree(_claude_dir() / "plugins")
    env = _doctor(project, capsys)
    assert _dupes(env) == [], env["findings"]


def test_story_8_11_ac2_project_scope_plugin_counts_only_for_its_own_project(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    project = _init(tmp_path, capsys, "claude")
    plugin_skills = _plugin(scope="project", project_path=str(project))
    hits = _dupes(_doctor(project, capsys))
    assert [h["directories"] for h in hits] == [[".claude/skills", str(plugin_skills)]]


def test_story_8_11_ac2_personal_claude_skill_folder_is_a_user_source(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    project = _init(tmp_path, capsys, "claude")
    _skill(_claude_dir() / "skills", BUILD)
    hits = _dupes(_doctor(project, capsys))
    assert [(h["host"], h["directories"][1]) for h in hits] == [("claude", str(_claude_dir() / "skills"))]


def test_story_8_11_ac3_shared_user_agents_folder_gives_one_finding_per_host(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    project = _init(tmp_path, capsys, "codex,gemini,antigravity")
    assert (project / ".agents/skills" / VERIFY / "SKILL.md").is_file()
    user_dir = _home() / ".agents/skills"
    _skill(user_dir, VERIFY)
    hits = _dupes(_doctor(project, capsys))
    assert sorted(h["host"] for h in hits) == ["antigravity", "codex", "gemini"]
    assert all(h["directories"] == [".agents/skills", str(user_dir)] and h["skills"] == [VERIFY] for h in hits)


def test_story_8_11_ac4_empty_home_gives_no_duplicate_and_old_plugin_folder_scan_is_gone(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    project = _init(tmp_path, capsys, "claude,codex")
    assert list(_home().iterdir()) == []
    env = _doctor(project, capsys)
    assert _dupes(env) == [] and "duplicateSkillConflicts" not in env
    for old in (".claude-plugin/skills", ".codex-plugin/skills"):  # alpha.1 scanned these in the project
        shutil.copytree(project / ".claude/skills" / BUILD, project / old / BUILD)
    assert _dupes(_doctor(project, capsys)) == []
    source = (Path(__file__).resolve().parents[1] / "uxui_cli/context/doctor.py").read_text(encoding="utf-8")
    assert '".claude-plugin/skills"' not in source and '".codex-plugin/skills"' not in source


def test_story_8_11_cli_and_mcp_doctor_report_the_same_user_level_duplicate(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    project = _init(tmp_path, capsys, "claude")
    _plugin()
    cli_hits = _dupes(_doctor(project, capsys))
    payload, is_error = mcp.UxuiMcpServer(project)._call_tool("uxui_doctor", {})
    assert not is_error
    text = json.dumps(payload)
    assert cli_hits and all(json.dumps(h["directories"])[1:-1] in text for h in cli_hits), payload
