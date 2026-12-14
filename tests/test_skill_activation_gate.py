"""Story 8.3 AC 1, 2, 4 (FR-30, FR-56; AD-15, AD-16; SA-06, SA-09): Skill activation gating, pure checks.

A `description` must hold a sentence starting `Use when` and one starting `Do not use` (at most 1024 characters);
exactly the four `explicit-write` Skills carry the no-implicit-invocation flags (Claude Code frontmatter, Codex
`agents/openai.yaml`); the Host table says Gemini CLI and Antigravity have no such flag; a missing flag fails the
check naming the Skill, the Host and the flag.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

import pytest

from uxui_cli import hosts
from uxui_cli.kernel import InvalidError

ROOT = Path(__file__).resolve().parents[1]
GENERATOR = "tools/build_skills.py"
EXPLICIT_WRITE = {"uxui-setup", "uxui-migrate", "uxui-fix", "uxui-tokens"}
CLAUDE_FLAG_LINE = "\ndisable-model-invocation: true\n"
CODEX_POLICY = "agents/openai.yaml"


def _contract() -> dict[str, Any]:
    return copy.deepcopy(hosts.read_workflow_contract(ROOT))


def _skill_texts(contract: dict[str, Any]) -> dict[str, str]:
    return {rel.split("/")[0]: t for rel, t in hosts.render_skills(contract, GENERATOR).items()}


def _projection(contract: dict[str, Any], host_dirs: dict[str, str]) -> dict[str, str]:
    """A Projection built like `plan_host_projections`: every Skill file under each Host's Skill directory."""
    files = {**hosts.render_skills(contract, GENERATOR), **hosts.render_skill_policy_files(contract)}
    return {f"{base}/{rel}": text for base in sorted(set(host_dirs.values())) for rel, text in files.items()}


# --- AC 1: description gate ---------------------------------------------------------------------------

@pytest.mark.parametrize(("description", "missing"), [
    ("Build UI screens with tokens. Do not use for backend work.", "Use when"),
    ("Build UI screens with tokens. Use when the user asks for UI.", "Do not use"),
    ("Build UI screens; use when asked and do not use for APIs.", "Use when"),
])
def test_story_8_3_contract_check_names_the_skill_without_use_when_or_do_not_use(description: str, missing: str) -> None:
    contract = _contract()
    contract["skills"][4]["description"] = description
    errors = hosts.workflow_contract_errors(contract)
    name = contract["skills"][4]["name"]
    assert any(name in e and f"'{missing}'" in e for e in errors), errors
    with pytest.raises(InvalidError, match=name):
        hosts.parse_workflow_contract(json.dumps(contract))


def test_story_8_3_contract_check_fails_a_description_over_1024_characters_and_names_the_skill() -> None:
    contract = _contract()
    name = contract["skills"][2]["name"]
    contract["skills"][2]["description"] = "Use when a UI task needs it. Do not use for backend. " + "x" * 1024
    errors = hosts.workflow_contract_errors(contract)
    assert errors and all(name in e for e in errors), errors
    assert hosts.description_errors(name, contract["skills"][2]["description"]) == [
        f"{name}: description is {len(contract['skills'][2]['description'])} characters (limit 1024)"]


def test_story_8_3_skill_check_rejects_a_skill_md_description_without_the_two_sentences() -> None:
    contract = _contract()
    texts = _skill_texts(contract)
    entry = hosts.contract_skills(contract)["uxui-review"]
    texts["uxui-review"] = texts["uxui-review"].replace(entry["description"], "Review a UI diff for rule issues.")
    with pytest.raises(hosts.SkillCheckError, match="uxui-review: description lacks a sentence starting 'Use when'"):
        hosts.check_skills(texts, contract)


def test_story_8_3_every_contract_description_passes_the_gate_and_fits_the_budget() -> None:
    contract = _contract()
    for entry in contract["skills"]:
        assert hosts.description_errors(entry["name"], entry["description"]) == [], entry["name"]
    assert sum(len(s["description"]) for s in contract["skills"]) <= hosts.contract_description_budget(contract)


# --- AC 2: exactly the four explicit-write Skills carry both flags ---------------------------------------

def test_story_8_3_exactly_the_four_explicit_write_skills_carry_both_flags_in_the_generated_tree() -> None:
    contract = _contract()
    assert {s["name"] for s in contract["skills"] if s["mode"] == "explicit-write"} == EXPLICIT_WRITE
    for entry in contract["skills"]:
        skill_dir = ROOT / "skills" / entry["name"]
        flagged = entry["name"] in EXPLICIT_WRITE
        assert (CLAUDE_FLAG_LINE in (skill_dir / "SKILL.md").read_text(encoding="utf-8")) is flagged, entry["name"]
        assert (skill_dir / CODEX_POLICY).is_file() is flagged, entry["name"]
        assert (ROOT / "adapters/codex/skills" / entry["name"] / CODEX_POLICY).is_file() is flagged, entry["name"]
    policy = (ROOT / "skills/uxui-fix" / CODEX_POLICY).read_text(encoding="utf-8")
    assert policy == "policy:\n  allow_implicit_invocation: false\n"


def test_sa09_projection_for_claude_and_codex_carries_the_flags_of_explicit_write_skills() -> None:
    planned = hosts.plan_host_projections(["claude", "codex"], ROOT)
    for name in EXPLICIT_WRITE:
        assert CLAUDE_FLAG_LINE.encode() in planned[f".claude/skills/{name}/SKILL.md"], name
        assert f".agents/skills/{name}/{CODEX_POLICY}" in planned, name
    assert not any(rel.endswith(CODEX_POLICY) and "/uxui-review/" in rel for rel in planned)
    assert hosts.projection_flag_errors(ROOT, _contract()) == []


def test_story_8_3_host_table_marks_gemini_and_antigravity_without_a_flag_and_the_check_skips_them() -> None:
    assert hosts.HOST_IMPLICIT_INVOCATION_FLAGS == {
        "claude": "disable-model-invocation",
        "codex": "agents/openai.yaml policy.allow_implicit_invocation",
        "gemini": None,
        "antigravity": None,
    }
    assert set(hosts.HOST_IMPLICIT_INVOCATION_FLAGS) == set(hosts.HOST_SKILL_DIRS)
    contract = _contract()
    bare = {rel: text.replace(CLAUDE_FLAG_LINE, "\n") for rel, text in hosts.render_skills(contract, GENERATOR).items()}
    host_dirs = {"gemini": ".gemini/skills", "antigravity": ".agents/skills"}
    projection = {f"{base}/{rel}": text for base in host_dirs.values() for rel, text in bare.items()}
    assert hosts.invocation_flag_errors(projection, contract, host_dirs) == []


# --- AC 4: a missing flag names the Skill, the Host and the flag ----------------------------------------

def test_sa09_check_names_skill_host_and_flag_when_codex_policy_is_missing() -> None:
    contract = _contract()
    host_dirs = {"claude": ".claude/skills", "codex": ".agents/skills"}
    projection = _projection(contract, host_dirs)
    del projection[f".agents/skills/uxui-migrate/{CODEX_POLICY}"]
    assert hosts.invocation_flag_errors(projection, contract, host_dirs) == [
        "uxui-migrate: host codex lacks flag agents/openai.yaml policy.allow_implicit_invocation (mode explicit-write)"]


def test_sa09_check_names_skill_host_and_flag_when_claude_frontmatter_flag_is_missing() -> None:
    contract = _contract()
    host_dirs = {"claude": ".claude/skills", "codex": ".agents/skills"}
    projection = _projection(contract, host_dirs)
    rel = ".claude/skills/uxui-tokens/SKILL.md"
    projection[rel] = projection[rel].replace(CLAUDE_FLAG_LINE, "\n")
    assert hosts.invocation_flag_errors(projection, contract, host_dirs) == [
        "uxui-tokens: host claude lacks flag disable-model-invocation (mode explicit-write)"]


def test_sa09_check_rejects_a_flag_on_a_skill_whose_mode_is_not_explicit_write() -> None:
    contract = _contract()
    host_dirs = {"codex": ".agents/skills"}
    projection = _projection(contract, host_dirs)
    projection[f".agents/skills/uxui-review/{CODEX_POLICY}"] = "policy:\n  allow_implicit_invocation: false\n"
    assert hosts.invocation_flag_errors(projection, contract, host_dirs) == [
        "uxui-review: host codex carries flag agents/openai.yaml policy.allow_implicit_invocation but mode is read-only"]
    texts = _skill_texts(contract)
    texts["uxui-review"] = texts["uxui-review"].replace("\nmetadata:\n", "\ndisable-model-invocation: true\nmetadata:\n", 1)
    with pytest.raises(hosts.SkillCheckError, match="uxui-review: frontmatter disable-model-invocation"):
        hosts.check_skills(texts, contract)
