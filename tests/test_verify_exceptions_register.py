"""Story 6.9 (FR-25; AD-5, AD-10; Rules EXC-002, EXC-003): the exception register conditions and how live entries
filter Issues, unit level (`verify.exceptions`); the release exit of `EXCEPTIONS_ACTIVE` at the engine level."""
from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path
from typing import Any

import pytest

from uxui_cli.frameworkdata import RULE_INDEX_FILE
from uxui_cli.kernel import InvalidError, exit_code, load_json
from uxui_cli.verify import (EXCEPTION_MAX_DAYS, FileOutcome, GapInput, RegisterContext, aggregate_run,
                             apply_exceptions, check_rules, exception_report, load_register)

ROOT = Path(__file__).resolve().parents[1]
TODAY = date(2026, 12, 13)  # frozen run date: no test depends on the real clock
LIVE = (TODAY + timedelta(days=30)).isoformat()
FILES = {"default": ["src/app.css", "src/index.html"]}
BASE = {"id": "EX-1", "ruleId": "FND-001", "reason": "Brand hero", "owner": "A", "reviewer": "B", "expires": LIVE,
        "mitigation": "Reviewed"}
SCOPED = {**BASE, "checkId": "css-design-values", "glob": "src/*.css", "ticket": "UX-12", "value": "13px"}
LEGACY = {**BASE, "file": "src/app.css", "property": "padding", "value": "13px"}


def _ctx(today: date = TODAY) -> RegisterContext:
    return RegisterContext(load_json(ROOT / "uxui_cli" / "_data" / "runtime" / RULE_INDEX_FILE), check_rules(), today,
                           FILES, lambda path: path == "src/app.css")


def _condition(entry: dict[str, Any]) -> tuple[str | None, str]:
    with pytest.raises(InvalidError) as info:
        load_register([entry], _ctx())
    assert info.value.reason_code == "EXCEPTION_INVALID"
    found = info.value.fields["invalidException"]
    return found["id"], found["condition"]


@pytest.mark.parametrize(("change", "condition"), [
    ({"glob": "**/*"}, "glob-matches-every-file-ui-of-app-scope-default"),
    ({"expires": "2099-12-31"}, f"expires-beyond-{EXCEPTION_MAX_DAYS}-days"),
    ({"ruleId": "A11Y-010"}, "rule-in-mandatory-floor"),
    ({"ruleId": "A11Y-005"}, "rule-in-mandatory-floor"),
    ({"ruleId": "AGR-001"}, "rule-without-check"),
    ({"reviewer": "A"}, "reviewer-is-owner"),
    ({"reviewer": "a "}, "reviewer-is-owner"),
    ({"owner": "Ho\u00e0  An", "reviewer": " hoa\u0300 AN"}, "reviewer-is-owner"),
    ({"ticket": None}, "glob-without-ticket"),
    ({"checkId": None}, "glob-without-checkId"),
    ({"value": None}, "glob-without-value"),
    ({"reason": None}, "missing-reason"),
    ({"checkId": "img-alt"}, "check-not-for-rule"),
])
def test_story_6_9_ac_invalid_register_entry_is_exception_invalid_naming_entry_and_condition(
        change: dict[str, Any], condition: str) -> None:
    entry = {k: v for k, v in {**SCOPED, **change}.items() if v is not None}
    assert _condition(entry) == ("EX-1", condition)


@pytest.mark.parametrize(("change", "condition"), [
    ({"expires": "2099-12-31"}, f"expires-beyond-{EXCEPTION_MAX_DAYS}-days"),
    ({"ruleId": "A11Y-010"}, "rule-in-mandatory-floor"),
    ({"reviewer": "A"}, "reviewer-is-owner"),
    ({"file": "src/missing.css"}, "file-outside-source-roots"),
])
def test_story_6_9_ac_legacy_entry_conditions_apply_too(change: dict[str, Any], condition: str) -> None:
    assert _condition({**LEGACY, **change}) == ("EX-1", condition)


def test_story_6_9_ac_legacy_entry_needs_no_ticket_and_cap_is_inclusive() -> None:
    edge = (TODAY + timedelta(days=EXCEPTION_MAX_DAYS)).isoformat()
    register = load_register([{**LEGACY, "expires": edge}], _ctx())
    assert [e.id for e in register.live] == ["EX-1"] and register.expired == ()


def test_story_6_9_ac_expired_entry_is_not_applied() -> None:
    register = load_register([{**SCOPED, "expires": (TODAY - timedelta(days=1)).isoformat()}], _ctx())
    assert register.live == () and [e.id for e in register.expired] == ["EX-1"]


def _issue(value: str, literal: str, file: str = "src/app.css") -> dict[str, Any]:
    return {"file": file, "property": "padding", "value": value, "ruleId": "FND-001", "checkId": "css-design-values",
            "message": "Raw design length; token or reviewed structural exception required", "literal": literal}


def test_story_6_9_ac_only_issues_matching_glob_and_value_are_accepted() -> None:
    register = load_register([{**SCOPED, "value": ["13PX", "#ABC"]}], _ctx())
    issues = [_issue("13px", "13px"), _issue("14px", "14px"), _issue("13px", "13px", "src/index.html")]
    kept, accepted = apply_exceptions(issues[:2], register.live, "src/app.css", ".css")
    assert [i["value"] for i in kept] == ["14px"] and [a["exceptionId"] for a in accepted] == ["EX-1"]
    kept, accepted = apply_exceptions(issues[2:], register.live, "src/index.html", ".html")
    assert len(kept) == 1 and accepted == []  # glob `src/*.css` does not match the HTML file


def test_story_6_9_ac_report_counts_places_per_exception_and_gap_detail() -> None:
    register = load_register([SCOPED, {**SCOPED, "id": "EX-0", "value": "14px"}], _ctx())
    _kept, accepted = apply_exceptions([_issue("13px", "13px"), _issue("13px", "13px")], register.live,
                                       "src/app.css", ".css")
    report = exception_report(register, accepted, ["src/app.css", "src/index.html"], lambda f: "default")
    assert report["exceptionsApplied"] == [{"id": "EX-0", "count": 0}, {"id": "EX-1", "count": 2}]
    assert report["exceptionGaps"] == [{"appScope": "default", "count": 2, "detail": "EX-0,EX-1"}]


def test_story_6_9_ac_live_entry_without_accepted_place_is_still_one_gap_unit() -> None:
    register = load_register([SCOPED], _ctx())
    report = exception_report(register, [], ["src/app.css"], lambda f: "default")
    assert report["exceptionGaps"] == [{"appScope": "default", "count": 1, "detail": "EX-1"}]


def test_story_6_9_ac_release_exit_of_exceptions_active_at_engine_level() -> None:
    files = [FileOutcome("src/app.css", checked=True)]
    only = aggregate_run(files=files, checks=[], issue_count=0, gaps=[GapInput("EXCEPTIONS_ACTIVE", 1, "EX-1")])
    assert (only.status.value, only.reason_code, only.exit_code(release=True)) == ("NO_NEW_ISSUES", "EXCEPTIONS_ACTIVE", 0)
    both = aggregate_run(files=files, checks=[], issue_count=0,
                         gaps=[GapInput("EXCEPTIONS_ACTIVE", 1, "EX-1"), GapInput("CHECKS_DISABLED", 1, "img-alt")])
    assert (both.status.value, both.reason_code, both.exit_code(release=True)) == ("NO_NEW_ISSUES", "CHECKS_DISABLED", 1)
    assert exit_code("NO_NEW_ISSUES", "EXCEPTIONS_ACTIVE", release=True) == 0


def test_story_6_9_ac_expired_run_code_is_fail_exit_1() -> None:
    out = aggregate_run(files=[FileOutcome("src/app.css", checked=True)], checks=[], issue_count=1,
                        run_codes=["EXCEPTION_EXPIRED"])
    assert (out.status.value, out.reason_code, out.exit_code(release=False)) == ("FAIL", "EXCEPTION_EXPIRED", 1)


def test_a_reviewer_whose_name_differs_by_an_accent_is_another_person() -> None:
    load_register([{**SCOPED, "owner": "Ho\u00e0", "reviewer": "Hoa"}], _ctx())
