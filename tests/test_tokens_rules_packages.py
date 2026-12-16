"""Story 1.2b: `tokens` and `rules` packages, `kernel.html_ids`, thin tool shells (FR-19; AD-1, AD-2, AD-15, AD-22, AD-25)."""
from __future__ import annotations

import ast
import fnmatch
import importlib
import json
import shutil
import subprocess
import tomllib
from pathlib import Path
from types import ModuleType

import pytest

from uxui_cli import rules, tokens
from uxui_cli.verify import ConsumerHtml
from uxui_cli.kernel import (
    VERSION,
    InvalidError,
    UxuiError,
    html_ids,
    load_json,
    parse_source_json,
    read_text,
    source_inside,
)

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
TD = ROOT / "tokens"
PACKAGES = (ROOT / "uxui_cli/tokens", ROOT / "uxui_cli/rules")
# Domain package CLAUDE.md and code file limits (Consistency Conventions).
CLAUDE_MD_MAX_LINES = 150
CODE_FILE_MAX_LINES = 300
GENERATED_TOKEN_FILES = ("tokens.json", "tokens.css", "runtime.css", "tokens.bundle.json", "presets/clarity/preset.css")


@pytest.fixture()
def tool(monkeypatch: pytest.MonkeyPatch):
    """Import a `tools/` script module the way the scripts import each other (flat, from tools/)."""
    monkeypatch.syspath_prepend(str(TOOLS))

    def _load(name: str) -> ModuleType:
        return importlib.import_module(name)

    return _load


def _py_files(pkg: Path) -> list[Path]:
    return sorted(p for p in pkg.rglob("*.py") if "__pycache__" not in p.parts)


# --- AC 1: packages, parameters, imports, errors ---------------------------------------------

def test_story_1_2b_packages_have_barrel_claude_md_and_small_files() -> None:
    for pkg in PACKAGES:
        assert (pkg / "__init__.py").is_file()
        md = pkg / "CLAUDE.md"
        assert md.is_file() and len(md.read_text(encoding="utf-8").splitlines()) <= CLAUDE_MD_MAX_LINES
        for p in _py_files(pkg):
            assert len(p.read_text(encoding="utf-8").splitlines()) <= CODE_FILE_MAX_LINES, p


def test_story_1_2b_tokens_rules_never_locate_root_or_read_tools_common() -> None:
    banned = {"FRAMEWORK_ROOT", "find_repo_root", "ROOT", "TD"}
    for pkg in PACKAGES:
        for p in _py_files(pkg):
            tree = ast.parse(p.read_text(encoding="utf-8"))
            names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
            imported = {a.name for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) for a in n.names}
            mods = {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
            assert not (names | imported) & banned, p
            assert "common" not in mods and not any(m and m.startswith("tools") for m in mods), p


def test_story_1_2b_token_functions_read_the_directory_passed_in(tmp_path: Path) -> None:
    td = tmp_path / "tokens"
    shutil.copytree(TD, td)
    doc = load_json(td / "semantic.json")
    doc["semantic"]["color"]["border"]["control"]["$description"] = "Changed in copy"
    (td / "semantic.json").write_text(json.dumps(doc), encoding="utf-8")
    assert tokens.get_base(td)[1]["semantic.color.border.control"]["$description"] == "Changed in copy"
    assert tokens.get_base(TD)[1]["semantic.color.border.control"]["$description"] != "Changed in copy"
    (td / "modes.json").unlink()
    with pytest.raises(OSError):
        tokens.catalog(td)
    assert tokens.catalog(TD)["theme"]


def test_story_1_2b_rule_index_reads_the_root_passed_in(tmp_path: Path) -> None:
    for folder in ("core", "patterns", "profiles", "governance"):
        shutil.copytree(ROOT / folder, tmp_path / folder)
    assert rules.index(tmp_path, version="9.9.9")["version"] == "9.9.9"
    assert len(rules.index(tmp_path, version=VERSION)["rules"]) == len(rules.index(ROOT, version=VERSION)["rules"])


@pytest.mark.parametrize(
    ("call", "message"),
    [
        (lambda: tokens.resolve({"a": {"$type": "number", "$value": "{a}", "$description": "x"}}), "Alias cycle: a"),
        (lambda: tokens.resolve({"a": {"$type": "number", "$value": "{b}", "$description": "x"}}), "Missing reference: b"),
        (lambda: tokens.flatten({"Bad": {}}), "Invalid key Bad"),
        (lambda: tokens.css_val("unknown", 1), "Unsupported CSS type unknown"),
        (lambda: tokens.lum({"components": [0, 0, 0], "alpha": 0.5}), "Contrast requires opaque sRGB; composite separately"),
        (lambda: parse_source_json('{"x":1,"x":2}'), "Duplicate JSON key: x"),
        (lambda: parse_source_json('{"x":NaN}'), "Invalid JSON number: NaN"),
        (lambda: parse_source_json("{"), "Expecting property name enclosed in double quotes: line 1 column 2 (char 1)"),
        (lambda: source_inside(TD, "../x.json"), "Path escapes root: ../x.json"),
        (lambda: source_inside(TD, "brands/absent.json"), "Missing path: brands/absent.json"),
        (lambda: source_inside(TD, "/etc/passwd"), "Unsafe path: /etc/passwd"),
    ],
)
def test_story_1_2b_errors_are_uxui_error_with_alpha1_text(call, message: str) -> None:
    with pytest.raises(UxuiError) as e:
        call()
    assert str(e.value) == message


def test_story_1_2b_rule_errors_are_invalid_error(tmp_path: Path) -> None:
    for folder in ("core", "patterns", "profiles", "governance"):
        shutil.copytree(ROOT / folder, tmp_path / folder)
    p = tmp_path / "core/foundations.md"
    p.write_text(read_text(p) + "\n### FND-001 — MUST — Duplicate\n\nRequirement\n\n**Verify:** Test\n", encoding="utf-8")
    with pytest.raises(InvalidError, match="^Duplicate rule ID FND-001$"):
        rules.index(tmp_path, version=VERSION)


# --- AC 2: kernel.html_ids, tools/verify.py wiring -------------------------------------------

def _tracked_html() -> list[Path]:
    out = subprocess.run(["git", "ls-files", "*.html"], cwd=ROOT, capture_output=True, encoding="utf-8", check=True)
    return [ROOT / x for x in out.stdout.splitlines() if x]


# Story 3.1: alpha.1 `lint_consumer.HTML` is now `verify.ConsumerHtml`, which extends the kernel helper.
def test_story_1_2b_html_ids_match_lint_consumer_on_every_tracked_html() -> None:
    files = _tracked_html()
    assert files
    for f in files:
        h = ConsumerHtml()
        h.feed(read_text(f))
        assert html_ids(read_text(f)) == h.ids, f


@pytest.mark.parametrize(
    "html",
    ['<p id="a"><br id="b"/><i id>x</i></p>', '<a id="x" id="y">', '<b id="&amp;q">', '<svg><g id="z"/></svg>', ""],
)
def test_story_1_2b_html_ids_match_lint_consumer_on_edge_cases(html: str) -> None:
    h = ConsumerHtml()
    h.feed(html)
    assert html_ids(html) == h.ids


def _imports(path: Path) -> dict[str, set[str]]:
    out: dict[str, set[str]] = {}
    for n in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(n, ast.ImportFrom) and n.module:
            out.setdefault(n.module, set()).update(a.name for a in n.names)
        elif isinstance(n, ast.Import):
            for a in n.names:
                out.setdefault(a.name, set())
    return out


def test_story_1_2b_verify_package_calls_barrels_not_tool_modules() -> None:
    imports = _imports(TOOLS / "verify.py")
    assert "build_tokens" not in imports and "build_rule_index" not in imports
    # Story 3.1 made consumer mode a shell over `verify`; the fix after Story 3.4b removed it (only `uxui verify`).
    assert "lint_consumer" not in imports and "uxui_cli.verify" not in imports
    # Story 1.2c: package mode moved on into the `release` barrel, which calls tokens/rules/kernel.html_ids.
    assert "uxui_cli.release" in imports
    src = (TOOLS / "verify.py").read_text(encoding="utf-8")
    assert "HTML()" not in src and "def lum" not in src and "def contrast" not in src


# --- AC 3: thin generator shells, byte-identical outputs --------------------------------------

def test_story_1_2b_tool_shells_keep_imported_names(tool) -> None:
    bt = tool("build_tokens")
    for name in ("ROOT", "css_name", "get_base", "catalog", "resolve", "css_val"):
        assert hasattr(bt, name), name
    assert bt.css_name is tokens.css_name and bt.resolve is tokens.resolve and bt.css_val is tokens.css_val
    assert tool("verify").ratio is tokens.ratio


def test_story_1_2b_tool_shells_hold_no_token_or_rule_logic() -> None:
    for name in ("build_tokens.py", "build_rule_index.py"):
        tree = ast.parse((TOOLS / name).read_text(encoding="utf-8"))
        for fn in (n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name != "main"):
            assert len(fn.body) == 1 and isinstance(fn.body[0], ast.Return), (name, fn.name)
        assert "re" not in _imports(TOOLS / name), name  # no parsing logic left in the shell


def test_story_1_2b_generators_reproduce_tracked_outputs_byte_for_byte() -> None:
    built = tokens.build_outputs(TD, version=VERSION)
    assert sorted(built) == sorted(GENERATED_TOKEN_FILES)
    for name in GENERATED_TOKEN_FILES:
        assert built[name] == read_text(TD / name), name
    assert rules.index(ROOT, version=VERSION) == load_json(ROOT / "rule-index.json")


# --- AC 4: negative regression suite passes the token directory -------------------------------

def test_story_1_2b_mutation_tests_pass_token_dir_instead_of_patching_globals() -> None:
    src = (TOOLS / "mutation_tests.py").read_text(encoding="utf-8")
    for banned in ("bt.TD", "vf.TD", "import build_tokens", "bt.", "vf.contrast"):
        assert banned not in src, banned
    assert "tokens.contrast(td," in src and "tokens.get_base(ROOT/'tokens')" in src


def test_story_1_2b_rejection_handlers_catch_uxui_error() -> None:
    # Story 3.1: the consumer error handling of `tools/verify.py` moved into `verify.verify_consumer`.
    files = [TOOLS / n for n in ("mutation_tests.py", "build_tokens.py", "build_rule_index.py")]
    for path in [*files, ROOT / "uxui_cli/verify/consumer_scan.py"]:
        handlers = [
            n for n in ast.walk(ast.parse(path.read_text(encoding="utf-8")))
            if isinstance(n, ast.ExceptHandler) and n.type is not None
        ]
        # Story 3.4a: `verify_consumer` catches `UxuiError` alone (other exceptions are INTERNAL_ERROR).
        caught = [n.type.elts if isinstance(n.type, ast.Tuple) else [n.type] for n in handlers]
        assert any("UxuiError" in {getattr(e, "id", "") for e in elts} for elts in caught), path.name


# --- wheel contents: the CLI install carries the code package Verify needs ---------------------

def test_story_1_2b_wheel_package_discovery_includes_tokens_and_rules() -> None:
    cfg = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    include = cfg["tool"]["setuptools"]["packages"]["find"]["include"]
    for dotted in ("uxui_cli.tokens", "uxui_cli.rules", "uxui_cli.kernel"):
        assert any(fnmatch.fnmatchcase(dotted, pat) for pat in include), dotted
