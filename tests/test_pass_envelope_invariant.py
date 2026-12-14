"""Story 7.5b AC 2 (FR-51, FR-52; AD-5, AD-14): the property test on every verify Envelope of the suite.

`tests/conftest.py` wraps `verify.run._run_verify` for every test (Epics 5, 6 and 7 included) and fails the test
whose Envelope breaks `tests.pass_invariant.pass_violations`. These tests check that the hook is in place and that each
condition is caught, by name, on an Envelope that is otherwise a valid `PASS`.
"""
from __future__ import annotations

import importlib
from typing import Any

import pytest

from tests.conftest import VERIFY_RUN_MODULE
from tests.pass_invariant import EMPTY_FIELDS, FORBIDDEN_CODES, ZERO_FIELDS, pass_violations

CLEAN: dict[str, Any] = {"status": "PASS", "scope": "full", "reasonCodes": [], "appScopes": {"web": {"status": "PASS"}},
                         **{f: 0 for f in ZERO_FIELDS}, **{f: [] for f in EMPTY_FIELDS}}


def test_story_7_5b_ac2_hook_checks_every_verify_envelope() -> None:
    run = importlib.import_module(VERIFY_RUN_MODULE)  # the engine module conftest wraps, reached as conftest does
    assert run._run_verify.__name__ == "checked"  # the conftest wrapper, not the engine function


def test_story_7_5b_ac2_clean_pass_envelope_has_no_violation() -> None:
    assert pass_violations(CLEAN) == []
    assert pass_violations({**CLEAN, "appScopes": {"web": {"status": "PASS"}, "legacy": {"status": "N/A"}}}) == []


@pytest.mark.parametrize("field", ZERO_FIELDS)
def test_story_7_5b_ac2_non_zero_count_breaks_pass(field: str) -> None:
    assert pass_violations({**CLEAN, field: 1}) == [f"{field}=1"]


@pytest.mark.parametrize("field", EMPTY_FIELDS)
def test_story_7_5b_ac2_non_empty_list_breaks_pass(field: str) -> None:
    assert pass_violations({**CLEAN, field: [{"x": 1}]}) == [f"{field} not empty"]


def test_story_7_5b_ac2_bridge_in_use_breaks_pass() -> None:
    found = pass_violations({**CLEAN, "tokenBridgeInUse": ["web"], "bridgedTokenUsageCount": 0})
    assert found == ["tokenBridgeInUse not empty"]


@pytest.mark.parametrize("scope", ["changed", "staged"])
def test_story_7_5b_ac2_partial_scope_breaks_pass(scope: str) -> None:
    assert pass_violations({**CLEAN, "scope": scope}) == [f"scope={scope!r}"]


@pytest.mark.parametrize("status", ["FAIL", "NO_NEW_ISSUES", "PARTIAL", "NOT_RUN"])
def test_story_7_5b_ac2_app_scope_status_other_than_pass_or_na_breaks_pass(status: str) -> None:
    assert pass_violations({**CLEAN, "appScopes": {"web": {"status": status}}}) == [f"appScopes.web.status={status}"]


@pytest.mark.parametrize("code", sorted(FORBIDDEN_CODES))
def test_story_7_5b_ac2_unchecked_part_reason_code_breaks_pass(code: str) -> None:
    assert pass_violations({**CLEAN, "reasonCodes": [code]}) == [f"reasonCodes has {code}"]


@pytest.mark.parametrize("code", ["UNSUPPORTED_SOURCE_FILE", "ADAPTER_DEPENDENCY_MISSING", "RULE_NOT_IN_RUNTIME"])
def test_story_7_5b_ac2_file_or_check_not_run_breaks_pass(code: str) -> None:
    found = pass_violations({**CLEAN, "reasonCodes": [code]})
    assert len(found) == 1 and found[0].endswith(f"code {code}")


@pytest.mark.parametrize("status", ["NO_NEW_ISSUES", "PARTIAL", "FAIL", "NOT_RUN", "ERROR"])
def test_story_7_5b_ac2_app_scope_pass_in_a_run_that_is_not_pass(status: str) -> None:
    env = {"status": status, "appScopes": {"web": {"status": "PASS"}, "admin": {"status": "FAIL"}}}
    assert pass_violations(env) == [f"appScopes.web.status=PASS in a {status} run"]
