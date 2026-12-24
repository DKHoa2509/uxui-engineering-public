"""Story 6.3 (FR-22; AD-2, AD-5, AD-11): verify runs on a Reference consumer with JSX/TSX/JS files.

Each fixture is a copy of the staged Reference consumer `enterprise` (`src/app.css`, `src/app.js`, `src/index.html`,
clean: `PASS`) with the AC's file added. Until Story 6.2 a project needs its HTML page (`REQUIRED_ADAPTER_EMPTY`).
- AC 2: raw color and length in a `.tsx` `style` object give `FND-001` Issues (file, line, ruleId, checkId).
- AC 3: `export type * from './x'` and a raw color inside the error region give `PARSE_ERROR_RECOVERED`, `PARTIAL`
  (exit 0; `--release` exit 3), counted in `partiallyCheckedFiles`.
- AC 4: a `.mjs` with an unclosed bracket is `PARTIAL` without a syntax Issue (Story 3.1's copy is in
  `test_verify_js_syntax.py`).
- AC 5 (dependency): the parser blocked at import gives `.tsx` `NOT_RUN` / `ADAPTER_DEPENDENCY_MISSING`, the CSS is
  still checked, the run `PARTIAL`, never `PASS`.
- AC 6: dynamic class/style gives `CLASS_EXPRESSION_UNANALYZED` with `unanalyzedClassExpressions`; `src/legacy/Widget.js`
  counts 2; a `.js` style object gives `FND-001`; no fixture of the group gives `PASS`.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from tests.regression import build_fixtures
from uxui_cli.config import convert_config
from uxui_cli.frameworkdata import build_init_lock, installed_runtime_digest, lock_file, manifest_sha256, write_lock
from uxui_cli.kernel import verify_envelope_errors
from uxui_cli.verify import clear_parser_cache, envelope_to_sarif, run_verify

ROOT = Path(__file__).resolve().parents[1]
RAW_RULE = "FND-001"
CSS_CHECK = "css-design-values"
PARSE_ERROR_RECOVERED = "PARSE_ERROR_RECOVERED"
CLASS_EXPRESSION_UNANALYZED = "CLASS_EXPRESSION_UNANALYZED"
ADAPTER_DEPENDENCY_MISSING = "ADAPTER_DEPENDENCY_MISSING"
EXIT_OK = 0
EXIT_NOT_PASSING_RELEASE = 3
AC2_TSX = ("export const A = () => (\n"
           "  <div style={{ color: '#123456', padding: 13 }} className=\"p-4 text-[11px]\" />\n"
           ");\n")
LEGACY_WIDGET = "export const Widget = ({ cls, box }) => <div className={cls} style={box} />;\n"


@pytest.fixture(scope="module")
def enterprise(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return build_fixtures(ROOT, tmp_path_factory.mktemp("s63"))[1] / "enterprise"


@pytest.fixture
def blocked_parser(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """The parser modules cannot be imported (`None` in `sys.modules` makes `import` raise ImportError)."""
    clear_parser_cache()
    monkeypatch.setitem(sys.modules, "tree_sitter", None)
    monkeypatch.setitem(sys.modules, "tree_sitter_typescript", None)
    yield
    clear_parser_cache()


def _project(enterprise: Path, tmp_path: Path, files: dict[str, str]) -> Path:
    repo = tmp_path / "repo"
    shutil.copytree(enterprise, repo)
    # Story 6.2 (AD-9): `.tsx`/`.jsx` are read only by an App scope whose `adapters` lists the JSX/TSX adapter, which
    # the alpha.1 config format (`schemaVersion` 1: `adapters` is `["css-html"]`) cannot name: the R2 format can.
    config = repo / "design.config.json"
    converted = convert_config(json.loads(config.read_text(encoding="utf-8")))[0]
    config.write_text(json.dumps({**converted, "adapters": ["css-html", "jsx"]}, indent=2) + "\n", encoding="utf-8")
    for rel, text in files.items():
        path = repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
    return repo


def _release_ready(repo: Path) -> None:
    """`--release` needs the git root, an approved config and a Lock pinning the staged Runtime (Story 3.4a)."""
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True, capture_output=True)
    config = repo / "design.config.json"
    config.write_text(json.dumps({**json.loads(config.read_text(encoding="utf-8")), "status": "approved"}, indent=2)
                      + "\n", encoding="utf-8")
    vendor = repo / "vendor" / "rulebook"
    version = json.loads((vendor / "MANIFEST.json").read_text(encoding="utf-8"))["version"]
    write_lock(lock_file(repo), build_init_lock(version, hosts=[], asset_name="verify-fixture", asset_sha256=None,
                                                manifest_sha256=manifest_sha256(vendor),
                                                runtime_digest=installed_runtime_digest(vendor)))


def _verify(repo: Path, *, release: bool = False) -> tuple[dict[str, Any], int]:
    if release and not (repo / ".git").exists():
        _release_ready(repo)
    env, code = run_verify(repo, release=release)
    assert verify_envelope_errors(env) == [], env
    assert env["exitCode"] == code
    return env, code


def _partial(env: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {p["file"]: p for p in env["partialFiles"]}


# --- AC 2 -----------------------------------------------------------------------------------------------------

def test_story_6_3_raw_values_in_tsx_style_give_fnd_001(enterprise: Path, tmp_path: Path) -> None:
    repo = _project(enterprise, tmp_path, {"src/Card.tsx": AC2_TSX})
    env, code = _verify(repo)
    assert (env["status"], code) == ("FAIL", 1)
    hits = [(i["file"], i["line"], i["ruleId"], i["checkId"]) for i in env["issues"]]
    assert ("src/Card.tsx", 2, RAW_RULE, CSS_CHECK) in hits
    assert {i["file"] for i in env["issues"]} == {"src/Card.tsx"}
    # `#123456` and `13px`; Story 6.4: `text-[11px]` too; Story 6.7: `p-4` (Tailwind default spacing, raw) too
    assert len([h for h in hits if h[0] == "src/Card.tsx"]) == 4
    assert env["filesByAdapter"]["jsx"] == ["src/Card.tsx", "src/app.js"]
    assert env["checksRun"] == ["css-design-values", "html-document", "img-alt", "click-non-interactive",  # Story 6.5
                                "raw-literal-sweep",  # Story 6.9b
                                "class-contrast", "declaration-contrast",  # Story 7.3b
                                "viewport-height", "select-appearance", "control-name", "hover-action",  # alpha.11
                                "hidden-text-room"]
    assert env["partiallyCheckedFiles"] == 0 and env["partialFiles"] == []


# --- AC 3 -----------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("text", [
    "export const broken = @@@;\nexport const A = () => <div className=\"flex\" />;\n",
    "export const A = () => <div className=\"flex\" />;\nconst broken = { color: '#123456' ) ;\n",
], ids=["unsupported-syntax", "raw-color-in-error-region"])
def test_story_6_3_recovered_parse_error_makes_the_run_partial(enterprise: Path, tmp_path: Path, text: str) -> None:
    repo = _project(enterprise, tmp_path, {"src/A.tsx": text})
    env, code = _verify(repo)
    if "#123456" in text:  # Story 6.9b: the sweep lexer still reads the literal in the error region
        assert (env["status"], [i["checkId"] for i in env["issues"]]) == ("FAIL", [SWEEP_CHECK])
        assert PARSE_ERROR_RECOVERED in env["reasonCodes"] and env["partiallyCheckedFiles"] == 1
        return
    assert (env["status"], code, env["issues"]) == ("PARTIAL", EXIT_OK, [])
    assert env["reasonCodes"] == [PARSE_ERROR_RECOVERED] and env["reasonCode"] == PARSE_ERROR_RECOVERED
    assert env["partiallyCheckedFiles"] == 1
    assert _partial(env)["src/A.tsx"]["status"] == "PARTIAL"
    assert _partial(env)["src/A.tsx"]["reasonCode"] == PARSE_ERROR_RECOVERED
    env, code = _verify(repo, release=True)
    assert (env["status"], code) == ("PARTIAL", EXIT_NOT_PASSING_RELEASE)


# --- AC 4 -----------------------------------------------------------------------------------------------------

def test_story_6_3_mjs_with_unclosed_bracket_is_partial_and_original_keeps_its_status(
        enterprise: Path, tmp_path: Path) -> None:
    original, _ = _verify(enterprise)
    assert original["status"] == "PASS" and original["warnings"] == []
    repo = _project(enterprise, tmp_path, {"src/broken.mjs": "export function f() {\n  return [1, 2;\n"})
    env, code = _verify(repo)
    assert (env["status"], code, env["issues"], env["warnings"]) == ("PARTIAL", EXIT_OK, [], [])
    assert _partial(env)["src/broken.mjs"]["reasonCodes"] == [PARSE_ERROR_RECOVERED]


# --- AC 5: parser missing ------------------------------------------------------------------------------------

def test_story_6_3_missing_parser_gives_not_run_tsx_and_partial_run(
        enterprise: Path, tmp_path: Path, blocked_parser: None) -> None:
    repo = _project(enterprise, tmp_path, {"src/Card.tsx": AC2_TSX})
    for release, exit_code in ((False, EXIT_OK), (True, EXIT_NOT_PASSING_RELEASE)):
        env, code = _verify(repo, release=release)
        assert (env["status"], code) == ("PARTIAL", exit_code)
        assert env["reasonCodes"] == [ADAPTER_DEPENDENCY_MISSING]
        not_run = {n["file"]: n for n in env["notRunFiles"]}
        assert set(not_run) == {"src/Card.tsx", "src/app.js"}
        assert {(n["status"], n["reasonCode"]) for n in not_run.values()} == {("NOT_RUN", ADAPTER_DEPENDENCY_MISSING)}
        assert env["filesByAdapter"]["css"] == ["src/app.css"] and env["filesByAdapter"]["jsx"] == []
        assert "src/app.css" in env["checkedFiles"] and "src/Card.tsx" not in env["checkedFiles"]


def test_story_6_3_missing_parser_with_a_raw_css_value_still_fails(
        enterprise: Path, tmp_path: Path, blocked_parser: None) -> None:
    repo = _project(enterprise, tmp_path, {"src/Card.tsx": AC2_TSX, "src/raw.css": ".x { color: #123456; }\n"})
    env, code = _verify(repo)
    assert (env["status"], code) == ("FAIL", 1)
    assert ADAPTER_DEPENDENCY_MISSING in env["reasonCodes"]


# --- AC 6: dynamic class and style ---------------------------------------------------------------------------

DYNAMIC_FIXTURES = {
    "template": "export const A = ({ c }) => <div className={`flex ${c}`} />;\n",
    "variable": "export const A = ({ cls }) => <div className={cls} />;\n",
    "concat": "export const A = ({ cls }) => <div className={'flex ' + cls} />;\n",
    "spread": "export const A = (props) => <div {...props} />;\n",
    "style-variable": "const box = { color: '#ff0000' };\nexport const A = () => <div style={box} />;\n",
    "style-member": "export const A = ({ theme }) => <div style={{ color: theme.danger }} />;\n",
    "styled-substitution": "export const S = styled.div`color: ${p => p.c};`;\n",
    "fill-variable": "export const A = ({ c }) => <path fill={c} />;\n",
    "icon-class-name": "export const A = () => <Icon iconClassName=\"bg-[#123456]\" />;\n",
    "class-names": "export const A = () => <C classNames={{ root: 'x' }} />;\n",
}
SWEPT_DYNAMIC = {"style-variable", "icon-class-name"}  # Story 6.9b: they hold a raw literal the sweep reads
SWEEP_CHECK = "raw-literal-sweep"


@pytest.mark.parametrize("name", sorted(DYNAMIC_FIXTURES))
def test_story_6_3_unanalyzed_expression_makes_the_file_and_run_partial(
        enterprise: Path, tmp_path: Path, name: str) -> None:
    # Story 6.4: the static file's classes set no design value (`text-[11px]` would be an Issue, `p-4` unresolved).
    repo = _project(enterprise, tmp_path, {"src/A.tsx": DYNAMIC_FIXTURES[name], "src/Static.tsx": AC2_TSX.replace(
        "style={{ color: '#123456', padding: 13 }} ", "").replace("p-4 text-[11px]", "flex items-center")})
    env, code = _verify(repo)
    if name in SWEPT_DYNAMIC:  # Story 6.9b: a literal the JSX adapter does not read is a sweep Issue
        assert [(i["file"], i["checkId"]) for i in env["issues"]] == [("src/A.tsx", SWEEP_CHECK)]
        assert env["status"] == "FAIL"
    else:
        assert (env["status"], code) == ("PARTIAL", EXIT_OK), env["issues"]
    entry = _partial(env)["src/A.tsx"]
    assert (entry["reasonCode"], entry["unanalyzedClassExpressions"]) == (CLASS_EXPRESSION_UNANALYZED, 1)
    assert "src/Static.tsx" not in _partial(env)  # static class strings only: 0, fully checked
    assert env["unanalyzedClassExpressions"] == 1 and env["partiallyCheckedFiles"] == 1
    assert env["reasonCodes"] == [CLASS_EXPRESSION_UNANALYZED]


@pytest.mark.parametrize("text", [
    "export const T = css`color: #ff0000;`;\n",
    "export const A = () => <path fill=\"#f00\" stroke=\"#0f0\" />;\n",
    "export const A = () => <div class=\"p-4\" style={{ color: '#ff0000' }} />;\n",
], ids=["css-template", "fill-stroke", "class-and-style"])
def test_story_6_3_literal_values_give_fnd_001(enterprise: Path, tmp_path: Path, text: str) -> None:
    repo = _project(enterprise, tmp_path, {"src/A.tsx": text})
    env, code = _verify(repo)
    assert (env["status"], code) == ("FAIL", 1)
    assert {(i["file"], i["ruleId"]) for i in env["issues"]} == {("src/A.tsx", RAW_RULE)}


def test_story_6_3_legacy_widget_js_counts_two_unanalyzed_expressions(enterprise: Path, tmp_path: Path) -> None:
    repo = _project(enterprise, tmp_path, {"src/legacy/Widget.js": LEGACY_WIDGET})
    env, code = _verify(repo)
    assert (env["status"], code) == ("PARTIAL", EXIT_OK)
    entry = _partial(env)["src/legacy/Widget.js"]
    assert (entry["reasonCode"], entry["unanalyzedClassExpressions"]) == (CLASS_EXPRESSION_UNANALYZED, 2)
    assert env["partiallyCheckedFiles"] == 1 and env["unanalyzedClassExpressions"] == 2


@pytest.mark.parametrize("suffix", [".js", ".mjs", ".cjs", ".jsx"])
def test_story_6_3_style_object_in_js_gives_fnd_001(enterprise: Path, tmp_path: Path, suffix: str) -> None:
    repo = _project(enterprise, tmp_path, {f"src/W{suffix}": "export const W = () => <div style={{ color: '#ff0000' }} />;\n"})
    env, code = _verify(repo)
    assert (env["status"], code) == ("FAIL", 1)
    assert [(i["file"], i["ruleId"], i["checkId"]) for i in env["issues"]] == [(f"src/W{suffix}", RAW_RULE, CSS_CHECK)]


def test_story_6_3_sarif_lists_partial_and_not_run_files(enterprise: Path, tmp_path: Path) -> None:
    repo = _project(enterprise, tmp_path, {"src/legacy/Widget.js": LEGACY_WIDGET})
    env, code = _verify(repo)
    notes = envelope_to_sarif(env, code)["runs"][0]["invocations"][0]["toolExecutionNotifications"]
    listed = [(n["properties"]["list"], n["properties"]["file"], n["descriptor"]["id"]) for n in notes
              if "list" in n.get("properties", {})]
    assert listed == [("partialFiles", "src/legacy/Widget.js", CLASS_EXPRESSION_UNANALYZED)]
