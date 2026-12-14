"""Story 3.4a (FR-12, AD-5, audit MV-15): verify Reason codes with `level`, status and exit code; the
`exit_code` table of PRD §3 and the run `reasonCode` choice. Kernel-level; CLI cases are in
`tests/test_verify_exit_codes_cli.py`.
"""
from __future__ import annotations

import pytest

from uxui_cli.kernel import (
    CONFORMANCE_GAP_CODES,
    FileStatus,
    Level,
    ReasonCode,
    Status,
    decide_run,
    exit_code,
    run_reason_codes,
    warning_entry,
)

_B, _N, _E = Status.BLOCKED, Status.NOT_RUN, Status.ERROR
# AC 1: (level, status, exit code) of every verify code Story 3.4a requires in the enum.
EXPECTED = {
    "PIN_MISMATCH": (Level.RUN, _B, 4),
    "INCOMPLETE_TRANSACTION": (Level.RUN, _B, 4),
    "NO_SUPPORTED_FILES": (Level.RUN, _N, 3),
    "REQUIRED_ADAPTER_EMPTY": (Level.RUN, _N, 3),
    "TIMEOUT": (Level.RUN, _N, 3),
    "NO_GIT": (Level.RUN, _N, 3),
    "GIT_VERSION_UNSUPPORTED": (Level.RUN, _N, 3),
    "RUNTIME_CHANGED_DURING_READ": (Level.RUN, _N, 3),
    "NO_CHANGED_FILES": (Level.RUN, Status.NA, 0),
    "BASE_NOT_FOUND": (Level.RUN, _E, 2),
    "CONFIG_INVALID": (Level.RUN, _E, 2),
    "INVALID_SCOPE": (Level.RUN, _E, 2),
    "MISSING_CONFIG": (Level.RUN, _E, 2),
    "INTERNAL_ERROR": (Level.RUN, _E, 5),
    "UNSUPPORTED_SOURCE_FILE": (Level.FILE, FileStatus.UNSUPPORTED, None),
    "PARSE_ERROR_RECOVERED": (Level.FILE, Status.PARTIAL, None),  # Story 6.3
    "CLASS_EXPRESSION_UNANALYZED": (Level.FILE, Status.PARTIAL, None),
    "ADAPTER_DEPENDENCY_MISSING": (Level.FILE, Status.NOT_RUN, None),
    "SOURCE_FILE_REFUSED": (Level.FILE, Status.NOT_RUN, None),  # Story 6.9b
    "RULE_NOT_IN_RUNTIME": (Level.CHECK, _N, None),
}
GAPS = ("EXTERNAL_CONFIG", "CHECKS_DISABLED", "SCOPE_EXCLUDED", "TOKEN_BRIDGE_UNAPPROVED",
        "TOKEN_BRIDGE_ACTIVE", "BASELINE_NOT_EMPTY", "EXCEPTIONS_ACTIVE")
# Registered by other stories, never by 3.4a: Story 3.3 added LOCK_MISSING (UNTRUSTED_RUNTIME came with Story 2.10b).
REGISTERED_LATER = {"LOCK_MISSING": (Level.RUN, Status.BLOCKED, 4)}


def test_story_3_4a_enum_declares_verify_codes_with_level_status_and_exit() -> None:
    for code, want in EXPECTED.items():
        rc = ReasonCode[code]
        assert (rc.level, rc.status, rc.exit_code) == want, code
    for code, want in REGISTERED_LATER.items():  # Story 3.3 (FR-10)
        rc = ReasonCode[code]
        assert (rc.level, rc.status, rc.exit_code) == want, code


def test_story_3_4a_seven_gap_codes_in_priority_order_read_from_enum() -> None:
    assert CONFORMANCE_GAP_CODES == GAPS
    order = [m.code for m in ReasonCode]
    assert [order.index(c) for c in GAPS] == sorted(order.index(c) for c in GAPS)
    for code in GAPS:
        rc = ReasonCode[code]
        assert (rc.level, rc.status, rc.exit_code) == (Level.RUN, Status.NO_NEW_ISSUES, 0), code


def test_story_3_4a_doctor_and_warning_codes_have_one_run_level() -> None:
    for code in ("INCOMPLETE_TRANSACTION", "PIN_MISMATCH", "UNINITIALIZED"):
        assert ReasonCode[code].level is Level.RUN
    # Citing a run code in `warnings` (dry-run INCOMPLETE_TRANSACTION, Story 2.6a) carries no status or exit code.
    assert warning_entry("INCOMPLETE_TRANSACTION", 1) == {"code": "INCOMPLETE_TRANSACTION", "count": 1}


@pytest.mark.parametrize("release", [False, True], ids=["default", "release"])
def test_story_3_4a_exit_code_table_of_prd_section_3(release: bool) -> None:
    want = {Status.PASS: 0, Status.NA: 0, Status.PARTIAL: 3 if release else 0, Status.FAIL: 1,
            Status.NOT_RUN: 3, Status.BLOCKED: 4, Status.NO_NEW_ISSUES: 1 if release else 0}
    assert {st: exit_code(st, None, release) for st in want} == want
    assert exit_code(Status.ERROR, "CONFIG_INVALID", release) == 2
    assert exit_code(Status.ERROR, "INTERNAL_ERROR", release) == 5
    assert exit_code("NO_NEW_ISSUES", "EXCEPTIONS_ACTIVE", release=release) == 0  # Rule EXC-003
    assert exit_code("NO_NEW_ISSUES", "BASELINE_NOT_EMPTY", release=release) == (1 if release else 0)
    for gap in GAPS[:-1]:
        assert exit_code(Status.NO_NEW_ISSUES, gap, release) == (1 if release else 0), gap


def test_story_3_4a_error_is_not_aggregated_and_status_must_match_run_code() -> None:
    assert decide_run(["CONFIG_INVALID", "PIN_MISMATCH"]) == (Status.ERROR, "CONFIG_INVALID")
    with pytest.raises(ValueError):
        exit_code(Status.FAIL, "CONFIG_INVALID")  # alpha.1 printed FAIL with an exit-2 code
    with pytest.raises(ValueError):
        exit_code(Status.PASS, "PIN_MISMATCH")
    # Check/file codes never set the run exit code; only the aggregated status does.
    assert exit_code(Status.PARTIAL, "UNSUPPORTED_SOURCE_FILE") == 0
    assert exit_code(Status.PARTIAL, "RULE_NOT_IN_RUNTIME", release=True) == 3


def test_story_3_4a_release_baseline_and_exceptions_reason_is_baseline() -> None:
    code, codes = run_reason_codes(Status.NO_NEW_ISSUES, ["EXCEPTIONS_ACTIVE", "BASELINE_NOT_EMPTY"])
    assert (code, codes) == ("BASELINE_NOT_EMPTY", ["BASELINE_NOT_EMPTY", "EXCEPTIONS_ACTIVE"])
    assert exit_code(Status.NO_NEW_ISSUES, code, release=True) == 1
    assert run_reason_codes(Status.NO_NEW_ISSUES, ["EXCEPTIONS_ACTIVE"])[0] == "EXCEPTIONS_ACTIVE"
    assert run_reason_codes(Status.NO_NEW_ISSUES, list(reversed(GAPS)))[0] == "EXTERNAL_CONFIG"


def test_story_3_4a_partial_reason_is_the_unchecked_part_not_the_gap() -> None:
    code, codes = run_reason_codes(Status.PARTIAL, ["BASELINE_NOT_EMPTY", "UNSUPPORTED_SOURCE_FILE"])
    assert code == "UNSUPPORTED_SOURCE_FILE"
    assert "BASELINE_NOT_EMPTY" in codes and "BASELINE_NOT_EMPTY" in CONFORMANCE_GAP_CODES  # -> conformanceGaps
    assert exit_code(Status.PARTIAL, code, release=True) == 3


@pytest.mark.parametrize("code", ["RULE_NOT_IN_RUNTIME", "UNSUPPORTED_SOURCE_FILE"])
def test_story_3_4a_check_or_file_code_alone_in_partial_run(code: str) -> None:
    assert run_reason_codes(Status.PARTIAL, [code]) == (code, [code])
    assert exit_code(Status.PARTIAL, code) == 0
    assert exit_code(Status.PARTIAL, code, release=True) == 3
    assert ReasonCode[code].exit_code is None  # no check/file code sets exit 3 for the run by itself


def test_story_3_4a_run_codes_come_before_check_and_file_codes_of_same_status() -> None:
    assert run_reason_codes(Status.NOT_RUN, ["RULE_NOT_IN_RUNTIME", "TIMEOUT"])[0] == "TIMEOUT"
    assert run_reason_codes(Status.NOT_RUN, ["UNSUPPORTED_SOURCE_FILE", "NO_SUPPORTED_FILES"])[0] == "NO_SUPPORTED_FILES"
    # only codes that led to the aggregated status count; a warning never does
    assert run_reason_codes(Status.FAIL, ["BASELINE_NOT_EMPTY", "JS_SYNTAX_NOT_CHECKED"]) == (None, ["BASELINE_NOT_EMPTY"])
    assert decide_run(["UNSUPPORTED_SOURCE_FILE"]) == (Status.NOT_RUN, "UNSUPPORTED_SOURCE_FILE")  # alpha.1 rule
