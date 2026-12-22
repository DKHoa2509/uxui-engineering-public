"""Story 1.2a: Reason code enum, `exit_code`, aggregation and how commands apply them (AD-5)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from uxui_cli.kernel import (
    RUN_CODE_EXITS,
    STATUS_FOR_RUN_EXIT,
    STATUS_ORDER,
    ConflictError,
    InvalidError,
    Level,
    ReasonCode,
    Status,
    UxuiError,
    aggregate_status,
    decide_run,
    exit_code,
    warning_entry,
)
from uxui_cli.main import main
from tests.frameworkdata.trust import trusting
from tests.fixtures.init_inputs import stack_inputs

# alpha.1 verify printed FAIL for these two; from Story 3.4a verify prints the enum's ERROR.
VERIFY_ALPHA1_FAIL = {"INVALID_SCOPE", "MISSING_CONFIG"}
# Codes added after alpha.1, each by the story named here (kernel/CLAUDE.md rule for new codes).
POST_ALPHA1_CODES = {"BROWSER_UNAVAILABLE": "1.4", "RELEASE_VERSION_MISMATCH": "1.5", "FRAMEWORK_DATA_MISSING": "1.6b",
                    "WORKTREE_DIRTY": "1.8", "NOT_A_FRAMEWORK_CHECKOUT": "1.8", "AMBIGUOUS_MANAGED_BLOCK": "2.4",
                    "NON_UTF8_FILE": "2.4", "STALE_PLAN": "2.6a",
                    "POSTCONDITION_FAILED": "2.6b", "BACKUP_INTEGRITY_FAILED": "2.6b",
                    "LOCK_SYSTEM_ERROR": "2.6c", "WRITE_FAILED": "alpha.8", "JS_SYNTAX_NOT_CHECKED": "3.1",
                    "UNSUPPORTED_SOURCE_FILE": "3.4a", "RULE_NOT_IN_RUNTIME": "3.4a",
                    "RUNTIME_OLDER_THAN_CLI": "3.6", "SOURCE_ADAPTER_MISSING": "5.3",
                    "TARGET_GITIGNORED": "5.6", "PROJECT_CONFIG_IGNORED": "5.7",
                    "ADAPTER_UNUSABLE": "5.8", "HOST_NOT_AVAILABLE": "5.8",
                    "DUPLICATE_INSTRUCTION_SOURCE": "8.7",
                    "PARSE_ERROR_RECOVERED": "6.3", "CLASS_EXPRESSION_UNANALYZED": "6.3",
                    "ADAPTER_DEPENDENCY_MISSING": "6.3", "TAILWIND_CLASS_UNRESOLVED": "6.4",
                    "TAILWIND_CONFIG_UNRESOLVED": "6.7", "SOURCE_FILE_REFUSED": "6.9b",
                    "TOKEN_UNRESOLVED": "7.2", "TOKEN_ROLE_UNMAPPED": "7.3a", "TOKEN_THEME_UNDECLARED": "7.3a"}
# alpha.1 codes whose level a later story changed on purpose (the story named here); still never renamed or removed.
RELEVELED_ALPHA1_CODES = {"DUPLICATE_SKILL_SOURCE": "8.4"}
ALPHA1_DOCTOR_CODES = {"INCOMPLETE_TRANSACTION", "UNINITIALIZED", "PIN_MISMATCH", "API_INCOMPATIBLE",
                       "MANAGED_MODIFIED", "MANAGED_MISSING", "DUPLICATE_SKILL_SOURCE"}


def enum_errors(members: list[tuple[str, tuple[object, ...]]]) -> list[str]:
    """Structural rules of the enum, as a pure function over (member name, value) pairs."""
    errors: list[str] = []
    codes = [v[0] for _, v in members]
    for name, (code, level, status, ec) in members:
        if code != name:
            errors.append(f"{name}: code string {code!r} differs from member name")
        if codes.count(code) > 1:
            errors.append(f"{name}: duplicate code")
        if not isinstance(level, Level):
            errors.append(f"{name}: missing level")
        elif level is Level.RUN:
            if status is None or ec is None:
                errors.append(f"{name}: run code without status or exit code")
            elif ec not in RUN_CODE_EXITS.get(status, frozenset()):
                errors.append(f"{name}: status {status} does not match exit {ec}")
        elif ec is not None:
            errors.append(f"{name}: {level.value} code carries an exit code")
        elif level is not Level.WARNING and status is None:
            errors.append(f"{name}: {level.value} code without a status")
        elif level is Level.WARNING and status is not None:
            errors.append(f"{name}: warning code carries a status")
    return errors


def _members() -> list[tuple[str, tuple[object, ...]]]:
    return [(name, m.value) for name, m in ReasonCode.__members__.items()]


def test_enum_every_code_has_level_status_and_exit() -> None:
    assert enum_errors(_members()) == []
    assert len(ReasonCode.__members__) == len(list(ReasonCode)), "aliased (duplicate) codes"


def test_enum_walk_detects_bad_declarations() -> None:
    r, b = Level.RUN, Status.BLOCKED
    assert enum_errors([("X", ("X", None, b, 4))])  # missing level
    assert enum_errors([("X", ("X", r, None, 4))])  # run without status
    assert enum_errors([("X", ("X", r, b, None))])  # run without exit code
    assert enum_errors([("X", ("X", Level.CHECK, Status.PARTIAL, 3))])  # check with exit code
    assert enum_errors([("X", ("X", Level.FILE, Status.PARTIAL, 3))])  # file with exit code
    assert enum_errors([("X", ("X", Level.WARNING, None, 0))])  # warning with exit code
    assert enum_errors([("X", ("X", r, b, 4)), ("Y", ("X", r, b, 4))])  # duplicate code
    assert enum_errors([("X", ("X", r, Status.ERROR, 4))])  # exit 4 must be BLOCKED
    assert enum_errors([("X", ("X", r, Status.PASS, 0))])  # no run code decides PASS
    assert enum_errors([("X", ("X", Level.CHECK, None, None))])  # check code without status


def test_alpha1_codes_are_run_codes_with_current_exit() -> None:
    expected = {
        "INTERNAL_ERROR": 5, "INVALID_INPUT": 2, "DEPENDENCY_UNAVAILABLE": 3, "CONFLICT_OR_TRUST_FAILURE": 4,
        "INVALID_SCOPE": 2, "MISSING_CONFIG": 2, "MISSING_VERIFIER": 3, "PIN_MISMATCH": 4,
        "INCOMPLETE_TRANSACTION": 4, "UNINITIALIZED": 2, "PATH_TRAVERSAL": 4, "INVALID_JSON": 2,
        "MODIFIED_MANAGED_FILE": 4, "CONCURRENT_LOCK": 4, "ARCHIVE_ZIP_BOMB": 4,
    }
    for code, ec in expected.items():
        rc = ReasonCode[code]
        assert (rc.level, rc.exit_code, rc.status) == (Level.RUN, ec, STATUS_FOR_RUN_EXIT[ec]), code
    assert all(m.level is Level.RUN for m in ReasonCode if m.name not in {*POST_ALPHA1_CODES, *RELEVELED_ALPHA1_CODES})
    assert ReasonCode.INCOMPLETE_TRANSACTION.status is Status.BLOCKED
    assert ReasonCode.UNINITIALIZED.status is Status.ERROR


def test_exit_code_from_status_and_release() -> None:
    assert [exit_code(s) for s in STATUS_ORDER] == [4, 1, 3, 0, 0, 0, 0]
    assert exit_code(Status.PARTIAL, release=True) == 3
    assert exit_code(Status.NO_NEW_ISSUES, release=True) == 1
    assert exit_code(Status.PASS, release=True) == 0
    assert exit_code(Status.ERROR) == 5
    assert exit_code(Status.ERROR, "INVALID_SCOPE") == 2  # ERROR: 2 or 5 by code
    with pytest.raises(ValueError):  # Story 3.4a: a run code must agree with the status
        exit_code(Status.FAIL, "INVALID_SCOPE")
    with pytest.raises(ValueError):
        exit_code(Status.FAIL, "NOT_A_CODE")


def test_aggregation_order_excludes_error() -> None:
    assert aggregate_status([Status.PASS, Status.PARTIAL, Status.FAIL]) is Status.FAIL
    assert aggregate_status([Status.NO_NEW_ISSUES, Status.PASS]) is Status.NO_NEW_ISSUES
    assert aggregate_status([]) is Status.NA
    with pytest.raises(ValueError):
        aggregate_status([Status.PASS, Status.ERROR])


def test_run_reason_code_is_heaviest_code_of_run_status() -> None:
    assert decide_run(["MISSING_VERIFIER", "PIN_MISMATCH"]) == (Status.BLOCKED, "PIN_MISMATCH")
    # same status: declaration order among run codes
    assert decide_run(["CONCURRENT_LOCK", "PATH_TRAVERSAL"]) == (Status.BLOCKED, "PATH_TRAVERSAL")
    assert decide_run(["PIN_MISMATCH", "INVALID_JSON"]) == (Status.ERROR, "INVALID_JSON")
    assert decide_run([]) == (Status.NA, None)


def test_warning_entry_cites_any_code() -> None:
    assert warning_entry("PIN_MISMATCH", 2) == {"code": "PIN_MISMATCH", "count": 2}
    with pytest.raises(ValueError):
        warning_entry("NOT_A_CODE", 1)


def test_errors_take_exit_code_from_enum() -> None:
    assert ConflictError("x", reason_code="PIN_MISMATCH").exit_code == 4
    assert InvalidError("x").exit_code == 2
    assert UxuiError("x").exit_code == 5
    with pytest.raises(ValueError):
        UxuiError("x", reason_code="NOT_A_CODE")


def _run(capsys: pytest.CaptureFixture[str], *argv: str) -> tuple[int, dict]:
    code = main([*argv, "--json"])
    return code, json.loads(capsys.readouterr().out)


def test_doctor_findings_cite_run_codes_without_their_exit(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (tmp_path / ".uxui/transactions").mkdir(parents=True)
    (tmp_path / ".uxui/transactions/active.json").write_text("{}", encoding="utf-8")
    code, doc = _run(capsys, "doctor", "--project", str(tmp_path))
    codes = {f["code"] for f in doc["findings"]}
    # Story 8.6: `CLI_NOT_RESOLVABLE` (no uxui CLI outside tmp_path resolves here) is the one finding alpha.1 lacked.
    assert {"UNINITIALIZED"} <= codes and codes - {"CLI_NOT_RESOLVABLE"} <= ALPHA1_DOCTOR_CODES
    assert all(c in ReasonCode.__members__ for c in codes)
    assert code == 1  # alpha.1 doctor exit; not 2 (UNINITIALIZED) nor 4 (INCOMPLETE_TRANSACTION)


def test_verify_invalid_scope_and_missing_config_print_error_exit_2(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Story 3.4a: verify prints the status the enum declares for both codes (alpha.1: FAIL); exit 2 kept."""
    code, env = _run(capsys, "verify", "--project", str(tmp_path), "--scope", "changed", "--release")
    assert (code, env["status"], env["reasonCode"], env["exitCode"]) == (2, "ERROR", "INVALID_SCOPE", 2)
    code, env = _run(capsys, "verify", "--project", str(tmp_path))
    assert (code, env["status"], env["reasonCode"], env["exitCode"]) == (2, "ERROR", "MISSING_CONFIG", 2)
    assert {ReasonCode[c].status for c in VERIFY_ALPHA1_FAIL} == {Status.ERROR}


def test_non_verify_command_prints_error_with_reason_exit(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (tmp_path / "design.config.json").write_text("{", encoding="utf-8")
    code, env = _run(capsys, "context", "--project", str(tmp_path))
    assert (code, env["status"], env["reasonCode"]) == (2, "ERROR", "INVALID_JSON")
    assert env["exitCode"] == ReasonCode.INVALID_JSON.exit_code


def test_non_verify_command_prints_error_for_exit_4_code(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], two_releases: dict
) -> None:
    from tests.conftest import _make_sample_web_repo
    from uxui_cli.lifecycle import init_project

    repo = _make_sample_web_repo(tmp_path)
    init_project(repo, **stack_inputs(repo), hosts=["codex"], profile="saas-erp-crm",
                 artifact_zip=Path(two_releases["r1"]["consumerZip"]), trust_catalog=trusting(Path(two_releases["r1"]["consumerZip"])), artifact_sha256=two_releases["r1"]["consumerZipSha256"], apply=True)
    tokens_css = repo / "vendor/rulebook/tokens/tokens.css"
    tokens_css.write_text(tokens_css.read_text(encoding="utf-8") + "\n/* tampered */\n", encoding="utf-8")
    code, env = _run(capsys, "context", "--project", str(repo))
    assert (code, env["status"], env["reasonCode"], env["exitCode"]) == (4, "ERROR", "PIN_MISMATCH", 4)
    code, env = _run(capsys, "verify", "--project", str(repo))
    assert (code, env["status"], env["reasonCode"]) == (4, "BLOCKED", "PIN_MISMATCH")


def test_browser_unavailable_is_check_level_not_run_without_exit_code() -> None:
    """Story 1.4: case-level NOT_RUN; the suite's exit 3 comes from its aggregated status."""
    rc = ReasonCode.BROWSER_UNAVAILABLE
    assert (rc.level, rc.status, rc.exit_code) == (Level.CHECK, Status.NOT_RUN, None)
    status, code = decide_run([rc])
    assert (status, code) == (Status.NOT_RUN, "BROWSER_UNAVAILABLE")
    assert exit_code(status) == 3
    assert aggregate_status([Status.PASS, rc.status]) is Status.NOT_RUN
    assert aggregate_status([Status.FAIL, rc.status]) is Status.FAIL
