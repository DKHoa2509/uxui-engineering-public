"""Story 1.2c: release building and Verify gói live in `uxui_cli/release` (FR-17, FR-19; AD-1, AD-2, AD-15, AD-25)."""
from __future__ import annotations

import ast
import importlib
import json
import shutil
import subprocess
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

from tests.architecture import MODULE_ALIASES, TEMP_EDGES
from uxui_cli import release
from uxui_cli.kernel import FRAMEWORK_ROOT, VERSION, InvalidError, UxuiError, is_reason_code, read_text
from uxui_cli.main import main as cli_main

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
PKG = ROOT / "uxui_cli/release"
CLAUDE_MD_MAX_LINES = 150
CODE_FILE_MAX_LINES = 300
# AD-1 diagram: `release` may import these barrels (plus its own submodules) and nothing else in uxui_cli.
RELEASE_ALLOWED = {"uxui_cli.kernel", "uxui_cli.tokens", "uxui_cli.rules", "uxui_cli.hosts", "uxui_cli.frameworkdata"}
# Fields of the alpha.1 package report printed by `tools/verify.py --mode package` (PASS case).
ALPHA1_RESULT_KEYS = {
    "status", "scope", "version", "rules", "levels", "baseTokens", "modes", "contrastPairs", "contrastChecks",
    "lowestContrast", "assets", "wcagWorksheetRows", "generatedDrift", "environment", "timestamp",
}
ALPHA1_ENVELOPE_KEYS = {"runId", "mode", "scope", "version", "status", "exitCode", "result", "environment", "timestamp"}
# Source folders a Verify gói copy needs up to the rule-index check (token and rule sources).
DRIFT_COPY_DIRS = ("tokens", "core", "patterns", "profiles", "governance", "testing")


@pytest.fixture()
def tool(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.syspath_prepend(str(TOOLS))

    def _load(name: str) -> ModuleType:
        return importlib.import_module(name)

    return _load


def _py_files() -> list[Path]:
    return sorted(p for p in PKG.rglob("*.py") if "__pycache__" not in p.parts)


def _cli_json(argv: list[str], capsys: pytest.CaptureFixture[str]) -> tuple[dict[str, Any], int]:
    code = cli_main(argv)
    return json.loads(capsys.readouterr().out), code


def _no_verify_subprocess(monkeypatch: pytest.MonkeyPatch) -> list[list[str]]:
    calls: list[list[str]] = []
    real = subprocess.run

    def guarded(args: Any, *a: Any, **kw: Any) -> Any:
        argv = [str(x) for x in args]
        calls.append(argv)
        assert not any(x.endswith("verify.py") for x in argv), argv
        return real(args, *a, **kw)

    monkeypatch.setattr(subprocess, "run", guarded)
    return calls


# --- AC 1: package shape, imports, no tools/verify.py subprocess, errors ----------------------

def test_story_1_2c_release_package_has_barrel_claude_md_and_small_files() -> None:
    assert (PKG / "__init__.py").is_file()
    md = PKG / "CLAUDE.md"
    assert md.is_file() and len(md.read_text(encoding="utf-8").splitlines()) <= CLAUDE_MD_MAX_LINES
    for p in _py_files():
        assert len(p.read_text(encoding="utf-8").splitlines()) <= CODE_FILE_MAX_LINES, p


def test_story_1_2c_release_imports_only_allowed_barrels_never_tools_or_verify() -> None:
    for p in _py_files():
        for n in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
            if isinstance(n, ast.ImportFrom) and n.level == 0 and n.module:
                mods = [n.module]
            elif isinstance(n, ast.Import):
                mods = [a.name for a in n.names]
            else:
                continue
            for m in mods:
                assert m not in ("common", "verify", "lint_consumer") and not m.startswith("tools"), (p, m)
                if m.startswith("uxui_cli"):
                    assert m in RELEASE_ALLOWED, (p, m)


def test_story_1_2c_cli_verify_package_runs_release_without_subprocess(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    calls = _no_verify_subprocess(monkeypatch)
    env, code = _cli_json(["verify", "--package", "--json"], capsys)
    assert env["status"] == "PASS" and code == 0 and env["mode"] == "package"
    assert not [c for c in calls if any("verify" in x for x in c)]


def test_story_1_2c_cli_release_build_runs_release_bundle(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    _no_verify_subprocess(monkeypatch)
    # Story 1.8: --allow-dirty so the test does not depend on the state of the developer's work tree (TP-15).
    out, code = _cli_json(["release", "build", "--allow-dirty", "--out", str(tmp_path / "rel"), "--json"], capsys)
    assert code == 0 and (tmp_path / "rel/SHA256SUMS.txt").is_file()
    assert set(out) >= {"outDir", "artifacts", "releaseManifestSha256", "consumerZipSha256", "sourceZipSha256"}
    from uxui_cli.cli import COMMAND_HANDLERS

    # Since the `cli` split the handler's module holds the name (`uxui_cli.main` only re-exports `main`).
    assert COMMAND_HANDLERS["release build"].__globals__["build_release_from_git"] is release.build_release_from_git


def test_story_1_2c_verifier_no_longer_launches_tools_verify_for_package_mode() -> None:
    src = read_text(ROOT / "uxui_cli/verify/run.py")  # ex verifier.py (Story 3.1)
    assert 'FRAMEWORK_ROOT / "tools/verify.py"' not in src and '"--mode", "package"' not in src


def test_story_1_2c_release_errors_are_uxui_errors_with_enum_reason_codes(tmp_path: Path) -> None:
    md = tmp_path / "a.md"
    md.write_text("# A\n", encoding="utf-8")
    bad_svg = tmp_path / "x.svg"
    bad_svg.write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1 1" onload="x"/>', encoding="utf-8")
    (tmp_path / "out").mkdir()
    cases = [
        (lambda: release.check_link(tmp_path, md, "a.txt#frag"), "Unsupported local fragment target"),
        (lambda: release.check_link(tmp_path, md, "javascript:alert(1)"), "Unsafe link scheme"),
        (lambda: release.check_svg(bad_svg), "SVG disallowed attribute onload"),
        (lambda: release.populate_distribution(ROOT, tmp_path / "out", kind="consumer"), "Output directory already exists"),
        (lambda: release.populate_distribution(ROOT, tmp_path / "o2", kind="other"), "Unsupported distribution kind"),
    ]
    (tmp_path / "a.txt").write_text("x", encoding="utf-8")
    for fn, msg in cases:
        with pytest.raises(UxuiError, match=msg) as exc:
            fn()
        assert is_reason_code(exc.value.reason_code), msg


def test_story_1_2c_release_raises_only_uxui_error_subclasses() -> None:
    allowed = {"InvalidError", "UxuiError", "ConflictError", "UnavailableError"}
    for p in _py_files():
        for n in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
            if isinstance(n, ast.Raise) and n.exc is not None:
                call = n.exc.func if isinstance(n.exc, ast.Call) else n.exc
                assert getattr(call, "id", None) in allowed, (p, ast.unparse(n))


# --- AC 2: negative regression cases V-05 / V-12 on a copy ------------------------------------

def _package_copy(tmp_path: Path) -> Path:
    copy = tmp_path / "package"
    for d in DRIFT_COPY_DIRS:
        shutil.copytree(ROOT / d, copy / d)
    shutil.copy2(ROOT / "rule-index.json", copy / "rule-index.json")
    return copy


def _run_copy(copy: Path) -> tuple[int, str]:
    # Story 3.2: no `tools/` script ships in a distribution; the copy is checked by the release engine.
    report = release.package_report(copy, version=VERSION)
    return (0 if report["status"] == "PASS" else 2), json.dumps(report)


def test_story_1_2c_v05_generated_css_edited_in_copy_still_reports_drift(tmp_path: Path) -> None:
    copy = _package_copy(tmp_path)
    css = copy / "tokens/tokens.css"
    css.write_text(read_text(css) + "\n/* edit */\n", encoding="utf-8")
    code, out = _run_copy(copy)
    assert code != 0 and "Generated token drift" in out, out


def test_story_1_2c_v12_rule_index_drift_in_copy_still_reports_drift(tmp_path: Path) -> None:
    copy = _package_copy(tmp_path)
    ri = copy / "rule-index.json"
    data = json.loads(read_text(ri))
    data["rules"][0]["title"] = "Changed"
    ri.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    code, out = _run_copy(copy)
    assert code != 0 and "Rule index drift" in out, out


def test_story_1_2c_tools_verify_shell_keeps_alpha1_names(tool) -> None:
    vf = tool("verify")
    assert vf.svg is release.check_svg and vf.md_parts is release.md_parts and vf.check_link is release.check_link
    report = vf.package(vf.ROOT)
    assert report["status"] == "PASS" and set(report) == (ALPHA1_RESULT_KEYS - {"environment", "timestamp"}) | {"contrastDetail"}
    with pytest.raises(ValueError, match="Run tools from package root"):
        vf.package(ROOT / "tokens")
    run_suite = ast.parse(read_text(TOOLS / "run_suite.py"))
    # Story 3.2: run_suite takes the package check from the release barrel, not from the shell.
    assert any(isinstance(n, ast.ImportFrom) and n.module == "uxui_cli.release" and [a.name for a in n.names] == ["verify_package"]
               for n in run_suite.body)


# --- AC 3: alpha.1 import path is a release shell ---------------------------------------------

def test_story_1_2c_release_builder_is_a_release_shell() -> None:
    import uxui_cli.release_builder as shell

    assert MODULE_ALIASES["uxui_cli/release_builder.py"] == ("release", True)
    for name in shell.__all__:
        assert getattr(shell, name) is getattr(release, name), name
    assert not [e for e in TEMP_EDGES if e[0] == "uxui_cli/release_builder.py"]
    # Story 1.6b removed the last importer (`lifecycle`): `init` takes the payload from `frameworkdata`.
    assert [e for e in TEMP_EDGES if e[1] == "uxui_cli/release_builder.py"] == []


# --- AC 4: same Envelope and same build output ------------------------------------------------

def test_story_1_2c_verify_package_envelope_keeps_alpha1_fields(capsys: pytest.CaptureFixture[str]) -> None:
    env, code = _cli_json(["verify", "--package", "--json"], capsys)
    # Story 3.4b (AD-5): every verify Envelope adds `conformanceGaps`; Verify gói has no gap, so it is empty.
    # Story 3.3 (AD-4): `runtimeTrust` is in every verify Envelope; Verify gói reads no consumer Runtime, so null.
    assert set(env) == ALPHA1_ENVELOPE_KEYS | {"conformanceGaps", "runtimeTrust"} and env["conformanceGaps"] == []
    assert env["runtimeTrust"] is None
    assert code == 0 and env["version"] == VERSION
    assert set(env["result"]) == ALPHA1_RESULT_KEYS and "contrastDetail" not in env["result"]
    assert set(env["result"]["environment"]) == {"python", "os", "implementation"}
    assert "cwd" in env["environment"]


# The old-vs-new byte identity of the release build (AC 4) and the pre/post Envelopes are compared in
# tests/test_story_parity_epic1.py (pre-story clone vs story-commit clone, Epic 1 review M4).


def test_story_1_2c_check_manifest_matches_alpha1_text(tmp_path: Path) -> None:
    tree = release.populate_distribution(ROOT, tmp_path / "c", kind="consumer", version=VERSION)
    assert release.check_manifest(tree, version=VERSION)["kind"] == "consumer"
    with pytest.raises(InvalidError, match="^Manifest version mismatch$"):
        release.check_manifest(tree, version="9.9.9")
    (tree / "README.md").write_text("changed\n", encoding="utf-8")
    with pytest.raises(InvalidError, match="^Manifest file list or SHA-256 mismatch$"):
        release.check_manifest(tree, version=VERSION)


def test_story_1_2c_kernel_equivalents_of_tools_common_helpers(tool) -> None:
    from uxui_cli.kernel import list_files, platform_info

    common = tool("common")
    assert list_files(ROOT / "tokens") == common.files(ROOT / "tokens")
    assert platform_info() == common.environment()


def test_story_1_2c_verify_package_resolves_the_root_it_is_given() -> None:
    # alpha.1 always used a resolved ROOT; an unresolved root ("..", /var vs /private/var) must not fail links.
    assert release.verify_package(ROOT / "tokens" / "..", version=VERSION)["status"] == "PASS"
