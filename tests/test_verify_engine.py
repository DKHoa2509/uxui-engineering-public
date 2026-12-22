"""Story 3.4b (FR-12, FR-25; AD-5, AD-10; audit TP-14): the verify engine aggregates file, Check and run status
and the conformance gaps. Simulated results only (no `.tsx` fixture); CLI cases are in
`tests/test_verify_conformance_gaps_cli.py`.
"""
from __future__ import annotations

import inspect
from dataclasses import replace
from itertools import combinations

import pytest
from jsonschema import Draft202012Validator

from uxui_cli.kernel import CONFORMANCE_GAP_CODES, ReasonCode, Status, conformance_gap, verify_envelope_schema
from uxui_cli.verify import CheckOutcome, FileOutcome, GapInput, RunOutcome, aggregate_run

UNSUPPORTED = "UNSUPPORTED_SOURCE_FILE"
RULE_NOT_IN_RUNTIME = "RULE_NOT_IN_RUNTIME"
BASELINE = "BASELINE_NOT_EMPTY"
EXCEPTIONS = "EXCEPTIONS_ACTIVE"
GAP_PRIORITY = ("EXTERNAL_CONFIG", "CHECKS_DISABLED", "SCOPE_EXCLUDED", "TOKEN_BRIDGE_UNAPPROVED",
                "TOKEN_BRIDGE_ACTIVE", BASELINE, EXCEPTIONS)
CHECK = CheckOutcome("raw-literal-sweep", ran=True)
# Story 6.2 removed the R1 parameter `legacy_unsupported_blocks_run` (alpha.1 «UNSUPPORTED blocks the run»).
ENGINE_PARAMS = {"files", "checks", "issue_count", "gaps", "selected_app_scopes", "run_codes"}


def _css(n: int = 1) -> list[FileOutcome]:
    return [FileOutcome(f"src/f{i}.css", checked=True) for i in range(n)]


def _unsupported(path: str = "src/App.vue") -> FileOutcome:
    return FileOutcome(path, checked=False, reason_code=UNSUPPORTED)


def _run(files: list[FileOutcome], *, issues: int = 0, checks: tuple[CheckOutcome, ...] = (CHECK,),
         gaps: tuple[GapInput, ...] = (), selected_app_scopes: list[str] | None = None,
         run_codes: list[str] | None = None) -> RunOutcome:
    return aggregate_run(files=files, checks=checks, issue_count=issues, gaps=gaps, selected_app_scopes=selected_app_scopes,
                         run_codes=run_codes or [])


def _verdict(out: RunOutcome) -> tuple[str, str | None, int, int]:
    return out.status.value, out.reason_code, out.exit_code(False), out.exit_code(True)


# --- unchecked parts: PARTIAL or NOT_RUN, never PASS --------------------------------------------------------


@pytest.mark.parametrize("case", ["a-one-css-one-unsupported", "b-999-checked-one-unsupported", "c-check-not-run"])
def test_story_3_4b_unchecked_part_is_partial_exit_0_and_3_with_release(case: str) -> None:
    if case.startswith("a"):
        out = _run([*_css(), _unsupported()])
        code = UNSUPPORTED
    elif case.startswith("b"):
        out = _run([*_css(999), _unsupported()])  # no ratio threshold: 1 in 1000 still blocks PASS
        code = UNSUPPORTED
    else:
        out = _run(_css(3), checks=(CHECK, CheckOutcome("token-usage", ran=False, reason_code=RULE_NOT_IN_RUNTIME)))
        code = RULE_NOT_IN_RUNTIME
    assert _verdict(out) == ("PARTIAL", code, 0, 3)
    assert out.reason_codes == [code] and out.conformance_gaps == []


def test_story_6_2_unsupported_file_no_longer_blocks_the_run() -> None:
    # Story 6.2 (FR-21): the alpha.1 rule and its R1 engine parameter are gone; Story 3.4b case (a) is PARTIAL.
    assert "legacy_unsupported_blocks_run" not in inspect.signature(aggregate_run).parameters
    assert _verdict(_run([*_css(), _unsupported()])) == ("PARTIAL", UNSUPPORTED, 0, 3)


def test_story_3_4b_every_file_unsupported_is_not_run_no_supported_files() -> None:
    out = _run([_unsupported("a.vue"), _unsupported("b.svelte")])
    assert _verdict(out) == ("NOT_RUN", "NO_SUPPORTED_FILES", 3, 3)
    assert out.reason_codes == ["NO_SUPPORTED_FILES", UNSUPPORTED]
    assert _verdict(_run([])) == ("NOT_RUN", "NO_SUPPORTED_FILES", 3, 3)  # nothing checked never passes


def test_story_3_4b_partly_checked_file_is_partial() -> None:
    # A checked file that carries a `file` code was only partly checked (Epic 6 example: PARSE_ERROR_RECOVERED);
    # the only `file` code registered today stands in for it.
    out = _run([*_css(), FileOutcome("src/Page.tsx", checked=True, reason_code=UNSUPPORTED)])
    assert _verdict(out) == ("PARTIAL", UNSUPPORTED, 0, 3)


def test_story_3_4b_no_ratio_or_config_parameter_can_make_pass() -> None:
    params = inspect.signature(aggregate_run).parameters
    assert set(params) == ENGINE_PARAMS
    assert all(p.kind is inspect.Parameter.KEYWORD_ONLY for p in params.values())


def test_a_gap_holding_every_change_of_a_narrow_run_is_not_a_pass_and_not_a_block() -> None:
    gap = GapInput("SCOPE_EXCLUDED", 1, "submodule", holds_every_change=True)
    outcome = _run([], gaps=(gap,))
    assert (outcome.status, outcome.reason_code) == (Status.NO_NEW_ISSUES, "SCOPE_EXCLUDED")
    assert (outcome.exit_code(False), outcome.exit_code(True)) == (0, 1)
    assert _run([], gaps=(replace(gap, holds_every_change=False),)).status is Status.NOT_RUN  # control
    unread = FileOutcome("a.vue", checked=False, reason_code=UNSUPPORTED)
    assert _run([unread], gaps=(gap,)).status is Status.NOT_RUN  # a file not checked still counts


def test_story_3_4b_lower_level_codes_must_have_their_level() -> None:
    with pytest.raises(ValueError):
        _run([FileOutcome("a.vue", checked=False)])  # an unchecked file is never skipped silently
    with pytest.raises(ValueError):
        _run(_css(), checks=(CheckOutcome("x", ran=False),))
    with pytest.raises(ValueError):
        _run([FileOutcome("a.vue", checked=False, reason_code=RULE_NOT_IN_RUNTIME)])
    with pytest.raises(ValueError):
        _run(_css(), run_codes=["CONFIG_INVALID"])  # ERROR never aggregates
    with pytest.raises(ValueError):
        _run(_css(), run_codes=[BASELINE])  # gaps go through `gaps`


# --- several conditions in one run -------------------------------------------------------------------------


def test_story_3_4b_issue_and_unsupported_file_is_fail_exit_1() -> None:
    out = _run([*_css(), _unsupported()], issues=1)
    assert _verdict(out) == ("FAIL", None, 1, 1)
    assert out.reason_codes == [UNSUPPORTED]  # every cited code; none led to FAIL (Issues carry no code)


@pytest.mark.parametrize("want", ["BLOCKED", "FAIL", "NOT_RUN", "PARTIAL", "NO_NEW_ISSUES", "PASS"])
def test_story_3_4b_aggregation_order(want: str) -> None:
    order = ["BLOCKED", "FAIL", "NOT_RUN", "PARTIAL", "NO_NEW_ISSUES", "PASS"]
    lighter = order[order.index(want):]
    files = _css()
    if "PARTIAL" in lighter:
        files.append(FileOutcome("src/Page.tsx", checked=True, reason_code=UNSUPPORTED))
    out = _run(files, issues=1 if "FAIL" in lighter else 0,
               checks=(CHECK, CheckOutcome("c", ran=False, reason_code=RULE_NOT_IN_RUNTIME)) if "NOT_RUN" in lighter else (CHECK,),
               gaps=(GapInput(BASELINE, 2),) if "NO_NEW_ISSUES" in lighter else (),
               run_codes=["PIN_MISMATCH"] if "BLOCKED" in lighter else [])
    if want == "NOT_RUN":  # a not-run Check with File UI checked is PARTIAL; NOT_RUN needs nothing checked
        out = _run([_unsupported()], gaps=(GapInput(BASELINE, 2),))
    assert out.status.value == want


# --- PASS: one meaning; gaps -> NO_NEW_ISSUES ---------------------------------------------------------------


def test_story_3_4b_gap_priority_is_the_enum_order() -> None:
    assert CONFORMANCE_GAP_CODES == GAP_PRIORITY


_COMBOS = [c for n in range(1, len(GAP_PRIORITY) + 1) for c in combinations(GAP_PRIORITY, n)]


@pytest.mark.parametrize("combo", _COMBOS, ids=["+".join(c) for c in _COMBOS])
def test_story_3_4b_every_gap_combination_is_no_new_issues_never_pass(combo: tuple[str, ...]) -> None:
    out = _run(_css(), gaps=tuple(GapInput(code, 1) for code in reversed(combo)))
    release_exit = 0 if combo == (EXCEPTIONS,) else 1  # EXC-003: valid exceptions alone still release
    assert _verdict(out) == ("NO_NEW_ISSUES", combo[0], 0, release_exit)
    assert [g["code"] for g in out.conformance_gaps] == list(combo)
    assert out.reason_codes == list(combo)


_CONDITIONS = ("unchecked-file", "partly-checked-file", "check-not-run", "issue", "gap")


@pytest.mark.parametrize("present", [c for n in range(len(_CONDITIONS) + 1) for c in combinations(_CONDITIONS, n)],
                         ids=lambda c: "+".join(c) or "none")
def test_story_3_4b_pass_only_when_everything_checked_no_issue_no_gap(present: tuple[str, ...]) -> None:
    files = _css(2)
    if "unchecked-file" in present:
        files.append(_unsupported())
    if "partly-checked-file" in present:
        files.append(FileOutcome("src/Page.tsx", checked=True, reason_code=UNSUPPORTED))
    checks = (CHECK, CheckOutcome("c", ran=False, reason_code=RULE_NOT_IN_RUNTIME)) if "check-not-run" in present else (CHECK,)
    gaps = (GapInput(EXCEPTIONS, 1),) if "gap" in present else ()
    out = _run(files, issues=int("issue" in present), checks=checks, gaps=gaps)
    assert (out.status is Status.PASS) is (not present), out


def test_story_3_4b_unsupported_with_baseline_gap_release_is_partial_exit_3() -> None:
    out = _run([*_css(), _unsupported()], gaps=(GapInput(BASELINE, 4),))
    assert _verdict(out) == ("PARTIAL", UNSUPPORTED, 0, 3)
    assert BASELINE in out.reason_codes and out.conformance_gaps == [{"code": BASELINE, "count": 4}]


def test_story_3_4b_baseline_and_exceptions_with_release_exit_1() -> None:
    out = _run(_css(), gaps=(GapInput(EXCEPTIONS, 2), GapInput(BASELINE, 1)))
    assert _verdict(out) == ("NO_NEW_ISSUES", BASELINE, 0, 1)


# --- gaps by App scope, not by Scope file ---------------------------------------------------------------------

_SCOPED_GAPS = (GapInput(BASELINE, 3, app_scope="web"), GapInput(BASELINE, 2, app_scope="admin"))


@pytest.mark.parametrize("scope", ["changed", "staged"])
def test_story_3_4b_gap_counts_selected_app_scope_not_scope_file(scope: str) -> None:
    # The Scope file of the `changed` / `staged` run is one clean file of `web`; no Baseline Issue is in it.
    scope_file = [FileOutcome("apps/web/src/a.css", checked=True, app_scope="web")]
    out = _run(scope_file, gaps=_SCOPED_GAPS, selected_app_scopes=["web"])
    assert out.status is Status.NO_NEW_ISSUES, scope
    assert out.conformance_gaps == [{"code": BASELINE, "count": 3}]
    both = _run(scope_file, gaps=_SCOPED_GAPS, selected_app_scopes=["web", "admin"])
    assert both.conformance_gaps == [{"code": BASELINE, "count": 5}]


def test_story_3_4b_shared_gap_counts_for_every_app_scope_and_details_merge() -> None:
    gaps = (GapInput("SCOPE_EXCLUDED", 1, "partial-scope", app_scope="web"),
            GapInput("SCOPE_EXCLUDED", 2, "generated-root,exclude-glob"), GapInput(EXCEPTIONS, 1, app_scope="admin"))
    out = _run(_css(), gaps=gaps, selected_app_scopes=["web"])
    assert out.conformance_gaps == [{"code": "SCOPE_EXCLUDED", "count": 3, "detail": "exclude-glob,generated-root,partial-scope"}]


# --- conformanceGaps item contract ---------------------------------------------------------------------------


def test_story_3_4b_gap_item_contract_matches_kernel_schema() -> None:
    item_schema = verify_envelope_schema()["properties"]["conformanceGaps"]
    assert item_schema["items"]["properties"]["code"]["enum"] == list(CONFORMANCE_GAP_CODES)
    validator = Draft202012Validator(item_schema)
    assert validator.is_valid([conformance_gap(EXCEPTIONS, 1), conformance_gap("SCOPE_EXCLUDED", 2, "partial-scope")])
    assert not validator.is_valid([{"code": EXCEPTIONS, "count": 0}])
    assert not validator.is_valid([{"code": "PIN_MISMATCH", "count": 1}])
    for code, count in ((EXCEPTIONS, 0), (EXCEPTIONS, True), ("PIN_MISMATCH", 1)):
        with pytest.raises(ValueError):
            conformance_gap(code, count)
    with pytest.raises(ValueError):
        _run(_css(), gaps=(GapInput(BASELINE, 0),))
    assert all(ReasonCode[c].status is Status.NO_NEW_ISSUES for c in CONFORMANCE_GAP_CODES)


def test_story_7_1a_bridge_active_count_is_the_run_use_count_floored_once() -> None:
    # AD-14, Story 7.1a/7.5b: the run's `TOKEN_BRIDGE_ACTIVE` count equals `bridgedTokenUsageCount` (sum of the App
    # scope uses), at least 1 once for the run, never one more per App scope without a checked use; each App scope's
    # own result keeps the gap (count at least 1), so no App scope using the bridge is ever `PASS`.
    active = "TOKEN_BRIDGE_ACTIVE"
    gaps = (GapInput(active, 5, app_scope="web"), GapInput(active, 0, app_scope="admin"), GapInput(active, 0, app_scope="pos"))
    run = _run(_css(), gaps=gaps)
    assert (run.status, run.conformance_gaps) == (Status.NO_NEW_ISSUES, [{"code": active, "count": 5}])
    for name, count in (("web", 5), ("admin", 1)):
        own = _run(_css(), gaps=gaps, selected_app_scopes=[name])
        assert (own.status, own.conformance_gaps) == (Status.NO_NEW_ISSUES, [{"code": active, "count": count}])
    none = _run(_css(), gaps=gaps[1:])
    assert none.conformance_gaps == [{"code": active, "count": 1}] and none.status is Status.NO_NEW_ISSUES
    with pytest.raises(ValueError):
        _run(_css(), gaps=(GapInput(active, -1, app_scope="web"),))
    with pytest.raises(ValueError):  # the 0 input is allowed for this code only
        _run(_css(), gaps=(GapInput(BASELINE, 0),))
