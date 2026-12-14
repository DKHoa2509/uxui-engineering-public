"""Story 8.4 AC 1-3, 5 (FR-31; AD-6, AD-16; SA-13): `init` projects Skills into the smallest set of Host folders.

Post-fix tests (they import `uxui_cli` and read fields alpha.1 lacks): one shared `.agents/skills/` for Codex, Gemini
CLI and Antigravity; the plan states why `.gemini/skills` is skipped; a Host table forcing two folders makes the plan
list the pair and `doctor` report `DUPLICATE_SKILL_SOURCE` (a warning-level Reason code); Codex's policy file stays
out of `.claude/skills`; the Projection function is pure.
"""
from __future__ import annotations

import builtins
import json
from pathlib import Path
from typing import Any

import pytest

from tests.conftest import _make_sample_web_repo
from uxui_cli import hosts
from uxui_cli.kernel import Level, ReasonCode
from uxui_cli.main import main

ROOT = Path(__file__).resolve().parents[1]
MANIFEST_REL = ".uxui/managed-files.json"
AGENTS, CLAUDE, GEMINI = ".agents/skills", ".claude/skills", ".gemini/skills"
SKILL_DIRS = (AGENTS, CLAUDE, GEMINI)
CODEX_POLICY = "agents/openai.yaml"


def _run(capsys: pytest.CaptureFixture[str], *argv: str) -> tuple[int, dict[str, Any]]:
    code = main([*argv, "--json"])
    return code, json.loads(capsys.readouterr().out)


def _repo(tmp_path: Path) -> Path:
    return _make_sample_web_repo(tmp_path)


def _files_under(project: Path, rel_dir: str) -> set[str]:
    base = project / rel_dir
    return {p.relative_to(project).as_posix() for p in base.rglob("*") if p.is_file()} if base.is_dir() else set()


def _catalog() -> set[str]:
    return set(hosts.contract_skill_names(hosts.read_workflow_contract(ROOT)))


def test_story_8_4_init_codex_gemini_antigravity_creates_one_shared_skill_set(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    project = _repo(tmp_path)
    code, env = _run(capsys, "init", "--project", str(project), "--agents", "codex,gemini,antigravity", "--apply")
    assert code == 0, env
    assert not (project / GEMINI).exists() and not (project / CLAUDE).exists()
    assert {p.name for p in (project / AGENTS).iterdir()} == _catalog()
    projected = _files_under(project, AGENTS)
    manifest = json.loads((project / MANIFEST_REL).read_text(encoding="utf-8"))
    skill_entries = [rel for rel in manifest["files"] if rel.startswith(SKILL_DIRS)]
    assert sorted(skill_entries) == sorted(projected) and len(skill_entries) == len(set(skill_entries))
    assert env["skillProjection"]["directories"] == [AGENTS] and env["skillProjection"]["duplicates"] == []


def test_story_8_4_dry_run_for_gemini_plans_agents_only_and_says_why_gemini_folder_is_skipped(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    project = _repo(tmp_path)
    code, plan = _run(capsys, "init", "--project", str(project), "--agents", "gemini", "--dry-run")
    assert code == 0, plan
    planned_skills = {rel for rel in plan["plannedFiles"] if rel.startswith(SKILL_DIRS)}
    assert planned_skills and all(rel.startswith(AGENTS + "/") for rel in planned_skills)
    assert plan["skillProjection"]["skipped"] == [{
        "directory": GEMINI, "host": "gemini", "coveredBy": [AGENTS],
        "reason": f"Gemini CLI already reads {AGENTS}"}]
    assert not (project / ".uxui").exists()
    code, env = _run(capsys, "init", "--project", str(project), "--agents", "gemini", "--apply")
    assert code == 0, env
    on_disk = set().union(*(_files_under(project, d) for d in SKILL_DIRS))
    assert on_disk == planned_skills


def test_story_8_4_forced_two_folders_are_listed_in_the_plan_and_reported_by_doctor(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    # Fixture Host table: Gemini CLI reads `.agents/skills` and `.claude/skills`; Claude Code and Codex force both.
    monkeypatch.setitem(hosts.HOST_SKILL_READ_DIRS, "gemini", (AGENTS, CLAUDE))
    project = _repo(tmp_path)
    args = ("init", "--project", str(project), "--agents", "claude,codex,gemini")
    code, plan = _run(capsys, *args, "--dry-run")
    assert code == 0, plan
    assert plan["skillProjection"]["directories"] == [AGENTS, CLAUDE]
    assert plan["skillProjection"]["duplicates"] == [{"host": "gemini", "directories": [AGENTS, CLAUDE]}]
    assert _run(capsys, *args, "--apply")[0] == 0
    _, doc = _run(capsys, "doctor", "--project", str(project))
    hits = [f for f in doc["findings"] if f["code"] == "DUPLICATE_SKILL_SOURCE"]
    assert [(f["host"], f["directories"]) for f in hits] == [("gemini", [AGENTS, CLAUDE])]
    assert AGENTS in hits[0]["message"] and CLAUDE in hits[0]["message"] and "Gemini CLI" in hits[0]["message"]
    assert set(hits[0]["skills"]) == _catalog()


def test_story_8_4_duplicate_skill_source_is_a_warning_level_reason_code() -> None:
    assert ReasonCode.DUPLICATE_SKILL_SOURCE.value == ("DUPLICATE_SKILL_SOURCE", Level.WARNING, None, None)


def test_story_8_4_doctor_reports_nothing_for_a_plain_install(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    project = _repo(tmp_path)
    assert _run(capsys, "init", "--project", str(project), "--agents", "claude,codex,gemini,antigravity", "--apply")[0] == 0
    _, doc = _run(capsys, "doctor", "--project", str(project))
    assert not [f for f in doc["findings"] if f["code"] == "DUPLICATE_SKILL_SOURCE"]


def test_story_8_4_projection_is_pure_and_keeps_codex_policy_out_of_claude_folder(monkeypatch: pytest.MonkeyPatch) -> None:
    tree = {"skills/uxui-a/SKILL.md": b"a\n", f"skills/uxui-a/{CODEX_POLICY}": b"policy\n",
            "skills/uxui-a/__pycache__/x.pyc": b"\0", "MANIFEST.json": b"{}"}

    def no_disk(*args: object, **kwargs: object) -> None:
        raise AssertionError("the Projection function touched the disk")

    monkeypatch.setattr(builtins, "open", no_disk)
    monkeypatch.setattr(Path, "read_bytes", no_disk)
    monkeypatch.setattr(Path, "is_dir", no_disk)
    every = hosts.project_skills(tree, ["claude", "codex", "gemini", "antigravity"])
    assert every.files == {f"{CLAUDE}/uxui-a/SKILL.md": b"a\n", f"{AGENTS}/uxui-a/SKILL.md": b"a\n",
                           f"{AGENTS}/uxui-a/{CODEX_POLICY}": b"policy\n"}
    without_codex = hosts.project_skills(tree, ["claude", "gemini", "antigravity"])
    assert sorted(without_codex.files) == [f"{AGENTS}/uxui-a/SKILL.md", f"{CLAUDE}/uxui-a/SKILL.md"]
    assert hosts.project_skills({}, ["claude"]).files == {}  # no fallback to the Skills of the CLI install


def test_story_8_4_cover_is_the_smallest_set_and_prefers_each_hosts_first_folder() -> None:
    table = {"a": ("X",), "b": ("Y",), "c": ("X", "Y"), "d": ("Z", "X")}
    assert hosts.minimal_skill_dirs(["c"], table) == ("X",)
    assert hosts.minimal_skill_dirs(["a", "d"], table) == ("X",)
    cover = hosts.plan_skill_cover(["a", "b", "c"], table)
    assert cover.directories == ("X", "Y") and cover.report()["duplicates"] == [{"host": "c", "directories": ["X", "Y"]}]
    assert hosts.minimal_skill_dirs([], table) == () and hosts.minimal_skill_dirs(["unknown"], table) == ()
