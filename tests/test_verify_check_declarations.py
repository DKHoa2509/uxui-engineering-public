"""Story 6.1 (FR-21, FR-22; AD-10, AD-5): Checks consume facts and declare themselves in their own module.

- AC 2: each Check declares, in its module, a kebab-case ID, its Rule IDs and the fact kinds it uses; this replaces
  the Story 3.6 table; the manual count retains its baseline plus explicit catalog changes; Checks run by it.
- AC 3: a Check whose Rule ID the opened Runtime lacks is `NOT_RUN` / `RULE_NOT_IN_RUNTIME`, the others still run;
  the run is never `PASS` (`PARTIAL`, exit 0, exit 3 with `--release`).
- AC 4: the Issues (`ruleId`, `file`, `line`, `column`, `message`, plus `checkId`, `snippet`, `fingerprint`) of verify
  on both Reference consumers, as staged and with the fixed CSS/HTML samples added, equal the ones recorded before the
  change (`tests/fixtures/verify_facts/issues-before-story-6-1.json`, captured with the code at 34e59e6).
"""
from __future__ import annotations

import ast
import importlib
import json
import shutil
import subprocess
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pytest

from tests.regression import build_fixtures
from tests.story_parity.frontend_architecture import ARC_IDS
from tests.verify_facts.golden import SAMPLE_FILES, SAMPLES
from uxui_cli.frameworkdata import build_init_lock, installed_runtime_digest, lock_file, manifest_sha256, write_lock
from uxui_cli.main import main
from uxui_cli.verify import fingerprint_issues
from uxui_cli.verify import FACT_KINDS, HTML_FACT_KINDS, RULE_NOT_IN_RUNTIME, VERIFY_CHECKS, CheckContext, CheckDecl, Diagnostic, Fact

ROOT = Path(__file__).resolve().parents[1]
VERIFY_DIR = ROOT / "uxui_cli" / "verify"
CHECKS_DIR = VERIFY_DIR / "checks"
CHECK_REGISTRY_TARGET = "uxui_cli.verify.checks.VERIFY_CHECKS"
BEFORE = json.loads((SAMPLES / "issues-before-story-6-1.json").read_text(encoding="utf-8"))
CONSUMERS = ("enterprise", "marketing")
# `consumer_config.py` named `FND-001` as the only Rule of the alpha.1 exception register (Story 6.9: the register
# checks Rules against the Check registry and the Runtime's Rule index instead); kept allowed, not a Check mapping.
RULE_LITERAL_ALLOWED = {"consumer_config.py"}
MISSING_RULE = "ZZZ-999"  # a Rule ID no Runtime has
RAW_COLOR_CSS = ".x { color: #ff0000; }\n"
# Story 6.5: the element Checks; `Missing image alt` moved from `html-document` to `img-alt` (message unchanged).
STORY_6_5_CHECKS = ["img-alt", "click-non-interactive"]
SWEEP_CHECK = "raw-literal-sweep"  # Story 6.9b
SAMPLE_SWEEP_PLACES = [("src/sample.html", 6, 19), ("src/sample.html", 19, 42)]  # `color:red` in `<style>`, `style=`
STORY_7_3B_CHECKS = ["class-contrast", "declaration-contrast"]  # A11Y-001 per element and per CSS rule
STORY_7_3B_RULES = {"A11Y-001"}
# alpha.11 (feedback on alpha.10): what a phone shows, one Check per Rule; four of the Rules had no static Check.
PHONE_CHECKS = {"viewport-height": "RSP-003", "select-appearance": "CMP-004",
                "field-border": "FND-003", "control-name": "A11Y-005",  # `field-border`: feedback on alpha.11
                "hover-action": "A11Y-002"}
PHONE_RULES = {"RSP-003", "CMP-004", "A11Y-002", "FND-003"}
ALPHA13_RULES = {"FND-007"}  # `html-document`: themes and modes of a page
ALPHA11_MANUAL_RULES = {"RSP-006", "RSP-007", "RSP-008", "CMP-008", "FND-008", "FND-009", "NAV-004", "CNT-005",
                        "CMP-009", "INT-006", "RSP-012", "ENT-005"}  # the last four: after alpha.11
MOVED_MESSAGE = "Missing image alt"
GONE_IN_ALPHA_13 = ("Inline ", "External/active resource", "Missing path: ", "HTML mode not declared: None")
MODE_MESSAGES = ("Scope requires ", "HTML mode not declared: ")
READ_SINCE_ALPHA_13 = ("@font-feature-values",)
# Story 6.6: a local `@import` is read (no Issue); the sample's `@import url("theme.css")` Issue is gone, nothing else.
LOCAL_IMPORT_SNIPPET = '@import url("theme.css")'
# Audit 2026-12-22 item 29: an at-rule that is not read is named; only an `@import` keeps the message about imports.
UNSUPPORTED_AT_RULE_MESSAGE = "Unsupported at-rule in CSS adapter; @import must be a local HTML link"
UNSUPPORTED_AT_RULE_NAMED = "Unsupported at-rule {} in CSS adapter; its content was not checked"
# Story 6.9 (audit CT-20): structural lengths (`1px`, `-1px`; `0` and `100%` never were Issues) are no raw-length Issue.
RAW_LENGTH_MESSAGE = "Raw design length; token or reviewed structural exception required"
STRUCTURAL_LITERALS = ("1px", "-1px")


@pytest.fixture(scope="module")
def fixtures(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return build_fixtures(ROOT, tmp_path_factory.mktemp("s61"))[1]


def _verify(capsys: pytest.CaptureFixture[str], repo: Path, *argv: str) -> tuple[int, dict[str, Any]]:
    code = main(["verify", "--project", str(repo), *argv, "--json"])
    env: dict[str, Any] = json.loads(capsys.readouterr().out)
    assert env["exitCode"] == code
    return code, env


def _release_repo(src: Path, dest: Path) -> Path:
    """A copy that `verify --release` can certify: git root, approved config, Lock of its Runtime."""
    repo = Path(shutil.copytree(src, dest))
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True, capture_output=True)
    cfg = json.loads((repo / "design.config.json").read_text(encoding="utf-8"))
    (repo / "design.config.json").write_text(json.dumps({**cfg, "status": "approved"}, indent=2) + "\n", encoding="utf-8")
    vendor = repo / "vendor" / "rulebook"
    version = json.loads((vendor / "MANIFEST.json").read_text(encoding="utf-8"))["version"]
    write_lock(lock_file(repo), build_init_lock(version, hosts=[], asset_name="verify-fixture", asset_sha256=None,
                                                manifest_sha256=manifest_sha256(vendor),
                                                runtime_digest=installed_runtime_digest(vendor)))
    return repo


def _with_missing_rule(check: CheckDecl) -> CheckDecl:
    return CheckDecl(check.check_id, (*check.rule_ids, MISSING_RULE), check.fact_kinds, check.run)


# --- AC 2: declarations -------------------------------------------------------------------------------------------

def test_story_6_1_each_check_is_declared_in_its_own_module() -> None:
    # Story 6.5 adds `img-alt` and `click-non-interactive`.
    assert [c.check_id for c in VERIFY_CHECKS] == ["css-design-values", "html-document", *STORY_6_5_CHECKS, SWEEP_CHECK,
                                                   *STORY_7_3B_CHECKS, *PHONE_CHECKS]
    assert {c.check_id: c.rule_ids for c in VERIFY_CHECKS} == {"css-design-values": ("FND-001",),
                                                                "html-document": ("A11Y-005", "FND-007"),
                                                                **{c: ("A11Y-005",) for c in STORY_6_5_CHECKS},
                                                                SWEEP_CHECK: ("FND-001",),
                                                                **{c: ("A11Y-001",) for c in STORY_7_3B_CHECKS},
                                                                **{c: (r,) for c, r in PHONE_CHECKS.items()}}
    for check in VERIFY_CHECKS:
        module = importlib.import_module(check.run.__module__)
        assert module.CHECK is check, check.check_id  # the declaration sits beside the code that runs it
        assert module.__name__.startswith("uxui_cli.verify.checks.")
        assert check.fact_kinds and set(check.fact_kinds) <= set(FACT_KINDS)
        assert check.tier == "static"


def test_story_6_1_no_other_check_to_rule_table_in_verify() -> None:
    """`CheckDecl(...)` is only built in a Check module, and no Rule ID literal sits outside one (Story 3.6 table gone)."""
    assert not (VERIFY_DIR / "checks.py").exists()
    check_modules = {p for p in CHECKS_DIR.glob("*.py") if p.name not in ("__init__.py", "declaration.py", "element_issue.py",
                                                                     "contrast_use.py", "contrast_ancestors.py",
                                                                     "class_worlds.py")}  # shared
    for path in sorted(VERIFY_DIR.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
                 and n.func.id == "CheckDecl"]
        literals = [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and n.value in ("FND-001", "A11Y-005")]
        if path in check_modules:
            assert len(calls) == 1, path.name
        else:
            assert not calls and (not literals or path.name in RULE_LITERAL_ALLOWED), path.name


def test_story_6_1_invalid_declarations_are_refused() -> None:
    run = VERIFY_CHECKS[0].run
    for bad in (("Bad_ID", ("FND-001",), frozenset({"declaration"})), ("ok", (), frozenset({"declaration"})),
                ("ok", ("FND-001",), frozenset()), ("ok", ("FND-001",), frozenset({"selector"}))):
        with pytest.raises(ValueError):
            CheckDecl(*bad, run)


@pytest.mark.parametrize("consumer", CONSUMERS)
def test_story_6_1_rules_not_statically_checked_unchanged_on_reference_consumers(
        fixtures: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], consumer: str) -> None:
    _code, env = _verify(capsys, Path(shutil.copytree(fixtures / consumer, tmp_path / consumer)))
    before = BEFORE[f"{consumer}/as-is"]
    # Story 7.3b: `A11Y-001` gets its first per-file Checks.
    # Alpha.4+ adds six manual architecture reviews, never six new static checks.
    static_ids = {rid for check in VERIFY_CHECKS if check.tier == "static" for rid in check.rule_ids}
    assert len(ARC_IDS) == 6 and static_ids.isdisjoint(ARC_IDS) and static_ids.isdisjoint(ALPHA11_MANUAL_RULES)
    old_manual = before["rulesNotStaticallyChecked"] - len(STORY_7_3B_RULES)
    assert env["rulesNotStaticallyChecked"] == (old_manual + len(ARC_IDS) - len(PHONE_RULES) - len(ALPHA13_RULES)
                                                 + len(ALPHA11_MANUAL_RULES)) == 137
    assert env["checksRun"] == [*before["checksRun"], *STORY_6_5_CHECKS, SWEEP_CHECK, *STORY_7_3B_CHECKS,
                                 *PHONE_CHECKS]
    assert env["status"] == before["status"] == "PASS"


def test_story_6_1_checks_run_by_their_declaration(
        fixtures: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch) -> None:
    """A Check gets only the fact kinds it declares, only on files whose adapter emits them."""
    seen: list[tuple[str, tuple[str, ...]]] = []

    def record(facts: Sequence[Fact], diagnostics: Sequence[Diagnostic], ctx: CheckContext) -> list[dict[str, Any]]:
        seen.append((ctx.path.suffix, tuple(sorted({f.kind for f in facts}))))
        return []

    probe = CheckDecl("class-token-probe", ("FND-001",), frozenset({"class_token"}), record)
    monkeypatch.setattr(CHECK_REGISTRY_TARGET, (*VERIFY_CHECKS, probe))
    repo = Path(shutil.copytree(fixtures / "enterprise", tmp_path / "probe"))
    shutil.copy(SAMPLES / "sample.html", repo / "src" / "sample.html")
    _code, env = _verify(capsys, repo)
    # Story 6.3: also on the JSX adapter's `src/app.js`; Story 6.6: on CSS files (`@apply` classes; none here)
    assert seen and {suffix for suffix, _ in seen} == {".html", ".js", ".css"}
    assert ("class_token",) in [kinds for _, kinds in seen] and all(k in {(), ("class_token",)} for _, k in seen)
    assert "class-token-probe" in env["checksRun"] and "class_token" in HTML_FACT_KINDS


# --- AC 3: RULE_NOT_IN_RUNTIME ------------------------------------------------------------------------------------

@pytest.mark.parametrize("release", [False, True])
def test_story_6_1_check_with_rule_not_in_runtime_is_not_run_and_run_is_partial(
        fixtures: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch,
        release: bool) -> None:
    css, html = VERIFY_CHECKS[:2]  # Story 6.5: the element Checks are left out of these registries
    monkeypatch.setattr(CHECK_REGISTRY_TARGET, (css, _with_missing_rule(html)))
    repo = _release_repo(fixtures / "enterprise", tmp_path / "partial")
    code, env = _verify(capsys, repo, *(["--release"] if release else []))
    assert (env["status"], env["reasonCode"], code) == ("PARTIAL", RULE_NOT_IN_RUNTIME, 3 if release else 0), env
    assert env["reasonCodes"] == [RULE_NOT_IN_RUNTIME] and env["certifiesFullRepo"] is False
    assert env["checksRun"] == ["css-design-values"] and env["issues"] == []


def test_story_6_1_other_checks_still_run_when_one_is_not_run(
        fixtures: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch) -> None:
    css, html = VERIFY_CHECKS[:2]  # Story 6.5: the element Checks are left out of these registries
    monkeypatch.setattr(CHECK_REGISTRY_TARGET, (css, _with_missing_rule(html)))
    repo = Path(shutil.copytree(fixtures / "enterprise", tmp_path / "others"))
    (repo / "src" / "raw.css").write_text(RAW_COLOR_CSS, encoding="utf-8")
    shutil.copy(SAMPLES / "sample.html", repo / "src" / "sample.html")  # HTML Issues the skipped Check would give
    code, env = _verify(capsys, repo)
    assert {i["checkId"] for i in env["issues"]} == {"css-design-values"}
    assert (code, env["status"], env["reasonCode"]) == (1, "FAIL", None)
    assert RULE_NOT_IN_RUNTIME in env["reasonCodes"] and env["checksRun"] == ["css-design-values"]


# --- AC 4: same Issues as before the change -----------------------------------------------------------------------

@pytest.mark.parametrize("variant", ["as-is", "with-sample"])
@pytest.mark.parametrize("consumer", CONSUMERS)
def test_story_6_1_reference_consumer_issues_identical_to_before(
        fixtures: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], consumer: str, variant: str) -> None:
    repo = Path(shutil.copytree(fixtures / consumer, tmp_path / consumer))
    if variant == "with-sample":
        for name in SAMPLE_FILES[:2]:  # the CSS and HTML samples recorded before Story 6.1 (not Story 6.3's)
            shutil.copy(SAMPLES / name, repo / "src" / name)
    _code, env = _verify(capsys, repo)
    before = BEFORE[f"{consumer}/{variant}"]
    keys = ("ruleId", "checkId", "file", "line", "column", "message", "snippet", "fingerprint")
    recorded = _after_alpha_13(_after_item_29(_after_story_6_6(before["issues"])))
    expected = _after_story_6_5(_after_story_6_9(recorded, repo))
    specialized = [i for i in env["issues"] if i["checkId"] != SWEEP_CHECK]
    assert [{k: i.get(k) for k in keys} for i in specialized] == expected
    # Story 6.9b: the sweep reads what no Source adapter reads (the `<style>` element, the HTML `style` attribute)
    swept = [(i["file"], i["line"], i["column"]) for i in env["issues"] if i["checkId"] == SWEEP_CHECK]
    assert swept == (SAMPLE_SWEEP_PLACES if variant == "with-sample" else [])
    assert env["status"] == before["status"]
    assert len(before["issues"]) > 50 if variant == "with-sample" else before["issues"] == []


def _after_story_6_6(issues: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The recorded Issues without the local `@import` one (Story 6.6 reads it); fingerprints are recomputed after."""
    return [i for i in issues if i["snippet"] != LOCAL_IMPORT_SNIPPET]


def _after_item_29(issues: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The recorded Issues with the at-rule named in the message (the snippet, so the fingerprint, stays)."""
    def renamed(i: dict[str, Any]) -> dict[str, Any]:
        if i["message"] != UNSUPPORTED_AT_RULE_MESSAGE or i["snippet"].startswith("@import"):
            return i
        return {**i, "message": UNSUPPORTED_AT_RULE_NAMED.format(i["snippet"].split()[0])}
    return [renamed(i) for i in issues]


def _after_alpha_13(issues: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The recorded Issues with what plan alpha.13 1b and 1d changed: a page's inline code, external links and links without
    a file are no Issue, a mode attribute that is not there is told once, modes are `FND-007`; known at-rules are read."""
    kept = [i for i in issues if not i["message"].startswith(GONE_IN_ALPHA_13)
            and i["snippet"].split(" ")[0] not in READ_SINCE_ALPHA_13]
    kept = [{**i, "ruleId": "FND-007"} if i["message"].startswith(MODE_MESSAGES) else i for i in kept]
    page = iter(sorted((i for i in kept if i["checkId"] == "html-document"), key=lambda i: (
        i["ruleId"] == "FND-007", not i["message"].startswith("Duplicate ID "), i["line"])))  # IDs first, modes last
    return [next(page) if i["checkId"] == "html-document" else i for i in kept]


def _after_story_6_9(issues: list[dict[str, Any]], repo: Path) -> list[dict[str, Any]]:
    """The recorded Issues without the raw-length ones on a structural length (read at their line and column)."""
    def literal(i: dict[str, Any]) -> str:
        line = (repo / i["file"]).read_text(encoding="utf-8").splitlines()[i["line"] - 1]
        rest = line[i["column"] - 1:]
        return rest[:len(rest) - len(rest.lstrip("-.0123456789abcdefghijklmnopqrstuvwxyz%"))]
    return [i for i in issues if not (i["message"] == RAW_LENGTH_MESSAGE and literal(i) in STRUCTURAL_LITERALS)]


def _after_story_6_5(issues: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The recorded Issues as Story 6.5 reports them: `Missing image alt` comes from `img-alt` (same message, new
    `checkId`), after the `html-document` Issues of its file (Checks run in registry order per file). AD-12
    occurrences are counted per (Rule, Check, file, snippet), so an `html-document` Issue that shared its element's
    snippet with the moved one gets occurrence 1 instead of 2: fingerprints are recomputed per file. Nothing else."""
    out: list[dict[str, Any]] = []
    for rel in dict.fromkeys(i["file"] for i in issues):
        mine = [{k: v for k, v in i.items() if k != "fingerprint"} for i in issues if i["file"] == rel]
        kept = [i for i in mine if i["message"] != MOVED_MESSAGE]
        moved = [{**i, "checkId": STORY_6_5_CHECKS[0]} for i in mine if i["message"] == MOVED_MESSAGE]
        out += [{k: i[k] for k in sorted(i)} for i in fingerprint_issues(kept + moved)]
    return out
