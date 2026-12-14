"""Story 7.5a (FR-52; AD-5, AD-10, AD-12): verify filters its Issues through the Baseline; `uxui baseline` only
shrinks it, `--rewrite` records again. Fixtures: the Framework-tokens-only repo of Story 7.3b (one `class-contrast`
Issue, no Token bridge in use) and the «đủ vai trò» bridge of Story 7.3a with one low pair (`token-contrast`)."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tests.baseline_filter_fixtures import GAP, baseline, baseline_gap, entries, run
from tests.contrast_fixtures import THEMES, TOKEN_DIR, TOKENS_CSS, token_css
from tests.test_verify_jsx_run import _release_ready, enterprise  # noqa: F401  (module fixture)
from tests.token_bridge_fixtures import FULL_ROLE_TOKENS, bridge_doc, bridged_project, full_bridge_doc, tsx_each
from uxui_cli.kernel import Level, ReasonCode, Status
from uxui_cli.main import main
from uxui_cli.tokens import export_files, token_set_from_dir
from uxui_cli.verify import CLASS_CONTRAST_CHECK_ID, TOKEN_CONTRAST_CHECK_ID

LOW_GRAY = "#606060"  # 3.2:1 on the Framework's dark page background (Story 7.3a)
TSX_REL = "src/a.tsx"


def _tsx(*elements: str) -> str:
    return "export const A = () => (\n  <>\n" + "".join(f"    {e}\n" for e in elements) + "  </>\n);\n"


def _framework_repo(enterprise: Path, tmp_path: Path) -> Path:  # noqa: F811
    """Story 7.3b AC 6: Framework tokens through the Tailwind preset, one `class-contrast` Issue, no bridge in use."""
    [(preset_rel, preset_text)] = export_files(token_set_from_dir(TOKEN_DIR), "tailwind-v3", "src").items()
    files = {preset_rel: preset_text, "tailwind.config.js": f"module.exports = {{ presets: [require('./{preset_rel}')] }};\n",
             TSX_REL: _tsx('<p className="text-text-primary/50 bg-bg-page">x</p>')}
    repo = bridged_project(enterprise, tmp_path, files, bridge_doc())
    _release_ready(repo)
    return repo


def _sarif(capsys: pytest.CaptureFixture[str], repo: Path) -> dict[str, Any]:
    main(["verify", "--project", str(repo), "--format", "sarif"])
    doc: dict[str, Any] = json.loads(capsys.readouterr().out)
    return doc


def test_story_7_5a_baseline_not_empty_is_a_run_gap_code_of_the_enum() -> None:
    code = ReasonCode["BASELINE_NOT_EMPTY"]
    assert (code.level, code.status) == (Level.RUN, Status.NO_NEW_ISSUES)


def test_story_7_5a_ac1_recorded_issues_are_filtered_even_after_lines_move(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:  # noqa: F811
    repo = _framework_repo(enterprise, tmp_path)
    code, before = run(capsys, repo)
    assert (before["status"], code) == ("FAIL", 1) and before["baselinedIssueCount"] == 0
    found = before["issues"]
    assert [i["checkId"] for i in found] == [CLASS_CONTRAST_CHECK_ID]
    sarif = _sarif(capsys, repo)
    assert baseline(capsys, repo, "--apply")[0] == 0
    recorded = {e["fingerprint"] for e in entries(repo)}
    assert {r["partialFingerprints"]["uxuiFingerprint/v1"] for r in sarif["runs"][0]["results"]} == recorded
    for move in (False, True):
        if move:
            (repo / TSX_REL).write_text("\n" * 10 + (repo / TSX_REL).read_text(encoding="utf-8"), encoding="utf-8")
        code, env = run(capsys, repo, "--scope", "full")
        assert (env["status"], code, env["reasonCode"]) == ("NO_NEW_ISSUES", 0, GAP), env
        assert env["issues"] == [] and env["baselinedIssueCount"] == len(found)
        assert env["contrastIssueCount"] == len(found)  # the contrast count still states the contrast Issues
        assert baseline_gap(env) == {"code": GAP, "count": len(recorded)}
    assert _sarif(capsys, repo)["runs"][0]["results"] == []
    code, env = run(capsys, repo, "--release")
    assert (env["status"], code) == ("NO_NEW_ISSUES", 1)


def test_story_7_5a_ac1_bridge_contrast_issue_and_token_fix_shrinks_with_a_warm_cache(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:  # noqa: F811
    repo = bridged_project(enterprise, tmp_path, {TSX_REL: tsx_each("bg-primary", "text-chart-1")}, full_bridge_doc())
    _release_ready(repo)
    (repo / TOKENS_CSS).write_text(token_css(FULL_ROLE_TOKENS, THEMES, {"dark": {"--foreground": LOW_GRAY}}),
                                   encoding="utf-8")
    code, env = run(capsys, repo)
    found = env["issues"]
    contrast = [i for i in found if i["checkId"] == TOKEN_CONTRAST_CHECK_ID]
    assert contrast and env["contrastPairsNotEvaluated"] == 0 and env["status"] == "FAIL"
    assert baseline(capsys, repo, "--apply")[0] == 0
    code, env = run(capsys, repo)
    assert (env["status"], code, env["reasonCode"]) == ("NO_NEW_ISSUES", 0, "TOKEN_BRIDGE_ACTIVE"), env
    assert {"TOKEN_BRIDGE_ACTIVE", GAP} <= {g["code"] for g in env["conformanceGaps"]}
    assert env["contrastIssueCount"] == len(contrast) and env["baselinedIssueCount"] == len(found)
    (repo / TOKENS_CSS).write_text(token_css(FULL_ROLE_TOKENS, THEMES), encoding="utf-8")  # only the token value
    code, plan = baseline(capsys, repo, "--apply")
    assert code == 0 and plan["baselineEntries"]["removed"] == len(contrast) and plan["baselineEntries"]["added"] == 0
    assert not [e for e in entries(repo) if e["checkId"] == TOKEN_CONTRAST_CHECK_ID]


def test_story_7_5a_ac2_a_new_issue_in_a_recorded_file_fails_alone(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:  # noqa: F811
    repo = _framework_repo(enterprise, tmp_path)
    assert baseline(capsys, repo, "--apply")[0] == 0
    gap = baseline_gap(run(capsys, repo)[1])
    text = (repo / TSX_REL).read_text(encoding="utf-8")
    (repo / TSX_REL).write_text(text + "export const B = () => <div style={{ color: '#123456' }} />\n",
                                encoding="utf-8")
    code, env = run(capsys, repo)
    assert (env["status"], code) == ("FAIL", 1)
    [new] = env["issues"]
    assert new["fingerprint"] not in {e["fingerprint"] for e in entries(repo)}
    assert env["baselinedIssueCount"] == 1 and baseline_gap(env) == gap


def test_story_7_5a_ac3_apply_only_shrinks_and_rewrite_records_again(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:  # noqa: F811
    repo = _framework_repo(enterprise, tmp_path)
    text = (repo / TSX_REL).read_text(encoding="utf-8")
    (repo / TSX_REL).write_text(text + "export const B = () => <div style={{ color: '#123456' }} />\n",
                                encoding="utf-8")
    assert baseline(capsys, repo, "--apply")[0] == 0
    assert len(entries(repo)) == 2
    (repo / TSX_REL).write_text(_tsx('<p className="text-text-primary bg-bg-page">x</p>')
                                + "export const C = () => <div style={{ color: '#654321' }} />\n", encoding="utf-8")
    code, plan = baseline(capsys, repo, "--apply")  # contrast fixed, raw color changed: one entry gone, none added
    assert code == 0 and (plan["baselineEntries"]["added"], plan["baselineEntries"]["removed"]) == (0, 2)
    assert plan["baselineChanges"]["added"] == [] and len(plan["baselineChanges"]["removed"]) == 2
    assert entries(repo) == []
    code, env = run(capsys, repo)
    assert (env["status"], len(env["issues"]), baseline_gap(env)) == ("FAIL", 1, None)
    code, plan = baseline(capsys, repo, "--rewrite", "--dry-run")
    assert code == 0 and plan["applied"] is False and plan["rewrite"] is True
    assert (plan["baselineEntries"]["added"], plan["baselineEntries"]["removed"]) == (1, 0)
    assert entries(repo) == []
    assert baseline(capsys, repo, "--rewrite", "--apply")[0] == 0 and len(entries(repo)) == 1
