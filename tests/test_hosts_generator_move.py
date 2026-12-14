"""Story 8.1: the Skill and Host adapter generators and the Skill check live in `hosts`; `tools/` keeps shells.

Covers FR-56; AD-1, AD-15, AD-16, AD-22. Byte parity with the pre-move code: `tests/test_hosts_generator_parity.py`.
"""
from __future__ import annotations

import ast
from pathlib import Path

import pytest

from tests.architecture import TEMP_EDGES, collect_edges
from uxui_cli import hosts

ROOT = Path(__file__).resolve().parents[1]
HOSTS_DIR = ROOT / "uxui_cli/hosts"
SHELLS = ("tools/build_skills.py", "tools/build_adapters.py", "tools/validate_skills.py")
NEW_BARREL_NAMES = frozenset({
    "parse_workflow_contract", "read_workflow_contract", "contract_skill_names",  # Workflow contract reader
    "render_skill", "render_skills",  # Skill content
    "build_adapter_files",  # Host adapter files
    "check_skills", "read_canonical_skills", "SkillCheckError",  # Skill check
})
MAX_LINES, MAX_CLAUDE_MD_LINES = 300, 150
HOST_NAMES = frozenset({"claude", "codex", "gemini", "antigravity"})
# AD-1: `hosts` imports only these packages (besides itself).
HOSTS_ALLOWED = frozenset({"kernel", "frameworkdata", "rules", "hosts"})
FORBIDDEN_FOR_CHECK = frozenset({"cli", "lifecycle"})
# Only module-level helpers a shell may define: the write loop and the CLI entry.
SHELL_FUNCS = frozenset({"main", "build_all", "validate_all"})


def _package(tgt: str) -> str:
    parts = tgt.split("/")
    return parts[1] if parts[0] == "uxui_cli" and len(parts) > 2 else parts[0]


@pytest.fixture(scope="module")
def edges():
    return collect_edges(ROOT)


def _catalog_names() -> tuple[set[str], set[str]]:
    names = set(hosts.contract_skill_names(hosts.read_workflow_contract(ROOT)))
    return names, {n.removeprefix("uxui-") for n in names}


# --- AC 1: barrel and size --------------------------------------------------------------------------

def test_story_8_1_barrel_exports_contract_reader_skill_content_adapter_and_check() -> None:
    assert NEW_BARREL_NAMES <= set(hosts.__all__)
    assert all(callable(getattr(hosts, n)) for n in NEW_BARREL_NAMES)


def test_story_8_1_hosts_claude_md_describes_new_functions_and_files_stay_small() -> None:
    doc = (HOSTS_DIR / "CLAUDE.md").read_text(encoding="utf-8")
    assert len(doc.splitlines()) <= MAX_CLAUDE_MD_LINES
    for name in NEW_BARREL_NAMES - {"SkillCheckError"}:
        assert f"`{name}" in doc, name
    for path in HOSTS_DIR.glob("*.py"):
        assert len(path.read_text(encoding="utf-8").splitlines()) <= MAX_LINES, path


# --- AC 2: tools/ keeps shells only -----------------------------------------------------------------

def test_story_8_1_tools_are_shells_calling_the_hosts_barrel(edges) -> None:
    for rel in SHELLS:
        tree = ast.parse((ROOT / rel).read_text(encoding="utf-8"))
        funcs = {n.name for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
        assert funcs <= SHELL_FUNCS, (rel, funcs)
        assert not any(isinstance(n, ast.ClassDef) for n in tree.body), rel
        assert any(e.src == rel and e.tgt == "uxui_cli/hosts/__init__.py" for e in edges), rel
    assert not (ROOT / "tools/skill_specs.py").exists()


def _table_like(node: ast.AST, full: set[str], short: set[str]) -> bool:
    if isinstance(node, ast.Dict):
        elts = [k for k in node.keys if k is not None]
    elif isinstance(node, (ast.List, ast.Tuple, ast.Set)):
        elts = node.elts
    else:
        return False
    strs = [e.value for e in elts if isinstance(e, ast.Constant) and isinstance(e.value, str)]
    if isinstance(node, ast.Dict) and HOST_NAMES & set(strs):
        return True  # a Host keyed table
    if len(HOST_NAMES & set(strs)) >= 2 or len(full & set(strs)) >= 2:
        return True  # a list of Hosts or Skills
    return len(strs) >= 2 and len(strs) == len(elts) and set(strs) <= short  # a list of short Skill names


def test_story_8_1_no_host_table_or_skill_list_declared_in_tools() -> None:
    full, short = _catalog_names()
    found = []
    for path in sorted((ROOT / "tools").glob("*.py")):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if _table_like(node, full, short):
                found.append(f"{path.name}:{node.lineno}")
            if isinstance(node, ast.Name) and node.id in {"SKILL_SPECS", "HOST_SKILL_DIRS", "HOST_INSTRUCTION_FILES"}:
                found.append(f"{path.name}:{node.lineno} {node.id}")
    assert found == []


def test_story_8_1_table_detector_catches_the_alpha1_shapes() -> None:
    full, short = _catalog_names()
    for src in ('X = ("audit", "review", "design")', 'X = {"claude": ".claude/skills"}', 'X = ["uxui-build", "uxui-fix"]'):
        assert _table_like(ast.parse(src).body[0].value, full, short), src
    assert not _table_like(ast.parse('X = ["init", "--agents", "codex"]').body[0].value, full, short)


# --- AC 4: imports and a pure Skill check -----------------------------------------------------------

def test_story_8_1_hosts_imports_only_rules_frameworkdata_kernel(edges) -> None:
    bad = [(e.src, e.tgt) for e in edges if e.src.startswith("uxui_cli/hosts/") and _package(e.tgt) not in HOSTS_ALLOWED]
    assert bad == []


def test_story_8_1_hosts_and_validate_skills_never_import_cli_or_lifecycle(edges) -> None:
    srcs = ("uxui_cli/hosts/", "tools/validate_skills.py")
    bad = [(e.src, e.tgt) for e in edges if e.src.startswith(srcs) and _package(e.tgt) in FORBIDDEN_FOR_CHECK]
    assert bad == []
    assert not any(src.startswith(srcs) or tgt.startswith(("uxui_cli/hosts/", "tools/")) for src, tgt, _ in TEMP_EDGES)


def _rendered_texts() -> dict[str, str]:
    contract = hosts.read_workflow_contract(ROOT)  # Story 8.2: the catalog comes from the Workflow contract
    return {rel.split("/")[0]: text for rel, text in hosts.render_skills(contract, "tools/build_skills.py").items()}


def test_story_8_1_skill_check_is_pure_on_in_memory_inputs() -> None:
    contract = hosts.read_workflow_contract(ROOT)
    report = hosts.check_skills(_rendered_texts(), contract)
    assert report["status"] == "PASS" and report["count"] == len(contract["skills"])
    assert set(report["skills"]) == set(hosts.contract_skill_names(contract))


@pytest.mark.parametrize(
    ("mutate", "message"),
    [
        (lambda t: t.replace("## Examples", "## Samples"), "missing required section '## Examples'"),
        (lambda t: t.replace("\n---\n", "\n", 1), "unclosed YAML frontmatter"),
        (lambda t: t + "\nSee /Users/someone/x\n", "absolute author path"),
    ],
)
def test_story_8_1_skill_check_rejects_a_broken_skill(mutate, message: str) -> None:
    texts = _rendered_texts()
    texts["uxui-help"] = mutate(texts["uxui-help"])
    with pytest.raises(hosts.SkillCheckError, match=message):
        hosts.check_skills(texts, hosts.read_workflow_contract(ROOT))


def test_story_8_1_skill_check_rejects_a_catalog_mismatch() -> None:
    texts = _rendered_texts()
    del texts["uxui-ai"]
    with pytest.raises(hosts.SkillCheckError, match="Skill catalog mismatch"):
        hosts.check_skills(texts, hosts.read_workflow_contract(ROOT))


def test_story_8_1_adapter_build_is_pure_and_copies_canonical_skills() -> None:
    # Story 8.8 (AD-16) replaced the marker re-stamp of Story 8.1: adapter copies equal the canonical bytes.
    canonical = _rendered_texts()
    build = hosts.build_adapter_files(canonical, hosts.read_workflow_contract(ROOT), generator="tools/build_adapters.py")
    for host in ("claude", "codex", "gemini"):  # Story 8.9: Antigravity has no adapter
        assert build.files[f"{host}/skills/uxui-help/SKILL.md"] == canonical["uxui-help"]
    assert "gemini/commands/uxui" in build.replaced_dirs
