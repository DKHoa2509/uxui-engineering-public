"""Story 3.6 (FR-12; AD-5, AD-9, AD-10; audit TP-14): every verify Envelope describes what the run checked.

- AC 1: `filesByAdapter`, `unsupportedFiles`, `checksRun`, `checksDisabled`, `checksNotApplicable`,
  `baselinedIssueCount`, `conformanceGaps`, `bridgedTokenUsageCount`, `reasonCodes`, `reasonCode`; no Profile
  takes a Check out (AD-9); a `.tsx` file in `sourceRoots` is `NOT_RUN` / `UNSUPPORTED_SOURCE_FILE` with every field.
- AC 2: `rulesNotStaticallyChecked`, recomputed here from the Rule index; the AD-5 sentence in `verify/CLAUDE.md`
  and in the Envelope schema; a value above 0 does not change the status.
- AC 3: the Envelope is valid against the kernel schema and keeps every alpha.1 field (name, JSON type, place).
`--redact-paths` (AC 4, MV-20) is in `tests/test_verify_redact_paths.py`. AC 5 (`runtimeVersion` of the Runtime,
`RUNTIME_OLDER_THAN_CLI`, `RUNTIME_UNSUPPORTED`) waits for the Trust catalog (Stories 2.10b, 3.3).
"""
from __future__ import annotations

import json
import re
import shutil
from pathlib import Path
from typing import Any

import pytest

from tests.regression import build_fixtures
from tests.scope_git_repos import committed_copy
from uxui_cli.kernel import verify_envelope_errors, verify_envelope_schema
from uxui_cli.main import main
from uxui_cli.verify import CSS_FACT_KINDS, VERIFY_CHECKS, CheckDecl, run_verify

CHECK_REGISTRY_TARGET = "uxui_cli.verify.checks.VERIFY_CHECKS"  # the registry `checks.registry()` reads

ROOT = Path(__file__).resolve().parents[1]
STORY_5_4_FIELDS = ("appScope", "appScopes", "outOfScopeAppScopes", "uncoveredUiFileCount", "detectedProfiles", "profileDetection")
DESCRIPTION_FIELDS = ("filesByAdapter", "checksRun", "checksDisabled", "checksNotApplicable", "baselinedIssueCount",
                      "bridgedTokenUsageCount", "rulesNotStaticallyChecked")
STORY_6_3_FIELDS = ("partiallyCheckedFiles", "unanalyzedClassExpressions", "partialFiles", "notRunFiles")
STORY_6_2_FIELDS = ("excludedFileCount",)
# Story 7.3a: no App scope uses the Token bridge, so `token-contrast` is not applicable.
NO_BRIDGE = [{"checkId": "token-contrast", "reason": "token-bridge-not-in-use"}]
CONTRAST_FIELDS = ("contrastPairsEvaluated", "contrastPairsNotEvaluated", "contrastIssueCount", "tokenContrast",  # 7.3a
                   "classContrastNotEvaluated")  # Story 7.3b
STORY_6_4_FIELDS = ("unresolvedTailwindClasses", "tsFilesScanned", "tailwindConfigPaths", "tailwindUnresolved")  # + Story 6.7
STORY_6_9_FIELDS = ("exceptionsApplied", "invalidException")
STORY_6_9B_FIELDS = ("sweptFileCount",)
STORY_6_10A_FIELDS = ("tsFilesPrefiltered",)
STORY_6_2_SVG_FIELDS = ("svgAssetCount",)  # Story 6.2 follow-up
STORY_7_6A_FIELDS = ("cache", "contrastPairsByTheme", "fileReasonCodeSources",
                     "consistencySignals", "unusedExceptions", "missingTicketExceptions",  # Story 7.6a + G-01/G-04e/G-05
                     "contrastDiagnostics",  # A6-T1
                     "browserChecks")  # alpha.11
KEBAB = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
# Rule IDs the alpha.1 Checks of `verify` declare (the AC text): CSS `FND-001`, HTML `A11Y-005`.
STATIC_RULE_IDS = {"FND-001", "A11Y-005", "A11Y-001",  # Story 7.3b: A11Y-001 (class-contrast, declaration-contrast)
                   "RSP-003", "CMP-004", "A11Y-002",  # alpha.11: phone Checks
                   "FND-003",  # field-border
                   "FND-007"}  # alpha.13: `html-document`, themes and modes of a page
AD5_SENTENCE = ("`PASS` chỉ có một nghĩa ở mọi repo và mọi chế độ: mọi Check tầng `static` áp dụng cho các App scope "
                "được chọn đã chạy trên mọi File UI trong phạm vi, không có Issue và không có khoảng miễn nào. `PASS` "
                "không nói gì về Rule chưa có Check tầng `static`; Envelope ghi số Rule đó trong "
                "`rulesNotStaticallyChecked`.")
# `uxui verify --json` of alpha.1 (a1e18fb) on the staged Reference consumer `enterprise`; paths shortened.
ALPHA1_ENVELOPE: dict[str, Any] = {
    "acceptedRisks": [], "certifiesFullRepo": False, "checkedFiles": ["src/app.css", "src/app.js", "src/index.html"],
    "environment": {"cwd": "/w", "implementation": "CPython", "os": "macOS-27.2.1-arm64-arm-64bit-Mach-O",
                    "python": "3.15.2"},
    "error": None, "exitCode": 0, "issues": [],
    "lockManifestSha256": "03cdc423bfffc12d81210fbbcac1e422837e925fbc29b7059cbca0a0ea7016e5", "mode": "consumer",
    "projectRoot": "/w/fixtures/enterprise", "release": False, "runId": "run-84d448a0af2b",
    "runtimeRoot": "/w/fixtures/enterprise/vendor/rulebook", "runtimeVersion": "4.0.0-alpha.1", "scope": "full",
    "status": "PASS", "support": {"css-html": "supported", "jsx-tsx-vue-css-in-js": "UNSUPPORTED",
                                  "stylelint-eslint": "optional templates; external job required if adopted"},
    "timestamp": "2026-12-12T17:10:05.223688+00:00",
}
# Order in which alpha.1 `run_verify` built those fields (`uxui_cli/verifier.py` at a1e18fb).
ALPHA1_ORDER = ("runId", "mode", "scope", "release", "certifiesFullRepo", "projectRoot", "runtimeRoot", "runtimeVersion",
                "lockManifestSha256", "status", "exitCode", "checkedFiles", "issues", "acceptedRisks", "error",
                "support", "environment", "timestamp")


@pytest.fixture(scope="module")
def fixtures(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return build_fixtures(ROOT, tmp_path_factory.mktemp("s36"))[1]


def _copy(src: Path, dest: Path) -> Path:
    shutil.copytree(src, dest)
    return dest


def _edit_config(repo: Path, **changes: Any) -> None:
    path = repo / "design.config.json"
    cfg = {**json.loads(path.read_text(encoding="utf-8")), **changes}
    path.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")


def _verify(capsys: pytest.CaptureFixture[str], repo: Path, *argv: str) -> tuple[int, dict[str, Any]]:
    code = main(["verify", "--project", str(repo), *argv, "--json"])
    env: dict[str, Any] = json.loads(capsys.readouterr().out)
    assert env["exitCode"] == code and verify_envelope_errors(env) == [], env
    return code, env


def _rules_without_static_check(runtime: Path) -> int:
    rules = json.loads((runtime / "rule-index.json").read_text(encoding="utf-8"))["rules"]
    return len({r["id"] for r in rules} - STATIC_RULE_IDS)


# --- AC 1 -----------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("consumer", ["enterprise", "marketing"])
def test_story_3_6_envelope_lists_files_by_adapter_and_checks_run(
        fixtures: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], consumer: str) -> None:
    repo = _copy(fixtures / consumer, tmp_path / consumer)
    _code, env = _verify(capsys, repo)
    css = sorted(p.relative_to(repo).as_posix() for p in (repo / "src").rglob("*.css"))
    html = sorted(p.relative_to(repo).as_posix() for p in (repo / "src").rglob("*.html"))
    assert css and html
    assert env["filesByAdapter"] == {"css": css, "html": html, "jsx": ["src/app.js"]}  # Story 6.3: JS is read
    assert env["unsupportedFiles"] == []
    assert env["checksRun"] == ["css-design-values", "html-document", "img-alt", "click-non-interactive",  # Story 6.5
                                "raw-literal-sweep",  # Story 6.9b
                                "class-contrast", "declaration-contrast",  # Story 7.3b
                                "viewport-height", "select-appearance", "field-border", "control-name",
                                "hover-action"]  # alpha.11
    assert all(KEBAB.match(c) for c in env["checksRun"])
    assert env["checksDisabled"] == [] and env["checksNotApplicable"] == NO_BRIDGE  # Story 7.3a
    assert env["baselinedIssueCount"] == 0 and env["bridgedTokenUsageCount"] == 0
    assert env["conformanceGaps"] == []
    assert env["reasonCodes"] == [] and env["reasonCode"] is None and env["status"] == "PASS"


def test_story_3_6_checks_do_not_depend_on_the_profile(
        fixtures: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch) -> None:
    rules = json.loads((fixtures / "enterprise" / "vendor/rulebook/rule-index.json").read_text(encoding="utf-8"))["rules"]
    saas_only = next(r["id"] for r in rules if r["profiles"] == ["saas-erp-crm"])
    # Story 6.1: a Check declares the fact kinds it reads (here the CSS ones) and its run (no Issue).
    test_check = CheckDecl("test-saas-only", (saas_only,), CSS_FACT_KINDS, lambda *_a: [])
    monkeypatch.setattr(CHECK_REGISTRY_TARGET, (*VERIFY_CHECKS, test_check))
    repo = _copy(fixtures / "enterprise", tmp_path / "landing")
    _edit_config(repo, profiles=["landing-content"])
    _code, env = _verify(capsys, repo)
    assert "test-saas-only" in env["checksRun"]
    assert env["checksNotApplicable"] == NO_BRIDGE and env["checksDisabled"] == []
    assert all(isinstance(item, dict) for item in env["checksNotApplicable"])
    assert env["rulesNotStaticallyChecked"] == _rules_without_static_check(repo / "vendor/rulebook") - 1


def test_story_3_6_unsupported_file_is_listed_and_envelope_keeps_every_field(
        fixtures: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    # Story 6.3: `.tsx` is read by the JSX/TSX adapter; a `.vue` file (Story 6.6) is the unsupported file of this AC.
    # Story 6.2 (FR-21): the run goes on (PARTIAL, the other files checked); a `.ts` file is not File UI, not listed.
    repo = _copy(fixtures / "enterprise", tmp_path / "vue")
    (repo / "src" / "Widget.vue").write_text("<template><p/></template>\n", encoding="utf-8")
    (repo / "src" / "Widget.ts").write_text("export const W = () => null;\n", encoding="utf-8")
    code, env = _verify(capsys, repo)
    assert (code, env["status"], env["reasonCode"]) == (0, "PARTIAL", "UNSUPPORTED_SOURCE_FILE")
    assert [u["file"] for u in env["unsupportedFiles"]] == ["src/Widget.vue"]
    assert all(key in env for key in DESCRIPTION_FIELDS)
    assert env["filesByAdapter"]["css"] == ["src/app.css"] and env["filesByAdapter"]["html"] == ["src/index.html"]
    assert "src/Widget.ts" not in env["checkedFiles"] and env["checksRun"]
    assert env["conformanceGaps"] == [] and env["baselinedIssueCount"] == 0
    assert env["rulesNotStaticallyChecked"] == _rules_without_static_check(repo / "vendor/rulebook")


# --- AC 2 -----------------------------------------------------------------------------------------------------

def test_story_3_6_rules_not_statically_checked_recomputed_from_the_rule_index(
        fixtures: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _copy(fixtures / "enterprise", tmp_path / "rules")
    code, env = _verify(capsys, repo)
    expected = _rules_without_static_check(repo / "vendor/rulebook")
    assert expected > 0 and env["rulesNotStaticallyChecked"] == expected
    assert (code, env["status"]) == (0, "PASS")  # a value above 0 never changes the status


def test_story_3_6_rules_not_statically_checked_is_null_before_the_runtime_is_read(
        fixtures: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _copy(fixtures / "enterprise", tmp_path / "noconfig")
    (repo / "design.config.json").unlink()
    _code, env = _verify(capsys, repo)
    assert env["reasonCode"] == "MISSING_CONFIG" and env["rulesNotStaticallyChecked"] is None
    assert all(key in env for key in DESCRIPTION_FIELDS)


def test_story_3_6_ad5_sentence_in_verify_claude_md_and_envelope_schema() -> None:
    claude_md = (ROOT / "uxui_cli" / "verify" / "CLAUDE.md").read_text(encoding="utf-8")
    assert AD5_SENTENCE in " ".join(claude_md.split())
    props = verify_envelope_schema()["properties"]
    assert AD5_SENTENCE in props["status"]["description"]
    assert AD5_SENTENCE in props["rulesNotStaticallyChecked"]["description"]


# --- AC 3 -----------------------------------------------------------------------------------------------------

def _json_type(value: Any) -> str:
    return {bool: "boolean", int: "integer", str: "string", list: "array", dict: "object",
            type(None): "null"}[type(value)]


def test_story_3_6_envelope_keeps_every_alpha1_field_and_only_adds(fixtures: Path, tmp_path: Path) -> None:
    # In a git repo: `projectRoot` is then a string as in alpha.1 (`null` only without git, Story 3.5).
    _top, repo = committed_copy(fixtures / "enterprise", tmp_path / "alpha1")
    env, code = run_verify(repo)
    assert code == 0 and verify_envelope_errors(json.loads(json.dumps(env))) == []
    assert set(ALPHA1_ENVELOPE) == set(ALPHA1_ORDER)
    assert list(env)[:len(ALPHA1_ORDER)] == list(ALPHA1_ORDER)  # same place: first, in alpha.1 order
    for key, value in ALPHA1_ENVELOPE.items():
        assert _json_type(env[key]) == _json_type(value), key
    assert set(env["environment"]) == set(ALPHA1_ENVELOPE["environment"])
    # Story 3.3 adds `runtimeTrust` after them, Story 5.4 the App scope fields, Story 6.3 its four file fields, Story
    # 6.2 `excludedFileCount`, the two 6.4 fields, the two Story 6.9 fields, Story 6.9b `sweptFileCount`, Story 6.10a
    # `tsFilesPrefiltered`, Story 6.2 follow-up `svgAssetCount`, then the Story 5.7 config fields last; Story 7.1a
    # `tokenBridgeInUse`.
    tail = [*DESCRIPTION_FIELDS, "tokenBridgeInUse", *CONTRAST_FIELDS, "runtimeTrust", *STORY_5_4_FIELDS, *STORY_6_3_FIELDS,
            *STORY_6_2_FIELDS, *STORY_6_4_FIELDS, *STORY_6_9_FIELDS, *STORY_6_9B_FIELDS, *STORY_6_10A_FIELDS,
            *STORY_6_2_SVG_FIELDS, *STORY_7_6A_FIELDS, "configPath", "configSource"]
    assert list(env)[-len(tail):] == tail
