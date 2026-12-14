"""Story 3.1 AC 1-3: consumer verify moved into `uxui_cli/verify`; thin `tools/` shells; AD-1 imports.

FR-10; AD-1, AD-2, AD-22, AD-25. Behavior parity with the pre-move code: `tests/test_verify_move_parity.py`;
the removal of the Node syntax check: `tests/test_verify_js_syntax.py`.
"""
from __future__ import annotations

import ast
import importlib.util
import subprocess
import sys
from pathlib import Path
from types import ModuleType

import pytest

from tests.architecture import MODULE_ALIASES, check_edges, check_rules, edges_of_source
from tests.test_architecture_imports import _rules
from uxui_cli import tokens, verify
from uxui_cli.kernel import HtmlIdCollector, UxuiError, html_ids, read_text

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "uxui_cli" / "verify"
TOOLS = ROOT / "tools"
# Size limits of the Consistency Conventions: code files, package CLAUDE.md.
MAX_CODE_LINES = 300
MAX_CLAUDE_LINES = 150
VERIFY_MAY_IMPORT = {"uxui_cli.tokens", "uxui_cli.rules", "uxui_cli.config", "uxui_cli.frameworkdata", "uxui_cli.kernel"}
# Flat `tools/` modules (on `sys.path` when a tool runs); the package must import none of them.
TOOL_MODULES = {p.stem for p in TOOLS.glob("*.py")}


def _load_tool(name: str) -> ModuleType:
    sys.path.insert(0, str(TOOLS))
    try:
        spec = importlib.util.spec_from_file_location(f"_s31_{name}", TOOLS / f"{name}.py")
        assert spec is not None and spec.loader is not None
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    finally:
        sys.path.remove(str(TOOLS))


def _imports(tree: ast.AST) -> list[tuple[str, int, list[str]]]:
    out: list[tuple[str, int, list[str]]] = []
    for n in ast.walk(tree):
        if isinstance(n, ast.ImportFrom):
            out.append(("." * n.level + (n.module or ""), n.level, [a.name for a in n.names]))
        elif isinstance(n, ast.Import):
            out.extend((a.name, 0, []) for a in n.names)
    return out


# --- AC 1: package layout, imports, alias table ------------------------------------------------

def test_story_3_1_verify_package_has_barrel_claude_md_and_small_files() -> None:
    assert (PKG / "__init__.py").is_file()
    assert len(read_text(PKG / "CLAUDE.md").splitlines()) <= MAX_CLAUDE_LINES
    for p in PKG.glob("*.py"):
        assert len(read_text(p).splitlines()) <= MAX_CODE_LINES, p
    assert not (ROOT / "uxui_cli" / "verifier.py").exists()


def test_story_3_1_verify_imports_only_allowed_barrels() -> None:
    for p in PKG.glob("*.py"):
        for module, level, _names in _imports(ast.parse(read_text(p))):
            if level == 1:
                continue  # same package
            if level == 2:
                module = "uxui_cli." + module.lstrip(".")  # `from ..kernel import` = barrel `uxui_cli.kernel`
            assert module.split(".")[0] not in TOOL_MODULES, (p.name, module)
            if module.startswith("uxui_cli"):
                assert module in VERIFY_MAY_IMPORT, (p.name, module)


def test_story_3_1_alias_entry_of_verifier_is_gone() -> None:
    assert "uxui_cli/verifier.py" not in MODULE_ALIASES


def test_story_3_1_ad1_fails_on_test_importing_removed_verifier() -> None:
    for source in ("from uxui_cli.verifier import run_verify\n", "import uxui_cli.verifier\n",
                   "from uxui_cli import verifier\n", "import importlib\nimportlib.import_module('uxui_cli.verifier')\n"):
        edges = edges_of_source(ROOT, "tests/test_x.py", source)
        errors = check_edges(edges, _rules()) + check_rules(edges, _rules())
        assert any("does not exist" in e and "uxui_cli.verifier" in e for e in errors), (source, errors)


def test_story_3_1_ad1_fails_on_test_importing_verify_internals() -> None:
    edges = edges_of_source(ROOT, "tests/test_x.py", "from uxui_cli.verify.run import run_verify\n")
    assert any("deep import into verify" in e for e in check_edges(edges, _rules()))
    ok = edges_of_source(ROOT, "tests/test_x.py", "from uxui_cli.verify import run_verify\n")
    assert check_edges(ok, _rules()) == []


def test_story_3_1_tests_import_run_verify_from_the_barrel() -> None:
    # The AC names `tests/test_v4_suite.py`; that suite is split into these files in this repo.
    for name in ("test_v4_mcp.py", "test_v4_lifecycle.py", "test_v4_recovery.py"):
        src = read_text(ROOT / "tests" / name)
        assert "uxui_cli.verifier" not in src and "from uxui_cli.verify import run_verify" in src, name
    assert verify.run_verify.__module__ == "uxui_cli.verify.run"


# --- AC 1: reuse of the Story 1.2b token names and HTML ID helper -------------------------------

def test_story_3_1_consumer_html_extends_kernel_id_helper() -> None:
    assert issubclass(verify.ConsumerHtml, HtmlIdCollector)
    files = subprocess.run(["git", "ls-files", "*.html"], cwd=ROOT, capture_output=True, encoding="utf-8", check=True)
    paths = [ROOT / x for x in files.stdout.splitlines() if x] + [None]
    for f in paths:
        text = read_text(f) if f else '<p id="a"><br id="b"/><i id>x</i><a id="a"></a></p>'
        h = verify.ConsumerHtml()
        h.feed(text)
        assert h.ids == html_ids(text), f


def test_story_3_1_verify_uses_token_names_without_copying_them() -> None:
    src = "\n".join(read_text(p) for p in PKG.glob("*.py"))
    for name in ("css_name", "get_base", "catalog", "flatten"):
        assert f"def {name}" not in src, name
    assert "class _IdCollector" not in src and "def html_ids" not in src
    imported = {n for p in PKG.glob("*.py") for m, _, names in _imports(ast.parse(read_text(p))) if m in ("..tokens", "uxui_cli.tokens") for n in names}
    assert {"css_name", "get_base", "catalog"} <= imported


# --- AC 3: thin shells -------------------------------------------------------------------------

def test_story_3_1_lint_consumer_is_a_thin_shell_over_verify() -> None:
    tree = ast.parse(read_text(TOOLS / "lint_consumer.py"))
    mods = {m for m, _, _ in _imports(tree)}
    assert mods <= {"common", "uxui_cli.verify"}, mods
    for fn in (n for n in tree.body if isinstance(n, ast.FunctionDef)):
        assert len(fn.body) == 1 and isinstance(fn.body[0], ast.Return), fn.name
    assert not [n for n in tree.body if isinstance(n, ast.ClassDef)]
    lc = _load_tool("lint_consumer")
    assert lc.css_issues is verify.css_issues


def test_story_3_1_tools_verify_has_no_consumer_engine() -> None:
    # Story 3.1 made consumer mode a thin shell over `verify_consumer`; the fix after Story 3.4b removed it, because
    # it printed the alpha.1 status (PASS) where `uxui verify` does not (`tests/test_tools_verify_shell.py`).
    src = read_text(TOOLS / "verify.py")
    imported = {m: set(names) for m, _, names in _imports(ast.parse(src))}
    assert "lint_consumer" not in imported and "uxui_cli.verify" not in imported
    for word in ("subprocess", "shutil", "except", "scan(", "verify_consumer"):
        assert word not in src, word


def test_story_3_1_mutation_tests_take_checks_from_the_verify_barrel() -> None:
    imported = {m: set(names) for m, _, names in _imports(ast.parse(read_text(TOOLS / "mutation_tests.py")))}
    assert imported["lint_consumer"] == {"css_issues", "validate_config"}
    lc = _load_tool("lint_consumer")
    css = ".x { color:#abc; padding:13px; }"
    known = {tokens.css_name(k) for k in tokens.get_base(ROOT / "tokens")[1]}
    assert lc.css_issues(css, known, "f.css") == verify.css_issues(css, known, "f.css")


def test_story_3_1_shell_validate_config_passes_its_own_root() -> None:
    lc = _load_tool("lint_consumer")
    with pytest.raises(UxuiError, match="Missing path: vendor"):
        lc.validate_config(ROOT / "consumers" / "enterprise")
