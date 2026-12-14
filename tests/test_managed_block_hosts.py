"""Story 8.7 AC 2, 3, 5 (FR-32; AD-8, AD-16; SA-14): the Managed block goes once into the smallest set of instruction
files, follows `CLAUDE.md`'s `@AGENTS.md` import, leaves user text alone, and `doctor` warns on an unavoidable
duplicate (`DUPLICATE_INSTRUCTION_SOURCE`). Post-fix tests: they import `uxui_cli` and read fields alpha.1 lacks.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import pytest

from tests.conftest import _make_sample_web_repo
from uxui_cli import hosts
from uxui_cli.kernel import Level, ReasonCode
from uxui_cli.main import main

START_MARKER = '<!-- uxui:managed:start id="uxui-core" -->'
INSTRUCTION_FILES = ("CLAUDE.md", "AGENTS.md", "GEMINI.md")
USER_CLAUDE = "# Team notes\n\nKeep this text.\n"


def _run(capsys: pytest.CaptureFixture[str], *argv: str) -> tuple[int, dict[str, Any]]:
    code = main([*argv, "--json"])
    return code, json.loads(capsys.readouterr().out)


def _with_block(project: Path) -> list[str]:
    return [f for f in INSTRUCTION_FILES
            if (project / f).is_file() and START_MARKER in (project / f).read_text(encoding="utf-8")]


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _tree(root: Path) -> dict[str, str]:
    return {p.relative_to(root).as_posix(): _sha(p) for p in sorted(root.rglob("*")) if p.is_file()}


@pytest.mark.parametrize("agents,expected", [
    ("antigravity", ["AGENTS.md"]),
    ("codex,antigravity", ["AGENTS.md"]),
    ("gemini,antigravity", ["GEMINI.md"]),
    ("claude,codex", ["CLAUDE.md", "AGENTS.md"]),
    ("codex,gemini,antigravity", ["AGENTS.md", "GEMINI.md"]),
])
def test_story_8_7_init_writes_the_block_into_the_smallest_set_of_instruction_files(
    agents: str, expected: list[str], tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    project = _make_sample_web_repo(tmp_path)
    code, plan = _run(capsys, "init", "--project", str(project), "--agents", agents, "--dry-run")
    assert code == 0, plan
    assert plan["instructionFiles"]["files"] == expected
    code, env = _run(capsys, "init", "--project", str(project), "--agents", agents, "--apply")
    assert code == 0, env
    assert _with_block(project) == expected
    reads = {h: set(hosts.HOST_INSTRUCTION_READS[h]) for h in agents.split(",")}
    twice = sorted(h for h, files in reads.items() if len(files & set(expected)) > 1)
    assert twice == (["antigravity"] if agents == "codex,gemini,antigravity" else [])


def test_story_8_7_unavoidable_duplicate_is_in_the_plan_and_doctor_warns(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    project = _make_sample_web_repo(tmp_path)
    args = ("init", "--project", str(project), "--agents", "codex,gemini,antigravity")
    code, plan = _run(capsys, *args, "--dry-run")
    assert code == 0, plan
    assert plan["instructionFiles"]["duplicates"] == [{"host": "antigravity", "files": ["AGENTS.md", "GEMINI.md"]}]
    assert _run(capsys, *args, "--apply")[0] == 0
    _, doc = _run(capsys, "doctor", "--project", str(project))
    hits = [f for f in doc["findings"] if f["code"] == "DUPLICATE_INSTRUCTION_SOURCE"]
    assert [(f["host"], f["files"]) for f in hits] == [("antigravity", ["AGENTS.md", "GEMINI.md"])]
    assert "Antigravity" in hits[0]["message"] and "AGENTS.md" in hits[0]["message"]


def test_story_8_7_no_duplicate_finding_when_each_host_reads_one_block(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    project = _make_sample_web_repo(tmp_path)
    assert _run(capsys, "init", "--project", str(project), "--agents", "claude,codex,antigravity", "--apply")[0] == 0
    _, doc = _run(capsys, "doctor", "--project", str(project))
    assert not [f for f in doc["findings"] if f["code"] == "DUPLICATE_INSTRUCTION_SOURCE"]


def test_story_8_7_duplicate_instruction_source_is_a_warning_level_reason_code() -> None:
    assert ReasonCode.DUPLICATE_INSTRUCTION_SOURCE.value == ("DUPLICATE_INSTRUCTION_SOURCE", Level.WARNING, None, None)


@pytest.mark.parametrize("agents", ["claude,codex", "claude"])
def test_story_8_7_claude_md_importing_agents_md_gets_no_block_of_its_own(
    agents: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    project = _make_sample_web_repo(tmp_path)
    (project / "CLAUDE.md").write_text("@AGENTS.md\n\n# Claude notes\n", encoding="utf-8")
    before = _sha(project / "CLAUDE.md")
    code, plan = _run(capsys, "init", "--project", str(project), "--agents", agents, "--dry-run")
    assert code == 0, plan
    cover = plan["instructionFiles"]
    assert cover["files"] == ["AGENTS.md"]
    assert cover["skipped"] == [{"path": "CLAUDE.md", "coveredBy": ["AGENTS.md"],
                                 "reason": "CLAUDE.md imports AGENTS.md, so it gets no Managed block of its own"}]
    code, env = _run(capsys, "init", "--project", str(project), "--agents", agents, "--apply")
    assert code == 0, env
    assert _with_block(project) == ["AGENTS.md"] and _sha(project / "CLAUDE.md") == before


def test_story_8_7_import_lines_are_parsed_by_a_pure_hosts_function() -> None:
    text = "```\n@GEMINI.md\n```\n@AGENTS.md\n@AGENTS.md\n@docs/x.md\n@CLAUDE.md\n"
    assert hosts.instruction_imports("CLAUDE.md", text) == ("AGENTS.md",)
    assert hosts.instruction_imports("AGENTS.md", "@GEMINI.md\n") == ()  # Codex follows no import lines
    cover = hosts.plan_instruction_cover(["claude"], links={"CLAUDE.md": "AGENTS.md"})
    assert cover.files == ("AGENTS.md",) and "symlink" in str(cover.skipped[0]["reason"])


def test_story_8_7_second_init_keeps_user_text_and_writes_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    project = _make_sample_web_repo(tmp_path)
    (project / "CLAUDE.md").write_text(USER_CLAUDE, encoding="utf-8")
    args = ("init", "--project", str(project), "--apply")
    assert _run(capsys, *args[:3], "--agents", "claude", "--apply")[0] == 0
    text = (project / "CLAUDE.md").read_text(encoding="utf-8")
    assert text.startswith(USER_CLAUDE) and START_MARKER in text
    first = _tree(project)
    code, env = _run(capsys, *args)  # Story 2.12: the config is now the source of Hosts
    assert code == 0, env
    assert _tree(project) == first
    assert env["planOperations"] == {"create": [], "delete": [], "replace": []}  # 0 bytes written
