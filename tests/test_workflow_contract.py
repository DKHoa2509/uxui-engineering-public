"""Story 8.2 AC 1-2 (FR-56, FR-33; AD-15, AD-22; SA-10): the Workflow contract is the only source of the Skill
catalog, has schema version 2 and a JSON Schema owned by `hosts`; the generated SKILL.md files mirror it.

Generator runs on a scratch copy (exit 2 on an invalid contract) are here too; tree-level runs (mode change,
stale Skills, drift) are in `tests/test_skill_generator_contract.py`.
"""
from __future__ import annotations

import ast
import json
from pathlib import Path

import pytest
import yaml

from tests.generated import copy_tracked, is_git_checkout, run_python
from uxui_cli import hosts
from uxui_cli.kernel import InvalidError, Level, ReasonCode, Status

ROOT = Path(__file__).resolve().parents[1]
CONTRACT_REL = "workflows/workflow-contracts.json"
SKILL_FIELDS = {"name", "release", "mode", "defaultTaskHint", "defaultProfile", "description", "userInvocable"}
# Keys of a Skill's mode, release and default Task hint (alpha.1 `task` included): Story 8.2 allows them only in the
# Workflow contract. `description` also moved out of `SKILL_SPECS`; MCP prompts keep their own prompt descriptions.
CATALOG_KEYS = {"release", "mode", "defaultTaskHint", "task"}
ADAPTER_HOSTS = ("claude", "codex", "gemini")  # Story 8.9: no Antigravity adapter
needs_git = pytest.mark.skipif(not is_git_checkout(), reason="needs a git checkout of the Framework")


def _contract() -> dict:
    return json.loads((ROOT / CONTRACT_REL).read_text(encoding="utf-8"))


def _frontmatter(text: str) -> dict:
    end = text.index("\n---\n", 4)
    return yaml.safe_load(text[4:end])


# --- AC 1: schema version, JSON Schema, Reason code -----------------------------------------------------------

def test_story_8_2_real_contract_has_schema_version_2_and_every_skill_field() -> None:
    raw = _contract()
    assert hosts.workflow_contract_errors(raw) == []
    contract = hosts.read_workflow_contract(ROOT)
    assert contract["schemaVersion"] == 2
    assert contract["descriptionBudget"] == 6000 == hosts.contract_description_budget(contract)
    assert hosts.contract_description_budget({k: v for k, v in contract.items() if k != "descriptionBudget"}) == 6000
    assert len(contract["skills"]) == 18
    for entry in contract["skills"]:
        assert set(entry) == SKILL_FIELDS, entry["name"]
        assert isinstance(entry["userInvocable"], bool)
        assert "task" not in entry
        # alpha.1 `task` became `defaultTaskHint` with the same value (the Skill name without `uxui-`).
        assert entry["defaultTaskHint"] == entry["name"].removeprefix("uxui-")


def test_story_8_2_schema_is_owned_by_hosts_and_shipped_with_the_package() -> None:
    schema = hosts.workflow_contract_schema()
    assert schema["properties"]["schemaVersion"] == {"const": 2}
    assert schema["$defs"]["skill"]["properties"]["mode"] == {"enum": ["read-only", "write", "explicit-write"]}
    assert (ROOT / "uxui_cli/hosts/workflow-contract.schema.json").is_file()
    assert '"uxui_cli.hosts" = ["*.schema.json"]' in (ROOT / "pyproject.toml").read_text(encoding="utf-8")


@pytest.mark.parametrize(
    ("mutate", "fragment"),
    [
        (lambda c: c["skills"][5].__setitem__("mode", "admin"), "skills/5/mode"),
        (lambda c: c.__setitem__("schemaVersion", 1), "schemaVersion"),
        (lambda c: c["skills"][0].__setitem__("task", "setup"), "skills/0"),
        (lambda c: c["skills"][1].pop("userInvocable"), "userInvocable"),
        (lambda c: c["skills"][2].__setitem__("userInvocable", "yes"), "skills/2/userInvocable"),
        (lambda c: c["skills"].append(dict(c["skills"][0])), "uxui-setup is declared more than once"),
    ],
)
def test_story_8_2_contract_off_schema_raises_workflow_contract_invalid(mutate, fragment: str) -> None:
    bad = _contract()
    mutate(bad)
    with pytest.raises(InvalidError) as exc:
        hosts.parse_workflow_contract(json.dumps(bad))
    assert exc.value.reason_code == "WORKFLOW_CONTRACT_INVALID"
    assert exc.value.exit_code == 2
    assert fragment in str(exc.value)


def test_story_8_2_reason_code_is_a_run_code_error_exit_2() -> None:
    rc = ReasonCode.WORKFLOW_CONTRACT_INVALID
    assert (rc.code, rc.level, rc.status, rc.exit_code) == ("WORKFLOW_CONTRACT_INVALID", Level.RUN, Status.ERROR, 2)


@needs_git
@pytest.mark.parametrize("generator", ["tools/build_skills.py", "tools/build_adapters.py"])
def test_story_8_2_generator_stops_on_an_invalid_contract_with_exit_2(generator: str, tmp_path: Path) -> None:
    root = copy_tracked(tmp_path / "fw")
    bad = _contract()
    bad["skills"][0]["mode"] = "sometimes"
    (root / CONTRACT_REL).write_text(json.dumps(bad, indent=2), encoding="utf-8")
    before = {p: p.read_bytes() for p in sorted((root / "skills").rglob("*")) + sorted((root / "adapters").rglob("*"))
              if p.is_file()}
    r = run_python(root, generator)
    assert r.returncode == 2, r.stdout + r.stderr
    out = json.loads(r.stdout)
    assert (out["status"], out["reasonCode"], out["paths"]) == ("ERROR", "WORKFLOW_CONTRACT_INVALID", [CONTRACT_REL])
    assert "skills/0/mode" in out["error"]
    after = {p: p.read_bytes() for p in before if p.is_file()}
    assert after == before


# --- AC 2: no catalog data outside the contract; metadata mirrors it -----------------------------------------

def _catalog_dicts(path: Path) -> list[str]:
    """Dict literals of `path` that name a `uxui-*` Skill and also hold a catalog key."""
    found = []
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if not isinstance(node, ast.Dict):
            continue
        keys = {k.value for k in node.keys if isinstance(k, ast.Constant) and isinstance(k.value, str)}
        names_skill = any(isinstance(v, ast.Constant) and isinstance(v.value, str) and v.value.startswith("uxui-")
                          for v in node.values)
        if names_skill and keys & CATALOG_KEYS:
            found.append(f"{path.name}:{node.lineno} {sorted(keys & CATALOG_KEYS)}")
    return found


def test_sa10_no_mode_release_or_task_hint_declared_outside_the_contract() -> None:
    sources = sorted((ROOT / "tools").glob("*.py")) + sorted(p for p in (ROOT / "uxui_cli").rglob("*.py")
                                                              if "_data" not in p.parts)
    assert [hit for p in sources for hit in _catalog_dicts(p)] == []
    for spec in hosts.SKILL_SPECS:
        assert not set(spec) & (CATALOG_KEYS | {"description"}), spec["name"]


def test_sa10_detector_catches_a_spec_that_declares_mode(tmp_path: Path) -> None:
    probe = tmp_path / "probe.py"
    probe.write_text('SPECS = [{"name": "uxui-x", "mode": "write", "steps": []}]\n', encoding="utf-8")
    assert _catalog_dicts(probe) == ["probe.py:1 ['mode']"]


def test_sa10_skill_metadata_matches_the_contract_entry_field_by_field() -> None:
    contract = hosts.read_workflow_contract(ROOT)
    for name, entry in hosts.contract_skills(contract).items():
        paths = [ROOT / "skills" / name / "SKILL.md"] + [ROOT / "adapters" / h / "skills" / name / "SKILL.md"
                                                         for h in ADAPTER_HOSTS]
        for path in paths:
            fm = _frontmatter(path.read_text(encoding="utf-8"))
            assert fm["name"] == name and fm["description"] == entry["description"], path
            for key in hosts.CONTRACT_METADATA_FIELDS:
                want = entry[key]
                want = ("true" if want else "false") if isinstance(want, bool) else want
                assert fm["metadata"][key] == want, (path, key)


def test_sa10_skill_check_rejects_metadata_that_differs_from_the_contract() -> None:
    contract = hosts.read_workflow_contract(ROOT)
    texts = {rel.split("/")[0]: t for rel, t in hosts.render_skills(contract, "tools/build_skills.py").items()}
    assert hosts.check_skills(texts, contract)["status"] == "PASS"
    texts["uxui-review"] = texts["uxui-review"].replace('mode: "read-only"', 'mode: "write"', 1)
    with pytest.raises(hosts.SkillCheckError, match="uxui-review: metadata mode 'write' != Workflow contract 'read-only'"):
        hosts.check_skills(texts, contract)


def test_story_8_2_skill_body_uses_the_contract_task_hint_and_state_path() -> None:
    contract = hosts.read_workflow_contract(ROOT)
    entry = dict(hosts.contract_skills(contract)["uxui-build"], defaultTaskHint="ui-build")
    spec = next(s for s in hosts.SKILL_SPECS if s["name"] == "uxui-build")
    text = hosts.render_skill(entry, spec, "tools/build_skills.py", state_machine=contract["stateMachine"])
    assert "`uxui context --task ui-build --json`" in text
    assert " -> ".join(contract["stateMachine"]["mutationPath"]) in text


def test_story_8_2_render_skills_requires_the_same_skills_in_contract_and_specs() -> None:
    contract = hosts.read_workflow_contract(ROOT)
    contract["skills"] = contract["skills"][:-1]
    with pytest.raises(InvalidError, match="body specs not in the contract \\['uxui-migrate'\\]") as exc:
        hosts.render_skills(contract, "tools/build_skills.py")
    assert exc.value.reason_code == "WORKFLOW_CONTRACT_INVALID"
