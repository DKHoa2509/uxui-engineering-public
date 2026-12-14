"""Story 1.2a: AD-1 import graph over `uxui_cli/`, `tools/`, `tests/` (imports inside functions included)."""
from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

from tests.architecture import (
    CHILD_BARRELS,
    FOUNDATION,
    MODULE_ALIASES,
    SPINE_EDGES,
    TEMP_EDGES,
    TEMP_EDGES_EMPTY_FROM,
    Edge,
    Rules,
    check_edges,
    check_rules,
    collect_edges,
    edges_of_source,
    shell_errors,
)
from uxui_cli.frameworkdata import is_built_payload_path
from uxui_cli.kernel import VERSION, compare_semver

ROOT = Path(__file__).resolve().parents[1]


def _repo_files() -> frozenset[str]:
    rels = (p.relative_to(ROOT).as_posix() for p in (ROOT / "uxui_cli").rglob("*.py"))
    return frozenset(r for r in rels if not is_built_payload_path(r))


def _rules(**over: Any) -> Rules:
    base = Rules(
        spine=SPINE_EDGES,
        foundation=FOUNDATION,
        child_barrels=CHILD_BARRELS,
        aliases=MODULE_ALIASES,
        temp_edges=TEMP_EDGES,
        temp_edges_must_be_empty=compare_semver(VERSION, TEMP_EDGES_EMPTY_FROM) >= 0,
        existing_files=_repo_files(),
    )
    return replace(base, **over)


@pytest.fixture(scope="module")
def edges() -> list[Edge]:
    return collect_edges(ROOT)


def test_ad1_repo_imports_follow_spine_through_barrels(edges: list[Edge]) -> None:
    assert check_edges(edges, _rules()) == []


def test_ad1_alias_table_and_temporary_edges_are_consistent(edges: list[Edge]) -> None:
    assert check_rules(edges, _rules()) == []


def test_ad1_shells_only_reexport_their_node_barrel() -> None:
    errors: list[str] = []
    for rel, (node, is_shell) in MODULE_ALIASES.items():
        if is_shell:
            errors += shell_errors(rel, (ROOT / rel).read_text(encoding="utf-8"), node)
    assert errors == []


def test_ad1_alias_table_has_story_1_2a_entries() -> None:
    expected = {
        "uxui_cli/main.py": "cli",
        "uxui_cli/constants.py": "kernel",
    }
    assert {k: MODULE_ALIASES[k][0] for k in expected} == expected
    assert MODULE_ALIASES["uxui_cli/constants.py"][1] is True
    # Story 2.1b deleted `uxui_cli/migration.py` (now the `config` package), so its entry is gone.
    assert "uxui_cli/migration.py" not in MODULE_ALIASES
    # Story 4.1b deleted `uxui_cli/mcp_server.py` (now the `mcp` package).
    assert "uxui_cli/mcp_server.py" not in MODULE_ALIASES
    # Story 2.1c deleted `uxui_cli/lifecycle.py` and `uxui_cli/ownership.py` (now the `lifecycle` package).
    assert "uxui_cli/lifecycle.py" not in MODULE_ALIASES and "uxui_cli/ownership.py" not in MODULE_ALIASES
    # Story 3.1 deleted `uxui_cli/verifier.py` (now the `verify` package).
    assert "uxui_cli/verifier.py" not in MODULE_ALIASES
    # Story 4.1a replaced the flat `uxui_cli/context.py` with the `context` package.
    assert "uxui_cli/context.py" not in MODULE_ALIASES


def test_ad1_collects_imports_inside_function_bodies(edges: list[Edge]) -> None:
    # `check-update` imports `load_json` from kernel inside its function body (`main.py` until the `cli` split,
    # now `cli/commands/lifecycle.py`). Story 2.1a removed the earlier example (context.py -> lifecycle).
    import ast

    rel = "uxui_cli/cli/commands/lifecycle.py"
    fn = next(n for n in ast.parse((ROOT / rel).read_text(encoding="utf-8")).body
              if isinstance(n, ast.FunctionDef) and n.name == "check_update_cmd")
    local = [n.lineno for n in ast.walk(fn) if isinstance(n, ast.ImportFrom) and n.module == "kernel"]
    assert local and any(e.src == rel and e.tgt == "uxui_cli/kernel/__init__.py" and e.line in local for e in edges)


# --- checker behaviour on synthetic edges ---------------------------------------------------

def _edge(src: str, tgt: str, module: str) -> Edge:
    return Edge(src, tgt, module, 1)


def test_ad1_rejects_edge_outside_spine() -> None:
    e = _edge("uxui_cli/verify/engine.py", "uxui_cli/lifecycle/__init__.py", "uxui_cli.lifecycle")
    assert any("verify -> lifecycle" in m for m in check_edges([e], _rules(temp_edges=())))


def test_ad1_rejects_deep_import_instead_of_barrel() -> None:
    e = _edge("uxui_cli/verify/engine.py", "uxui_cli/kernel/git.py", "uxui_cli.kernel.git")
    assert any("deep import" in m for m in check_edges([e], _rules()))


def test_ad1_rejects_package_importing_tools() -> None:
    e = _edge("uxui_cli/kernel/paths.py", "tools/common.py", "tools.common")
    assert any("tools/" in m for m in check_edges([e], _rules()))


def test_ad1_tests_may_import_barrels_and_aliases_but_not_deep() -> None:
    ok = [
        _edge("tests/test_x.py", "uxui_cli/kernel/__init__.py", "uxui_cli.kernel"),
        _edge("tests/test_x.py", "uxui_cli/constants.py", "uxui_cli.constants"),
        _edge("tests/test_x.py", "uxui_cli/lifecycle/inspect/__init__.py", "uxui_cli.lifecycle.inspect"),
    ]
    assert check_edges(ok, _rules()) == []
    deep = _edge("tests/test_x.py", "uxui_cli/kernel/errors.py", "uxui_cli.kernel.errors")
    assert any("deep import" in m for m in check_edges([deep], _rules()))


def test_ad1_inspect_child_barrel_only_from_cli_mcp_and_context() -> None:
    tgt, mod = "uxui_cli/lifecycle/inspect/__init__.py", "uxui_cli.lifecycle.inspect"
    ok = [_edge("uxui_cli/mcp/tools.py", tgt, mod), _edge("uxui_cli/context/status.py", tgt, mod), _edge("uxui_cli/main.py", tgt, mod)]
    assert check_edges(ok, _rules()) == []
    assert any("child barrel" in m for m in check_edges([_edge("uxui_cli/verify/engine.py", tgt, mod)], _rules()))
    other = _edge("uxui_cli/mcp/tools.py", "uxui_cli/lifecycle/journal/__init__.py", "uxui_cli.lifecycle.journal")
    assert any("deep import" in m for m in check_edges([other], _rules()))


def test_ad1_foundation_rules() -> None:
    fd = _edge("uxui_cli/frameworkdata/lock.py", "uxui_cli/kernel/__init__.py", "uxui_cli.kernel")
    assert check_edges([fd], _rules()) == []
    up = _edge("uxui_cli/kernel/git.py", "uxui_cli/frameworkdata/__init__.py", "uxui_cli.frameworkdata")
    assert check_edges([up], _rules()) != []
    fd_up = _edge("uxui_cli/frameworkdata/lock.py", "uxui_cli/config/__init__.py", "uxui_cli.config")
    assert check_edges([fd_up], _rules()) != []


def test_ad1_unmapped_flat_module_fails() -> None:
    e = _edge("uxui_cli/main.py", "uxui_cli/new_flat.py", "uxui_cli.new_flat")
    assert any("alias table" in m for m in check_edges([e], _rules()))


def test_ad1_temporary_edge_without_story_id_fails(edges: list[Edge]) -> None:
    src, tgt = "uxui_cli/main.py", "uxui_cli/kernel/__init__.py"  # an edge present in the code
    errs = check_rules(edges, _rules(temp_edges=((src, tgt, ""),)))
    assert any("no story ID" in m for m in errs)


def test_ad1_stale_temporary_edge_fails(edges: list[Edge]) -> None:
    errs = check_rules(edges, _rules(temp_edges=(("uxui_cli/context.py", "uxui_cli/main.py", "9.9"),)))
    assert any("no longer appears" in m for m in errs)


def test_ad1_temporary_edges_must_be_empty_from_r1_release(edges: list[Edge]) -> None:
    assert compare_semver(TEMP_EDGES_EMPTY_FROM, "4.0.0-alpha.2") == 0
    one = (("uxui_cli/main.py", "uxui_cli/kernel/__init__.py", "9.9"),)
    errs = check_rules(edges, _rules(temp_edges=one, temp_edges_must_be_empty=True))
    assert any("temporary edges remain" in m for m in errs)
    assert not any("temporary edges remain" in m for m in check_rules(edges, _rules(temp_edges=(), temp_edges_must_be_empty=True)))


def test_ad1_alias_entry_of_deleted_module_fails(edges: list[Edge]) -> None:
    aliases = {**MODULE_ALIASES, "uxui_cli/gone.py": ("cli", False)}
    assert any("deleted module" in m for m in check_rules(edges, _rules(aliases=aliases)))


def test_ad1_shell_with_logic_fails() -> None:
    src = '"""shell"""\nfrom .kernel import VERSION\n\ndef helper():\n    return VERSION\n'
    assert shell_errors("uxui_cli/constants.py", src, "kernel") != []
    wrong_barrel = "from .lifecycle import x\n"
    assert shell_errors("uxui_cli/constants.py", wrong_barrel, "kernel") != []


def test_ad1_cli_may_import_mcp_barrel_only_and_mcp_never_imports_cli() -> None:
    # Implementer decision 2026-12-12 under the owner's delegation (Story 1.2b, not an owner decision):
    # `cli` is the composition root and starts `uxui mcp serve`.
    barrel = _edge("uxui_cli/cli/serve.py", "uxui_cli/mcp/__init__.py", "uxui_cli.mcp")
    assert check_edges([barrel], _rules(temp_edges=())) == []
    alias = _edge("uxui_cli/main.py", "uxui_cli/mcp/__init__.py", "uxui_cli.mcp")  # Story 4.1b: the `mcp` package
    assert check_edges([alias], _rules(temp_edges=())) == []
    deep = _edge("uxui_cli/cli/serve.py", "uxui_cli/mcp/stdio.py", "uxui_cli.mcp.stdio")
    assert any("deep import" in m for m in check_edges([deep], _rules()))
    back = _edge("uxui_cli/mcp/tools.py", "uxui_cli/cli/__init__.py", "uxui_cli.cli")
    assert any("mcp -> cli" in m for m in check_edges([back], _rules()))


# --- import collection holes (Epic 1 review M3) ---------------------------------------------

def _src_edges(rel: str, source: str) -> list[Edge]:
    return edges_of_source(ROOT, rel, source)


def test_ad1_flat_import_of_a_tools_module_from_package_code_is_an_edge_to_tools() -> None:
    src = "import sys\nsys.path.insert(0, 'tools')\nimport common\nfrom build_tokens import main\n"
    edges = _src_edges("uxui_cli/kernel/paths.py", src)
    assert {e.tgt for e in edges} == {"tools/common.py", "tools/build_tokens.py"}
    assert len([m for m in check_edges(edges, _rules()) if "never import tools/" in m]) == 2
    assert _src_edges("uxui_cli/kernel/paths.py", "import json\nimport yaml\n") == []


def test_ad1_importlib_and_dunder_import_literals_are_imports() -> None:
    src = (
        "import importlib\nfrom importlib import import_module as im\n"
        "importlib.import_module('uxui_cli.kernel.git')\n"
        "im('common')\n"
        "__import__('uxui_cli.lifecycle')\n"
        "importlib.import_module(name_from_config)\n"
    )
    edges = _src_edges("uxui_cli/verify/engine.py", src)
    assert {(e.module, e.line) for e in edges} == {("uxui_cli.kernel.git", 3), ("common", 4), ("uxui_cli.lifecycle", 5)}
    errs = check_edges(edges, _rules(temp_edges=()))
    assert any("deep import" in m for m in errs)
    assert any("never import tools/" in m for m in errs)
    assert any("verify -> lifecycle" in m for m in errs)


def test_ad1_relative_import_module_literal_resolves_against_the_package() -> None:
    edges = _src_edges("uxui_cli/kernel/paths.py", "import importlib\nimportlib.import_module('.git', package=__package__)\n")
    assert [e.tgt for e in edges] == ["uxui_cli/kernel/git.py"]
