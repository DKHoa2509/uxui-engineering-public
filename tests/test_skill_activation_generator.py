"""Story 8.3 AC 3, 4 (FR-30, FR-56; AD-15; SA-09): the activation flags follow `mode` in the Workflow contract.

On a scratch copy of the checkout: switching `uxui-review` to `explicit-write` makes the generators add both flags
(Claude Code frontmatter, Codex `agents/openai.yaml`) to its Skill and its Projection; switching back removes them
and restores the original bytes. The flags are declared nowhere but derived from `mode`. `tools/validate_skills.py`
fails naming the Skill, the Host and the flag when a flag is missing.
"""
from __future__ import annotations

import ast
import hashlib
import json
import subprocess
from pathlib import Path

import pytest

from tests.generated import copy_tracked, is_git_checkout, run_python
from uxui_cli import hosts

pytestmark = pytest.mark.skipif(not is_git_checkout(), reason="needs a git checkout of the Framework")
ROOT = Path(__file__).resolve().parents[1]
CONTRACT_REL = "workflows/workflow-contracts.json"
GENERATORS = ("tools/build_skills.py", "tools/build_adapters.py")
CLAUDE_FLAG_LINE = "\ndisable-model-invocation: true\n"
CODEX_POLICY = "agents/openai.yaml"
REVIEW_FLAG_FILES = ("skills/uxui-review/agents/openai.yaml", "adapters/codex/skills/uxui-review/agents/openai.yaml")
# Source trees that may name the flags: the Host table only (and the tests of this story).
FLAG_SEARCH_DIRS = ("uxui_cli", "tools", "workflows")
FLAG_OWNER = "uxui_cli/hosts/table.py"
FLAGS = ("disable-model-invocation", "allow_implicit_invocation")


@pytest.fixture()
def fw(tmp_path: Path) -> Path:
    return copy_tracked(tmp_path / "fw")


def _set_mode(root: Path, name: str, mode: str) -> None:
    contract = json.loads((root / CONTRACT_REL).read_text(encoding="utf-8"))
    [entry] = [s for s in contract["skills"] if s["name"] == name]
    entry["mode"] = mode
    (root / CONTRACT_REL).write_text(json.dumps(contract, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _generate(root: Path) -> None:
    for gen in GENERATORS:
        r = run_python(root, gen)
        assert r.returncode == 0, r.stdout + r.stderr


def _tree(root: Path) -> dict[str, str]:
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for top in ("skills", "adapters") for p in sorted((root / top).rglob("*")) if p.is_file()}


def _validate(root: Path) -> subprocess.CompletedProcess[str]:
    return run_python(root, "tools/validate_skills.py")


def test_sa09_review_switched_to_explicit_write_gets_both_flags_and_loses_them_when_switched_back(fw: Path) -> None:
    original = _tree(fw)
    _set_mode(fw, "uxui-review", "explicit-write")
    _generate(fw)
    review_md = (fw / "skills/uxui-review/SKILL.md").read_text(encoding="utf-8")
    assert CLAUDE_FLAG_LINE in review_md
    for rel in REVIEW_FLAG_FILES:
        assert (fw / rel).read_text(encoding="utf-8") == "policy:\n  allow_implicit_invocation: false\n", rel
    for host in ("claude", "codex", "gemini"):  # Story 8.9: Antigravity has no adapter
        assert CLAUDE_FLAG_LINE in (fw / f"adapters/{host}/skills/uxui-review/SKILL.md").read_text(encoding="utf-8")
    planned = hosts.plan_host_projections(["claude", "codex"], fw)
    assert CLAUDE_FLAG_LINE.encode() in planned[".claude/skills/uxui-review/SKILL.md"]
    assert f".agents/skills/uxui-review/{CODEX_POLICY}" in planned
    assert _validate(fw).returncode == 0

    _set_mode(fw, "uxui-review", "read-only")
    _generate(fw)
    assert CLAUDE_FLAG_LINE not in (fw / "skills/uxui-review/SKILL.md").read_text(encoding="utf-8")
    assert not any((fw / rel).exists() for rel in REVIEW_FLAG_FILES)
    assert not (fw / "skills/uxui-review/agents").exists()
    restored = hosts.plan_host_projections(["claude", "codex"], fw)
    assert not any("/uxui-review/" in rel and rel.endswith(CODEX_POLICY) for rel in restored)
    assert _tree(fw) == original


def _declares_flag(path: Path) -> bool:
    """True when a code string (not a docstring or comment) or a JSON file names a flag."""
    text = path.read_text(encoding="utf-8")
    if path.suffix == ".json":
        return any(flag in text for flag in FLAGS)
    tree = ast.parse(text)
    docstrings = {id(n.value) for n in ast.walk(tree) if isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant)}
    return any(isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in docstrings
               and any(flag in n.value for flag in FLAGS) for n in ast.walk(tree))


def test_sa09_flags_are_declared_nowhere_but_derived_from_mode() -> None:
    schema_skill = hosts.workflow_contract_schema()["$defs"]["skill"]
    assert schema_skill["additionalProperties"] is False
    assert not {k for k in schema_skill["properties"] if "invocation" in k.lower() or "implicit" in k.lower()}
    hits = sorted(p.relative_to(ROOT).as_posix() for d in FLAG_SEARCH_DIRS for p in (ROOT / d).rglob("*")
                  if p.is_file() and p.suffix in (".py", ".json") and _declares_flag(p))
    assert hits == [FLAG_OWNER]


def test_sa09_validate_skills_fails_naming_skill_host_and_flag_when_a_flag_is_missing(fw: Path) -> None:
    assert _validate(fw).returncode == 0
    (fw / "skills/uxui-setup" / CODEX_POLICY).unlink()
    r = _validate(fw)
    assert r.returncode == 1, r.stdout + r.stderr
    error = json.loads(r.stdout)["error"]
    assert "uxui-setup: host codex lacks flag agents/openai.yaml policy.allow_implicit_invocation" in error


def test_sa09_validate_skills_fails_when_the_codex_adapter_copy_lacks_the_policy(fw: Path) -> None:
    (fw / "adapters/codex/skills/uxui-fix" / CODEX_POLICY).unlink()
    r = _validate(fw)
    assert r.returncode == 1, r.stdout + r.stderr
    assert "uxui-fix: host codex lacks flag" in json.loads(r.stdout)["error"]
