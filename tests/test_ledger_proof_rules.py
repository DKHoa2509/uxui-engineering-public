"""Story 1.1 proof rules (FR-39, AD-19), Epic 1 review M1/M2/L2: what `tests.ledger.proof` accepts as evidence.

The judge is fed synthetic payloads and call logs; no baseline worktree is needed except the repo's own
`uxui_cli` as the "baseline" package (its digest is what an unchanged install copy must match).
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from tests.ledger import proof
from tests.ledger.cli import PACKAGE_DIR_NAME, package_tree_digest
from tests.ledger.constants import OUTCOME_FAILED_ASSERTION, OUTCOME_PASSED, finding_marker
from tests.ledger.outcome_plugin import classify

REPO = Path(__file__).resolve().parents[1]
NODE = "tests/test_x.py::test_tp_01_x"
FINDINGS = {NODE: ["TP-01"]}


def _call(**over: object) -> dict[str, object]:
    call: dict[str, object] = {"test": NODE, "args": ["--version"], "usageRejected": False,
                               "module": str(REPO / PACKAGE_DIR_NAME / "main.py"),
                               "moduleTreeDigest": package_tree_digest(REPO / PACKAGE_DIR_NAME)}
    call.update(over)
    return call


def _payload(outcome: str = OUTCOME_FAILED_ASSERTION, message: str = f"{finding_marker('TP-01')} leaked") -> dict:
    return {"outcomes": {NODE: outcome}, "messages": {NODE: message}}


def _judge(payload: dict, calls: list[dict[str, object]]) -> list[str]:
    return proof.judge([NODE], payload, calls, REPO, OUTCOME_FAILED_ASSERTION, findings=FINDINGS)


def test_proof_accepts_the_finding_assertion() -> None:
    assert _judge(_payload(), [_call()]) == []


@pytest.mark.parametrize("message", ["assert 1 == 0", f"{finding_marker('TP-03')} other finding", ""])
def test_m1_proof_rejects_an_assertion_that_is_not_the_findings_own(message: str) -> None:
    errors = _judge(_payload(message=message), [_call()])
    assert any("not the finding's own" in e for e in errors), errors


def test_m1_marker_of_every_entry_listing_the_node_is_required() -> None:
    payload = _payload(message=f"{finding_marker('TP-01')} x")
    errors = proof.judge([NODE], payload, [_call()], REPO, OUTCOME_FAILED_ASSERTION, findings={NODE: ["TP-01", "TP-03"]})
    assert any("TP-03" in e for e in errors), errors


@pytest.mark.parametrize("outcome", ["skipped", "failed-other", "error", OUTCOME_PASSED, None])
def test_m2_proof_rejects_outcomes_other_than_failed_assertion(outcome: str | None) -> None:
    payload = {"outcomes": {NODE: outcome} if outcome else {}, "messages": {}}
    errors = _judge(payload, [_call()])
    assert any("outcome" in e for e in errors), errors


def test_m2_proof_rejects_argparse_rejection_and_missing_cli_call() -> None:
    assert any("argparse rejected" in e for e in _judge(_payload(), [_call(usageRejected=True)]))
    assert any("no CLI call" in e for e in _judge(_payload(), []))


def test_m2_proof_rejects_cli_module_outside_the_baseline(tmp_path: Path) -> None:
    foreign = tmp_path / PACKAGE_DIR_NAME / "main.py"
    errors = _judge(_payload(), [_call(module=str(foreign), moduleTreeDigest="0" * 64)])
    assert any("outside the baseline worktree" in e for e in errors), errors
    errors = _judge(dict(_payload(), uxuiCliModule=str(foreign)), [_call()])
    assert any("pytest process imported uxui_cli" in e for e in errors), errors


def test_m2_plugin_counts_only_call_phase_assertion_errors_as_failed_assertion() -> None:
    assert classify("call", "failed", True) == OUTCOME_FAILED_ASSERTION
    assert classify("call", "failed", False) == "failed-other"
    assert classify("setup", "failed", True) == "error"
    assert classify("call", "skipped", False) == "skipped"


def test_l2_zero_baseline_entries_still_write_the_evidence_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    tests_dir = tmp_path / "tests"
    tests_dir.mkdir()
    ledger = json.loads((REPO / "tests" / proof.LEDGER_FILE).read_text(encoding="utf-8"))
    for entry in ledger["entries"].values():
        entry["proof"] = "post-fix-only"
    (tests_dir / proof.LEDGER_FILE).write_text(json.dumps(ledger), encoding="utf-8")
    monkeypatch.setattr(proof, "check_baseline", lambda *_a: [])
    monkeypatch.setattr(proof, "run_nodes", lambda *_a: ({"outcomes": {proof.FAKE_RELEASE_SELFTEST: OUTCOME_PASSED}},
                                                          [{"test": proof.FAKE_RELEASE_SELFTEST, "args": [], "module": str(REPO / PACKAGE_DIR_NAME / "main.py")}]))
    out = tmp_path / "out"
    code = proof.main(["--python", "py", "--baseline-root", str(REPO), "--tests-dir", str(tests_dir), "--out", str(out)])
    assert code == 0
    assert json.loads((out / "baseline-evidence.json").read_text(encoding="utf-8")) == {"baseline": {}}
