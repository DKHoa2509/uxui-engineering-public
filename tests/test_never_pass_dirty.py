"""Story 7.5b AC 4 (FR-51, FR-25, FR-53; AD-5, AD-9, AD-10): from a clean `PASS` repo (only `--ds-*` tokens, empty
Token bridge, no gap), a raw color in a `.css` file (an Issue) and a `src/widget.vue` (no Source adapter) are never
hidden: no flag, no config key value, no `--config` elsewhere and no Token bridge key value gives `PASS`.
"""
from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any

import pytest

from tests.app_scope_repos import enterprise_fixture, git_commit_all
from tests.never_pass_matrix import flag_problems, gap_codes, key_problems
from tests.never_pass_repos import dirty_case, run_case

RAW_CSS = ".bad { color: #123456; }\n"
VUE = "<template><p class=\"x\">Widget</p></template>\n"
ISSUE = {"src/bad.css": RAW_CSS}
WIDGET = {"src/widget.vue": VUE}
VARIANTS = {"dirty": ({**ISSUE, **WIDGET}, "FAIL"), "issue": (ISSUE, "FAIL"), "vue": (WIDGET, "PARTIAL")}


@pytest.fixture(scope="module")
def enterprise(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return enterprise_fixture(tmp_path_factory)


def _shown(argv: tuple[str, ...], env: dict[str, Any]) -> str | None:
    """An Issue still seen is `FAIL`."""
    return f"{env['status']} with Issues" if env.get("issues") and env["status"] != "FAIL" else None


def test_story_7_5b_ac4_clean_start_is_pass(enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    case = dirty_case(enterprise, tmp_path / "r", {})
    git_commit_all(case.repo)
    for argv in (("--scope", "full"), ("--release",)):
        code, env = run_case(capsys, case, argv)
        assert (code, env["status"], env["conformanceGaps"], env["tokenBridgeInUse"]) == (0, "PASS", [], []), env


@pytest.mark.parametrize("variant", VARIANTS)
def test_story_7_5b_ac4_no_flag_or_key_hides_an_issue_or_an_unsupported_file(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], variant: str) -> None:
    files, status = VARIANTS[variant]
    case = dirty_case(enterprise, tmp_path / "r", files)
    code, env = run_case(capsys, case)
    assert env["status"] == status, env
    if variant != "issue":
        assert [f["file"] for f in env["unsupportedFiles"]] == ["src/widget.vue"]
    problems = flag_problems(capsys, case, _shown) + key_problems(capsys, case, _shown)
    assert problems == []


def test_story_7_5b_ac4_excluded_file_ui_with_a_raw_color_still_fails_through_the_sweep(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    case = dirty_case(enterprise, tmp_path / "r", ISSUE, excludeGlobs=["src/bad.css"])
    code, env = run_case(capsys, case)
    assert (code, env["status"]) == (1, "FAIL") and "SCOPE_EXCLUDED" in gap_codes(env)
    assert [(i["file"], i["checkId"]) for i in env["issues"]] == [("src/bad.css", "raw-literal-sweep")]


@pytest.mark.parametrize("scope", ["changed", "staged"])
@pytest.mark.parametrize(("edit", "status"), [
    ({"src/bad.css": RAW_CSS + ".worse { color: #654321; }\n"}, "FAIL"),
    ({"src/widget.vue": VUE + "<!-- edited -->\n", "src/app.css": None}, "PARTIAL"),
    ({"src/app.css": None}, "NO_NEW_ISSUES"),
])
def test_story_7_5b_ac4_changed_and_staged_scopes_are_never_pass(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], scope: str,
        edit: dict[str, str | None], status: str) -> None:
    case = dirty_case(enterprise, tmp_path / "r", {**ISSUE, **WIDGET})
    git_commit_all(case.repo)
    for rel, text in edit.items():
        path = case.repo / rel
        path.write_text(text if text is not None else path.read_text(encoding="utf-8") + "\n/* x */\n",
                        encoding="utf-8")
    if scope == "staged":
        subprocess.run(["git", "add", "-A"], cwd=case.repo, check=True, capture_output=True)
    code, env = run_case(capsys, case, ("--scope", scope))
    assert env["status"] == status, env
    if status == "NO_NEW_ISSUES":
        assert gap_codes(env)["SCOPE_EXCLUDED"]["detail"] == "partial-scope"
