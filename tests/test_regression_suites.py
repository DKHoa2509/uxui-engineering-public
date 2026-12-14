"""Story 1.4 AC 2 and 5 (TP-08): both suites without Chromium, and a disabled verifier Check (FR-38, AD-25).

The suites run as CI runs them (`python tools/<suite>.py`); Chromium is made unavailable with a
`CHROMIUM_PATH` that cannot exist, or Playwright is hidden, so these tests never need a browser.
"""
from __future__ import annotations

import os
from pathlib import Path

import pytest

from tests.generated import copy_tracked, is_git_checkout
from tests.regression import MISSING_CHROMIUM, ROOT, build_fixtures, load_catalog, run_suite, suite_cases

NO_CHROMIUM = {"CHROMIUM_PATH": MISSING_CHROMIUM}
EXIT_NOT_RUN = 3  # PRD §3: aggregated NOT_RUN
SVG_CHECK_REL = "uxui_cli/release/svg_check.py"
SVG_ATTR_CHECK = 'require(k in SAFE_ATTR, "SVG disallowed attribute " + k)'


@pytest.fixture(scope="module")
def built(tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, Path]:
    return build_fixtures(ROOT, tmp_path_factory.mktemp("suites"))


def _declared(suite: str) -> list[dict]:
    return load_catalog()["suites"][suite]["cases"]


def _assert_not_run_without_chromium(cases: list[dict], suite: str) -> None:
    declared = {(c["id"], c["name"]): c["needsBrowser"] for c in _declared(suite)}
    key = ("checkId", "scope") if suite == "browser" else ("id", "name")
    assert {(c[key[0]], c[key[1]]) for c in cases} == set(declared)
    for c in cases:
        k = (c[key[0]], c[key[1]])
        if declared[k]:
            assert (c["status"], c["reasonCode"]) == ("NOT_RUN", "BROWSER_UNAVAILABLE"), k
        else:
            assert c["status"] == "PASS", (k, c.get("observed"))


def test_tp08_no_chromium_runs_non_browser_negative_cases_and_reports_not_run(built, tmp_path) -> None:
    dist, fixtures = built
    run = run_suite(ROOT, "negative", dist, fixtures, tmp_path / "out", env=NO_CHROMIUM)
    _assert_not_run_without_chromium(suite_cases(run.report), "negative")
    assert run.report["status"] == "NOT_RUN" and run.returncode == EXIT_NOT_RUN, run.output
    assert run.report["ran"] == sum(not c["needsBrowser"] for c in _declared("negative"))
    assert run.report["declared"] == len(_declared("negative"))
    assert "PASS" not in {f["status"] for f in run.report["families"] if any(c["needsBrowser"] for c in f["cases"])}


def test_tp08_no_chromium_browser_suite_is_not_run_with_exit_3(built, tmp_path) -> None:
    dist, fixtures = built
    run = run_suite(ROOT, "browser", dist, fixtures, tmp_path / "out", env=NO_CHROMIUM)
    _assert_not_run_without_chromium(suite_cases(run.report), "browser")
    assert run.report["status"] == "NOT_RUN" and run.returncode == EXIT_NOT_RUN, run.output
    assert (run.report["ran"], run.report["declared"]) == (0, len(_declared("browser")))


def test_tp08_without_playwright_non_browser_cases_still_run(built, tmp_path) -> None:
    dist, fixtures = built
    shadow = tmp_path / "shadow"
    (shadow / "playwright").mkdir(parents=True)
    (shadow / "playwright/__init__.py").write_text('raise ImportError("playwright hidden by test")\n', encoding="utf-8")
    run = run_suite(ROOT, "negative", dist, fixtures, tmp_path / "out", env={"PYTHONPATH": os.pathsep.join((str(shadow), str(ROOT)))})
    _assert_not_run_without_chromium(suite_cases(run.report), "negative")
    assert run.returncode == EXIT_NOT_RUN, run.output
    # The shadow module, or a Playwright (or bs4) that is simply not installed as in the CI `verify` job:
    # either way each browser case reports the import failure that made Chromium unavailable.
    reasons = {c["observed"] for c in suite_cases(run.report) if c["needsBrowser"]}
    assert len(reasons) == 1, reasons
    reason = reasons.pop()
    assert reason.startswith(("ImportError: ", "ModuleNotFoundError: ")), reason
    assert "playwright" in reason or "bs4" in reason, reason


@pytest.mark.skipif(not is_git_checkout(), reason="needs a git checkout of the Framework")
def test_tp08_disabled_verifier_check_fails_negative_suite(tmp_path) -> None:
    copy = copy_tracked(tmp_path / "framework")
    check = copy / SVG_CHECK_REL
    source = check.read_text(encoding="utf-8")
    assert source.count(SVG_ATTR_CHECK) == 1
    check.write_text(source.replace(SVG_ATTR_CHECK, "pass  # Check disabled on purpose by the test"), encoding="utf-8")
    dist, fixtures = build_fixtures(copy, tmp_path / "built")
    run = run_suite(copy, "negative", dist, fixtures, tmp_path / "out", env=NO_CHROMIUM)
    failed = [(c["id"], c["name"]) for c in suite_cases(run.report) if c["status"] == "FAIL"]
    assert ("V-07", "event") in failed, run.output
    assert run.report["status"] == "FAIL" and run.returncode != 0
