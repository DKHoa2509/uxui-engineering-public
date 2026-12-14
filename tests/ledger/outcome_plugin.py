"""pytest plugin: record one outcome per node id into the JSON file named by UXUI_LEDGER_OUTCOMES.

Load with `python -m pytest -p tests.ledger.outcome_plugin ...`. Output:
{"outcomes": {nodeid: outcome}, "messages": {nodeid: assertion message}, "uxuiCliModule": path or null}.
A call-phase failure counts as `failed-assertion` only when the raised exception is an AssertionError;
setup/teardown failures are `error`. `messages` keeps the AssertionError text of each `failed-assertion`
node so proof.py can check it is the finding's own assertion (`finding_marker`). Standard library + pytest only.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any, Generator

import pytest

from .constants import (
    ENV_OUTCOMES,
    FAILURE_MESSAGE_MAX_CHARS,
    OUTCOME_ERROR,
    OUTCOME_FAILED_ASSERTION,
    OUTCOME_FAILED_OTHER,
    OUTCOME_PASSED,
    OUTCOME_SKIPPED,
)

_OUTCOMES: dict[str, str] = {}
_MESSAGES: dict[str, str] = {}
# Worse outcome wins when a node reports several phases (e.g. passed call, failing teardown).
_SEVERITY = [OUTCOME_PASSED, OUTCOME_SKIPPED, OUTCOME_FAILED_ASSERTION, OUTCOME_FAILED_OTHER, OUTCOME_ERROR]


def classify(when: str, outcome: str, is_assertion: bool) -> str:
    if outcome == "passed":
        return OUTCOME_PASSED
    if outcome == "skipped":
        return OUTCOME_SKIPPED
    if when != "call":
        return OUTCOME_ERROR
    return OUTCOME_FAILED_ASSERTION if is_assertion else OUTCOME_FAILED_OTHER


def _record(node_id: str, outcome: str) -> None:
    prev = _OUTCOMES.get(node_id)
    if prev is None or _SEVERITY.index(outcome) > _SEVERITY.index(prev):
        _OUTCOMES[node_id] = outcome


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item: pytest.Item, call: pytest.CallInfo[Any]) -> Generator[None, Any, None]:
    result = yield
    report = result.get_result()
    if report.when == "call" or report.outcome != "passed":
        is_assertion = call.excinfo is not None and call.excinfo.errisinstance(AssertionError)
        # xfail reports as skipped; a strict xpass fails without an exception.
        _record(item.nodeid, classify(report.when, report.outcome, is_assertion))
        if is_assertion and report.when == "call" and call.excinfo is not None:
            _MESSAGES[item.nodeid] = str(call.excinfo.value)[:FAILURE_MESSAGE_MAX_CHARS]


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    target = os.environ.get(ENV_OUTCOMES)
    if not target:
        return
    module = sys.modules.get("uxui_cli")
    payload = {
        "outcomes": dict(sorted(_OUTCOMES.items())),
        "messages": dict(sorted(_MESSAGES.items())),
        "uxuiCliModule": os.path.abspath(module.__file__) if module is not None and module.__file__ else None,
    }
    Path(target).write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
