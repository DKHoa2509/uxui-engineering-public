"""Story 8.7 AC 1, 4 (FR-32; NFR-7; AD-15, AD-16; SA-14, SA-18): the Managed block body and the agent-facing text.

Post-fix tests (they import `uxui_cli`): the body has the CLI resolution order, a Skill table built from the Workflow
contract and the no-UI rule, plus the Token bridge sentence, for every combination of Hosts; the validator names
each missing part; `AGENTS.md` and `DESIGN.md` (shipped in the Runtime) are English without absolute paths, and their
Skill paths are the consumer repo's Projection folders.
"""
from __future__ import annotations

import ast
import subprocess
import sys
from itertools import combinations
from pathlib import Path

import pytest

from tests.generated.workspace import is_git_checkout
from uxui_cli import hosts
from uxui_cli.hosts import (NO_UI_SENTENCE, SECTION_CLI, SECTION_NO_UI, SECTION_SKILLS, SECTION_TOKEN_BRIDGE,
                            TOKEN_BRIDGE_SENTENCE)
from uxui_cli.release import CONSUMER_TOP_FILES

ROOT = Path(__file__).resolve().parents[1]
RUNTIME_TEXTS = ("AGENTS.md", "DESIGN.md")
PRE_STORY_COMMIT = "710ae84"
PROJECTION_DIRS = (".claude/skills/", ".agents/skills/")


def _contract() -> dict:
    return hosts.read_workflow_contract(ROOT)


def _body(host_list: list[str]) -> str:
    return hosts.managed_instruction_body("4.0.0-alpha.3", host_list, ["saas-erp-crm"], hosts.skill_catalog(_contract()))


def _combos() -> list[list[str]]:
    names = list(hosts.HOST_INSTRUCTION_READS)
    return [list(c) for n in range(1, len(names) + 1) for c in combinations(names, n)]


@pytest.mark.parametrize("host_list", _combos(), ids=lambda c: ",".join(c))
def test_story_8_7_body_has_three_sections_and_the_token_bridge_sentence(host_list: list[str]) -> None:
    body = _body(host_list)
    assert hosts.managed_body_errors(body) == []
    for step in hosts.CLI_RESOLUTION_ORDER:
        assert step.description in body
    rows = [ln for ln in body.split("\n") if ln.startswith("| `")]
    contract = _contract()
    assert [r.split("`")[1] for r in rows] == hosts.contract_skill_names(contract)
    for entry, row in zip(contract["skills"], rows):
        sentence = hosts.skill_catalog({"skills": [entry]})[0].use_when
        assert sentence and sentence in entry["description"] and row.endswith(f"| {sentence} |")
    assert NO_UI_SENTENCE in body and TOKEN_BRIDGE_SENTENCE in body
    assert "NO_NEW_ISSUES" in TOKEN_BRIDGE_SENTENCE and "never `PASS`" in TOKEN_BRIDGE_SENTENCE


@pytest.mark.parametrize("heading,expected", [
    (SECTION_CLI, "CLI resolution order"),
    (SECTION_SKILLS, "Skill table"),
    (SECTION_NO_UI, "no-UI rule"),
    (SECTION_TOKEN_BRIDGE, "Token bridge sentence"),
], ids=["cli-order", "skill-table", "no-ui-rule", "token-bridge"])
def test_story_8_7_sa14_validator_names_the_missing_part(heading: str, expected: str) -> None:
    lines = _body(["claude", "codex"]).split("\n")
    start = lines.index(heading)
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("### ")), len(lines))
    errors = hosts.managed_body_errors("\n".join(lines[:start] + lines[end:]))
    assert len(errors) == 1 and expected in errors[0], errors


def test_story_8_7_validator_refuses_a_bare_sentence_absolute_path_and_vietnamese() -> None:
    body = _body(["codex"])
    assert any("Token bridge" in e for e in hosts.managed_body_errors(body.replace(TOKEN_BRIDGE_SENTENCE, "Use tokens.")))
    assert any("absolute" in e for e in hosts.managed_body_errors(body + "\n- See /Users/someone/x.md"))
    assert any("Vietnamese" in e for e in hosts.managed_body_errors(body + "\n- Kiểm tra"))


def test_story_8_7_validate_skills_checks_the_body_for_every_host_combination() -> None:
    proc = subprocess.run([sys.executable, "tools/validate_skills.py"], cwd=ROOT,
                          capture_output=True, encoding="utf-8", timeout=120)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    text = (ROOT / "tools/validate_skills.py").read_text(encoding="utf-8")
    assert "contract_managed_body_errors" in text


def test_story_8_7_runtime_without_a_contract_still_gets_every_section(tmp_path: Path) -> None:
    assert hosts.read_runtime_skill_catalog(tmp_path) == ()
    body = hosts.managed_instruction_body("4.0.0-alpha.2", ["claude"], [], ())
    errors = hosts.managed_body_errors(body)
    assert errors == ["section '### Pick a Skill' with the Skill table is missing"]
    assert SECTION_SKILLS in body and "uxui skills list --json" in body


def test_story_8_7_hosts_never_holds_marker_text_or_reads_the_disk_for_the_cover() -> None:
    for p in sorted((ROOT / "uxui_cli/hosts").glob("*.py")):
        assert "uxui:managed" not in p.read_text(encoding="utf-8"), p
    tree = ast.parse((ROOT / "uxui_cli/hosts/instruction_cover.py").read_text(encoding="utf-8"))
    imported = {a.name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    imported |= {n.module.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module}
    assert not imported & {"os", "pathlib", "io", "shutil"}


@pytest.mark.parametrize("name", RUNTIME_TEXTS)
def test_story_8_7_sa18_runtime_texts_are_english_without_absolute_paths(name: str) -> None:
    assert name in CONSUMER_TOP_FILES
    for path in (ROOT / name, ROOT / "uxui_cli/_data/runtime" / name):
        text = path.read_text(encoding="utf-8")
        assert hosts.vietnamese_letters(text) == [], path
        assert "/Users/" not in text and "/home/" not in text and "C:\\" not in text, path


def test_story_8_7_sa18_agents_md_keeps_seven_sections_and_points_to_projection_folders() -> None:
    text = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    numbered = [ln for ln in text.split("\n") if ln[:2] in {f"{i}." for i in range(1, 10)}]
    assert [ln[:2] for ln in numbered] == [f"{i}." for i in range(1, 8)]
    assert all(d in numbered[1] for d in PROJECTION_DIRS) and "in `skills/`" not in text
    assert "`NO_NEW_ISSUES` (`TOKEN_BRIDGE_ACTIVE`), never `PASS`" in numbered[3]
    assert "`NO_NEW_ISSUES` and `PARTIAL` are not `PASS`" in numbered[5]


@pytest.mark.skipif(not is_git_checkout(), reason="needs a git checkout of the Framework")
@pytest.mark.history_parity
def test_story_8_7_sa18_the_scan_fails_on_the_checkout_before_the_story() -> None:
    old = subprocess.run(["git", "show", f"{PRE_STORY_COMMIT}:AGENTS.md"], cwd=ROOT, capture_output=True,
                         encoding="utf-8", timeout=60)
    assert old.returncode == 0, old.stderr
    assert hosts.vietnamese_letters(old.stdout), "the alpha.1 AGENTS.md is Vietnamese: the scan must fail there"
