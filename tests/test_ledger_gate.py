"""SM-1 release gate fixtures (Story 1.1): block / pass / block / block / block, plus PR mode."""
from __future__ import annotations

import copy
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from tests.ledger.constants import LEDGER_PATH, MINIMUM_RELEASE, RELEASE_ORDER
from tests.ledger.gate import check_gate, check_pr, parse_version, pyproject_version, releases_passed
from tests.ledger.history_ids import history_list_errors, read_deferred
from tests.ledger.store import read_ledger

REPO_ROOT = Path(__file__).resolve().parents[1]
HISTORY_IDS = REPO_ROOT / "tests/history_parity_ids.txt"
# The gate CLI runs `pytest --collect-only` over tests/ before judging.
GATE_CLI_TIMEOUT_SEC = 600


def _node(entry_id: str) -> str:
    return f"tests/test_fixture.py::test_{entry_id.lower().replace('-', '_')}_fixed"


def _close(ledger: dict[str, Any], evidence: dict[str, Any], ids: list[str]) -> None:
    for entry_id in ids:
        node = _node(entry_id)
        ledger["entries"][entry_id].update(status="closed", tests=[node], fixTests=[])
        evidence["pr"][node] = "passed"
        evidence["baseline"][node] = "failed-assertion"


def _closed_through(release: str, *, keep_open: tuple[str, ...] = ()) -> tuple[dict[str, Any], dict[str, Any]]:
    """Ledger with every minimum ID due at or before `release` closed with evidence, except keep_open."""
    ledger = copy.deepcopy(read_ledger(LEDGER_PATH))
    # Only the PRD §7.2 minimum set: entries closed by stories (e.g. TP-06) have no fixture evidence.
    ledger["entries"] = {k: v for k, v in ledger["entries"].items() if k in MINIMUM_RELEASE}
    evidence: dict[str, Any] = {"pr": {}, "baseline": {}}
    limit = RELEASE_ORDER.index(release)
    ids = [i for i, r in MINIMUM_RELEASE.items() if RELEASE_ORDER.index(r) <= limit and i not in keep_open]
    _close(ledger, evidence, ids)
    # Entries due after `release` that a story already closed for real (e.g. E2E-04, Story 9.1) start open here.
    later = [i for i, r in MINIMUM_RELEASE.items() if RELEASE_ORDER.index(r) > limit]
    for entry_id in (*keep_open, *later):  # an entry a story closed for real (e.g. LC-01, Story 2.4) starts open here
        ledger["entries"][entry_id].update(status="open", tests=[], fixTests=[])
    for entry_id, due in MINIMUM_RELEASE.items():  # Story 5.3: an entry of a later release closed early (E2E-03)
        if RELEASE_ORDER.index(due) > limit:
            ledger["entries"][entry_id].update(status="open", tests=[], fixTests=[])
    return ledger, evidence


def test_gate_open_r1_id_at_r1_blocks() -> None:
    ledger, evidence = _closed_through("R1", keep_open=("LC-01",))
    errors = check_gate(ledger, "R1", evidence)
    assert errors == ["LC-01: due at R1 but status is 'open'"]


def test_gate_open_r2_id_at_r1_passes() -> None:
    ledger, evidence = _closed_through("R1")
    assert ledger["entries"]["E2E-01"]["status"] == "open"
    assert check_gate(ledger, "R1", evidence) == []


def test_gate_open_r2_id_at_r2_blocks() -> None:
    ledger, evidence = _closed_through("R2", keep_open=("E2E-01",))
    assert check_gate(ledger, "R2", evidence) == ["E2E-01: due at R2 but status is 'open'"]


def test_gate_reopened_r1_id_at_r3_blocks() -> None:
    ledger, evidence = _closed_through("R3")
    assert check_gate(ledger, "R3", evidence) == []
    ledger["entries"]["LC-02"]["status"] = "open"
    assert check_gate(ledger, "R3", evidence) == ["LC-02: due at R3 but status is 'open'"]


def test_gate_open_r4_id_at_r4_blocks() -> None:
    ledger, evidence = _closed_through("R4", keep_open=("CT-01",))
    assert check_gate(ledger, "R4", evidence) == ["CT-01: due at R4 but status is 'open'"]


def test_gate_extra_severe_entries_checked_from_r4_only() -> None:
    ledger, evidence = _closed_through("R4")
    ledger["entries"]["DOC-01"] = {"fr": [], "proof": "baseline-cli", "release": "R2", "severity": "high", "status": "open", "tests": []}
    ledger["entries"]["DOC-02"] = {"fr": [], "proof": "baseline-cli", "release": "R2", "severity": "medium", "status": "open", "tests": []}
    assert check_gate(ledger, "R3", evidence) == []
    assert check_gate(ledger, "R4", evidence) == ["DOC-01: due at R4 but status is 'open'"]


def test_gate_rejects_missing_id_and_deferred_release() -> None:
    ledger, evidence = _closed_through("R1")
    del ledger["entries"]["MV-01"]
    ledger["entries"]["E2E-01"]["release"] = "R3"
    errors = check_gate(ledger, "R1", evidence)
    assert "MV-01: minimum-set ID missing from ledger" in errors
    assert "E2E-01: release 'R3' differs from PRD §7.2 (R2)" in errors


def test_gate_requires_evidence_of_the_right_kind() -> None:
    ledger, evidence = _closed_through("R1")
    evidence["baseline"][_node("LC-01")] = "failed-other"
    evidence["pr"][_node("LC-02")] = "failed-assertion"
    evidence["baseline"].pop(_node("LC-08"))  # LC-08 is post-fix-only: no baseline evidence needed
    errors = check_gate(ledger, "R1", evidence)
    assert len(errors) == 2
    assert errors[0].startswith("LC-01: baseline-cli test") and "'failed-other'" in errors[0]
    assert errors[1].startswith("LC-02: test") and "PR outcome 'failed-assertion'" in errors[1]


def test_pr_mode_before_due_still_checks_structure_and_evidence() -> None:
    ledger, evidence = _closed_through("R1")
    collected = sorted(evidence["pr"])
    assert releases_passed("4.0.0a1") == []
    assert check_pr(ledger, "4.0.0a1", evidence, collected, REPO_ROOT) == []
    ledger["entries"]["CT-02"].update(status="closed", tests=[])
    evidence["pr"][_node("TP-01")] = "failed-other"
    errors = check_pr(ledger, "4.0.0a1", {"pr": evidence["pr"]}, collected, REPO_ROOT)
    assert "CT-02: closed entry has no tests" in errors
    assert any(e.startswith("TP-01: test") and "'failed-other'" in e for e in errors)


def test_history_parity_ids_defer_only_tests_that_did_not_run() -> None:
    """Public CI deselects `history_parity` tests: a listed test with no PR outcome is left to the history gate; a
    listed test that ran and failed, or an unlisted test with no outcome, still blocks."""
    ledger, evidence = _closed_through("R1")
    collected = sorted(evidence["pr"])
    deselected, failed, missing = _node("LC-01"), _node("LC-02"), _node("LC-03")
    evidence["pr"].pop(deselected)
    evidence["pr"][failed] = "failed-assertion"
    evidence["pr"].pop(missing)
    deferred = frozenset({deselected, failed})
    errors = check_pr(ledger, "4.0.0-alpha.2", {"pr": evidence["pr"]}, collected, REPO_ROOT, deferred)
    assert not any(e.startswith("LC-01:") for e in errors), errors
    assert any(e.startswith("LC-02: test") and "'failed-assertion'" in e for e in errors), errors
    assert any(e.startswith("LC-03: test") and "None" in e for e in errors), errors
    strict = check_pr(ledger, "4.0.0-alpha.2", {"pr": evidence["pr"]}, collected, REPO_ROOT)
    assert any(e.startswith("LC-01: test") and "None" in e for e in strict), strict


def test_pr_mode_checks_every_passed_milestone() -> None:
    ledger, evidence = _closed_through("R1", keep_open=("MV-02",))
    collected = sorted(evidence["pr"])
    for version in ("4.0.0-alpha.2", "4.0.0a2", "4.0.0-alpha.3"):
        assert "MV-02: due at R1 but status is 'open'" in check_pr(ledger, version, evidence, collected, REPO_ROOT)
    assert check_pr(ledger, "4.0.0-alpha.1", evidence, collected, REPO_ROOT) == []


@pytest.mark.parametrize(
    ("version", "passed"),
    [("4.0.0a1", []), ("4.0.0-alpha.2", ["R1"]), ("4.0.0-alpha.4", ["R1", "R2", "R3"]), ("4.0.0b1", ["R1", "R2", "R3", "R4"]), ("4.0.0", ["R1", "R2", "R3", "R4"])],
)
def test_releases_passed_by_version(version: str, passed: list[str]) -> None:
    assert releases_passed(version) == passed


def test_parse_version_orders_prereleases() -> None:
    assert parse_version("4.0.0-alpha.9") < parse_version("4.0.0-alpha.10") < parse_version("4.0.0b1") < parse_version("4.0.0")
    with pytest.raises(ValueError):
        parse_version("four")


def _gate_cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "tests.ledger.gate", *args],
        cwd=str(REPO_ROOT), capture_output=True, encoding="utf-8", timeout=GATE_CLI_TIMEOUT_SEC,
    )


def test_gate_cli_release_and_pr_mode_on_committed_ledger(tmp_path: Path) -> None:
    blocked = _gate_cli("--release", "R1")
    # Every R1 entry is closed (MV-02 by Story 3.5, LC-14 by Stories 2.4, 2.11, 2.12); without evidence the gate
    # still blocks, on the closed entries' missing baseline and PR outcomes only.
    assert blocked.returncode == 1 and "due at R1" not in blocked.stderr
    assert "has baseline outcome None" in blocked.stderr
    closed_tests = [t for e in read_ledger(LEDGER_PATH)["entries"].values() if e["status"] == "closed" for t in e["tests"] + e.get("fixTests", [])]
    pyproject = str(REPO_ROOT / "pyproject.toml")
    # Without outcomes, PR mode blocks on exactly the closed entries' missing PR evidence.
    bare = _gate_cli("--pyproject", pyproject)
    blocks = [line for line in bare.stderr.splitlines() if line.startswith("BLOCK:")]
    assert all("has PR outcome None, expected 'passed'" in line for line in blocks), bare.stderr
    assert len(blocks) == len(closed_tests) and bare.returncode == (1 if closed_tests else 0)
    # With every closed entry's test passing (the CI step passes the real outcome file), PR mode passes.
    outcomes = tmp_path / "pr-outcomes.json"
    outcomes.write_text(json.dumps({"outcomes": {t: "passed" for t in closed_tests}, "uxuiCliModule": None}), encoding="utf-8")
    pr = _gate_cli("--pyproject", pyproject, "--pr-outcomes", str(outcomes))
    assert pr.returncode == 0, pr.stdout + pr.stderr
    # The milestones of the declared version: none at 4.0.0-alpha.1, R1 at 4.0.0-alpha.2 (every R1 entry closed).
    passed = ", ".join(releases_passed(pyproject_version(Path(pyproject)))) or "none"
    assert f"milestones passed: {passed})" in pr.stdout


def test_history_parity_list_must_equal_the_marked_tests() -> None:
    """Strict list: an ID listed but not marked, and a marked test not listed, each block; equal sets give none."""
    marked = ["tests/test_a.py::test_history", "tests/test_b.py::test_history[x]"]
    assert history_list_errors(frozenset(marked), marked) == []
    errors = history_list_errors(frozenset({marked[0], "tests/test_c.py::test_public"}), marked)
    assert errors == [
        "history gate list: tests/test_c.py::test_public is listed but not a collected history_parity test",
        "history gate list: tests/test_b.py::test_history[x] is marked history_parity but not listed",
    ], errors


def test_gate_cli_blocks_a_history_list_that_differs_from_the_marked_tests(tmp_path: Path) -> None:
    listed = read_deferred(HISTORY_IDS)
    public, dropped = "tests/test_ledger_gate.py::test_parse_version_orders_prereleases", sorted(listed)[0]
    bad = tmp_path / "history_parity_ids.txt"
    bad.write_text("".join(f"{n}\n" for n in sorted((listed - {dropped}) | {public})), encoding="utf-8")
    pyproject = str(REPO_ROOT / "pyproject.toml")
    proc = _gate_cli("--pyproject", pyproject, "--history-parity-ids", str(bad))
    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert f"BLOCK: history gate list: {public} is listed but not a collected history_parity test" in proc.stderr
    assert f"BLOCK: history gate list: {dropped} is marked history_parity but not listed" in proc.stderr
    committed = _gate_cli("--pyproject", pyproject, "--history-parity-ids", str(HISTORY_IDS))
    assert "history gate list:" not in committed.stderr, committed.stderr
