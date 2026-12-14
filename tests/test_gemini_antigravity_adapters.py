"""Story 8.9 AC 1-3 (FR-29; AD-15, AD-16; audit SA-15): the Gemini CLI adapter follows its spec; no Antigravity adapter.

AC 1: `adapters/gemini/gemini-extension.json` holds only keys of the Gemini CLI extension reference
(https://geminicli.com/docs/extensions/reference/). AC 2: one Gemini command per user-invocable Skill of the Workflow
contract. AC 3: `adapters/antigravity/` is gone from the generator and git; `init --agents antigravity --apply` still
writes `.agents/skills/` and the Managed block in `AGENTS.md`. Post-fix tests (they import `uxui_cli`).
"""
from __future__ import annotations

import copy
import json
import tomllib
from pathlib import Path

import pytest

from tests.generated import copy_tracked, git, is_git_checkout, run_python
from tests.ledger.cli import run_cli
from uxui_cli import hosts
from uxui_cli.release import ADAPTER_HOSTS

ROOT = Path(__file__).resolve().parents[1]
GEMINI = ROOT / "adapters" / "gemini"
COMMANDS = GEMINI / "commands" / "uxui"
# The key list of the Gemini CLI extension reference, as the story names it.
SPEC_KEYS = ("name", "version", "description", "migratedTo", "mcpServers", "contextFileName", "excludeTools", "plan",
             "settings", "themes")
ALPHA1_KEYS = ("skills", "commands", "runtimeApiRange")
GENERATOR = "tools/build_adapters.py"
START_MARKER = '<!-- uxui:managed:start id="uxui-core" -->'
needs_git = pytest.mark.skipif(not is_git_checkout(), reason="needs a git checkout of the Framework")


def _contract() -> dict:
    return hosts.read_workflow_contract(ROOT)


def _canonical() -> dict[str, str]:
    return hosts.read_canonical_skills(ROOT / "skills")


def _short(name: str) -> str:
    return name.removeprefix("uxui-")


def test_story_8_9_gemini_manifest_has_only_keys_of_the_extension_reference() -> None:
    manifest = json.loads((GEMINI / "gemini-extension.json").read_text(encoding="utf-8"))
    assert tuple(hosts.GEMINI_MANIFEST_KEYS) == SPEC_KEYS
    assert set(manifest) <= set(SPEC_KEYS), sorted(set(manifest) - set(SPEC_KEYS))
    assert not set(ALPHA1_KEYS) & set(manifest)
    assert hosts.gemini_manifest_errors(manifest) == []
    compat = json.loads((GEMINI / "uxui-compat.json").read_text(encoding="utf-8"))
    assert compat["host"] == "gemini" and compat["runtimeApiRange"]


def test_story_8_9_manifest_check_names_each_alpha1_key_outside_the_reference() -> None:
    alpha1 = {"name": "uxui-engineering", "version": "4.0.0-alpha.1", "description": "x",
              "runtimeApiRange": ">=1.0.0 <2.0.0", "skills": "skills", "commands": "commands"}
    errors = hosts.gemini_manifest_errors(alpha1)
    assert len(errors) == len(ALPHA1_KEYS) and all(any(repr(k) in e for e in errors) for k in ALPHA1_KEYS), errors
    assert hosts.gemini_manifest_errors({"description": "x"}) == ["gemini-extension.json: missing 'name'",
                                                                    "gemini-extension.json: missing 'version'"]


def test_story_8_9_one_gemini_command_per_user_invocable_skill() -> None:
    invocable = [s["name"] for s in _contract()["skills"] if s["userInvocable"] is True]
    files = sorted(p.name for p in COMMANDS.iterdir())
    assert files == sorted(f"{_short(n)}.toml" for n in invocable)
    assert len(files) == len(invocable) == len(hosts.user_invocable_skills(_contract()))
    for name in invocable:
        doc = tomllib.loads((COMMANDS / f"{_short(name)}.toml").read_text(encoding="utf-8"))
        assert set(doc) <= {"prompt", "description"} and f"`{name}`" in doc["prompt"] and "{{args}}" in doc["prompt"]
    commands = {p.name: p.read_text(encoding="utf-8") for p in COMMANDS.iterdir()}
    assert hosts.gemini_command_errors(commands, _contract()) == []


def test_story_8_9_generator_writes_no_command_for_a_skill_the_user_cannot_call() -> None:
    contract = copy.deepcopy(_contract())
    [entry] = [s for s in contract["skills"] if s["name"] == "uxui-help"]
    entry["userInvocable"] = False
    build = hosts.build_adapter_files(_canonical(), contract, generator=GENERATOR)
    commands = sorted(rel for rel in build.files if rel.startswith("gemini/commands/uxui/"))
    assert "gemini/commands/uxui/help.toml" not in commands
    assert len(commands) == len(hosts.user_invocable_skills(contract)) == len(contract["skills"]) - 1
    assert "gemini/commands/uxui" in build.replaced_dirs


def test_story_8_9_command_check_names_missing_extra_and_invalid_files() -> None:
    contract = _contract()
    good = {f"{_short(n)}.toml": 'prompt = "p {{args}}"\n' for n in hosts.user_invocable_skills(contract)}
    files = dict(good)
    del files["audit.toml"]
    files["zombie.toml"] = 'prompt = "p"\n'
    files["help.toml"] = 'description = "no prompt"\nmodel = "x"\n'
    files["ai.toml"] = "prompt = \n"
    errors = hosts.gemini_command_errors(files, contract)
    assert any("uxui-audit" in e and "audit.toml" in e for e in errors), errors
    assert any("zombie.toml" in e for e in errors) and any("not valid TOML" in e and "ai.toml" in e for e in errors)
    assert any("help.toml: missing 'prompt'" in e for e in errors) and any("'model'" in e for e in errors)
    assert hosts.gemini_command_errors(good, contract) == []


@needs_git
def test_story_8_9_antigravity_adapter_is_gone_from_the_generator_and_git() -> None:
    build = hosts.build_adapter_files(_canonical(), _contract(), generator=GENERATOR)
    assert not [rel for rel in build.files if rel.startswith("antigravity/")]
    assert "antigravity" in build.replaced_dirs and "antigravity" not in build.summary["adapters"]
    assert git(ROOT, "ls-files", "adapters/antigravity").stdout == ""
    catalog = json.loads((ROOT / "tools" / "generated-files.json").read_text(encoding="utf-8"))
    assert not [rel for rel in catalog["files"] if rel.startswith("adapters/antigravity/")]
    assert "antigravity" not in ADAPTER_HOSTS and "antigravity" not in hosts.ADAPTER_HOST_SKILL_DIRS


@needs_git
def test_story_8_9_build_adapters_deletes_an_existing_antigravity_folder(tmp_path: Path) -> None:
    fw = copy_tracked(tmp_path / "fw")
    stale = fw / "adapters" / "antigravity" / "skills" / "uxui-help"
    stale.mkdir(parents=True)
    (stale / "SKILL.md").write_text("---\nname: uxui-help\n---\n", encoding="utf-8")
    (fw / "adapters" / "antigravity" / "manifest.json").write_text("{}\n", encoding="utf-8")
    r = run_python(fw, GENERATOR)
    assert r.returncode == 0, r.stdout + r.stderr
    assert not (fw / "adapters" / "antigravity").exists()


def test_story_8_9_init_antigravity_still_writes_agents_skills_and_the_managed_block(tmp_path: Path) -> None:
    project = tmp_path / "consumer"
    project.mkdir()
    proc = run_cli("init", "--project", project, "--agents", "antigravity", "--apply", "--json")
    assert proc.returncode == 0, proc.stdout[-800:] + proc.stderr[-800:]
    skills = project / ".agents" / "skills"
    assert sorted(p.name for p in skills.iterdir() if (p / "SKILL.md").is_file()) == sorted(
        hosts.contract_skill_names(_contract()))
    assert START_MARKER in (project / "AGENTS.md").read_text(encoding="utf-8")
    assert not (project / ".gemini").exists() and not (project / "adapters").exists()
