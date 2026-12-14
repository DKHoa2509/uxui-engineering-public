"""Audit regression ledger: the committed file is valid, and every ledger rule rejects a bad ledger."""
from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

import pytest

from tests.ledger.constants import BASELINE_COMMIT, GATE_SIZES, LEDGER_PATH, MINIMUM_RELEASE, RELEASE_ORDER
from tests.ledger.ledger import collect_node_ids, finding_ids_in_name, load_and_validate, structure_errors
from tests.ledger.store import canonical_text, read_ledger

REPO_ROOT = Path(__file__).resolve().parents[1]
# LC-03 moved to baseline-cli in Story 2.6a (its AC requires a deterministic CLI proof).
POST_FIX_ONLY = {"LC-08"}
# PRD §7.2 entries closed since Story 1.1, each by the story named here.
CLOSED_BY_STORY = {"TP-04": "1.5", "TP-01": "1.7", "TP-03": "1.8", "MV-06": "1.8", "LC-01": "2.4", "LC-06": "2.4",
                   "LC-02": "2.5", "LC-03": "2.6a", "LC-05": "2.7", "MV-01": "3.2",
                   "MV-02": "3.5", "TP-02": "3.5"}
CLOSED_BY_STORY.update({"MV-03": "4.2", "MV-04": "4.2"})  # Epic 4 track, kept apart for merges
CLOSED_BY_STORY.update({"MV-05": "4.3"})  # Epic 4 track, kept apart for merges
CLOSED_BY_STORY.update({"LC-07": "2.9"})  # Epic 2 track, kept apart for merges
CLOSED_BY_STORY.update({"LC-04": "2.10a"})  # Epic 2 track, kept apart for merges
CLOSED_BY_STORY.update({"LC-08": "2.11"})  # Epic 4 track (lifecycle story pulled forward), kept apart for merges
CLOSED_BY_STORY.update({"E2E-03": "5.3"})  # Epic 5 track (`init` half; the `doctor` half adds its test later)
CLOSED_BY_STORY.update({"E2E-04": "9.1", "SA-01": "9.1"})  # Epic 9 track, kept apart for merges
CLOSED_BY_STORY.update({"SA-06": "8.3"})  # Epic 8 track, kept apart for merges
CLOSED_BY_STORY.update({"SA-02": "8.6"})  # Epic 8 track, kept apart for merges
CLOSED_BY_STORY.update({"SA-03": "8.8", "SA-04": "8.8"})  # Epic 8 track, kept apart for merges
CLOSED_BY_STORY.update({"SA-05": "8.9"})  # Epic 8 track, kept apart for merges
CLOSED_BY_STORY.update({"E2E-01": "6.2", "E2E-02": "6.2"})  # Epic 6 track, kept apart for merges


@pytest.fixture(scope="module")
def collected() -> list[str]:
    return collect_node_ids(REPO_ROOT)


@pytest.fixture()
def ledger() -> dict[str, Any]:
    """Committed ledger reduced to the PRD §7.2 minimum set: rule tests feed their own collected ids,
    so entries outside that set (closed with real tests by later stories, e.g. TP-06) are left out,
    and entries of the set closed by a later story (CLOSED_BY_STORY) start open again here."""
    data = copy.deepcopy(read_ledger(LEDGER_PATH))
    data["entries"] = {k: v for k, v in data["entries"].items() if k in MINIMUM_RELEASE}
    for entry_id in CLOSED_BY_STORY:
        data["entries"][entry_id].update(status="open", tests=[], fixTests=[])
    return data


def _write(tmp_path: Path, data: dict[str, Any], text: str | None = None) -> Path:
    path = tmp_path / "ledger.json"
    path.write_bytes((text if text is not None else canonical_text(data)).encode("utf-8"))
    return path


def _module(root: Path, name: str, body: str) -> str:
    """Create root/tests/<name>.py and return its module node-id prefix."""
    (root / "tests").mkdir(parents=True, exist_ok=True)
    (root / "tests" / f"{name}.py").write_text(body, encoding="utf-8")
    return f"tests/{name}.py"


def test_ledger_file_passes_schema_format_and_structure(collected: list[str]) -> None:
    data, errors = load_and_validate(LEDGER_PATH)
    assert errors == []
    assert structure_errors(data, collected, REPO_ROOT) == []


def test_ledger_matches_prd_table_and_starts_open() -> None:
    data = read_ledger(LEDGER_PATH)
    assert data["schemaVersion"] == 1 and data["baselineCommit"] == BASELINE_COMMIT
    entries = data["entries"]
    assert set(MINIMUM_RELEASE) <= set(entries)
    for entry_id, release in MINIMUM_RELEASE.items():
        entry = entries[entry_id]
        assert entry["release"] == release, entry_id
        if entry_id in CLOSED_BY_STORY:
            assert entry["status"] == "closed" and entry["tests"], entry_id
        else:
            assert entry["status"] == "open" and entry["tests"] == [], entry_id
        assert entry["proof"] == ("post-fix-only" if entry_id in POST_FIX_ONLY else "baseline-cli"), entry_id
        assert entry["fr"] and entry["severity"] in ("critical", "high"), entry_id
    for release in RELEASE_ORDER:
        due = [i for i, r in MINIMUM_RELEASE.items() if RELEASE_ORDER.index(r) <= RELEASE_ORDER.index(release)]
        assert len(due) == GATE_SIZES[release]


def test_rule_closed_entry_without_tests(ledger: dict[str, Any], tmp_path: Path) -> None:
    ledger["entries"]["LC-01"]["status"] = "closed"
    errors = structure_errors(ledger, [], tmp_path)
    assert any("LC-01" in e and "no tests" in e for e in errors)


def test_rule_test_not_collected(ledger: dict[str, Any], tmp_path: Path) -> None:
    node = "tests/test_lifecycle.py::test_lc_01_update_keeps_customer_file"
    ledger["entries"]["LC-01"].update(status="closed", tests=[node])
    errors = structure_errors(ledger, [], tmp_path)
    assert any("LC-01" in e and node in e and "collect-only" in e for e in errors)


def test_rule_test_name_must_contain_entry_id(ledger: dict[str, Any], tmp_path: Path) -> None:
    node = "tests/test_lifecycle.py::test_update_keeps_customer_file"
    ledger["entries"]["LC-01"].update(status="closed", tests=[node])
    errors = structure_errors(ledger, [node], tmp_path)
    assert any("LC-01" in e and node in e and "does not contain" in e for e in errors)


@pytest.mark.parametrize(
    ("entry_id", "name"),
    [("TP-01", "test_TP_01_wheel"), ("TP-01", "test_tp01_wheel"), ("E2E-05", "test_e2e_05_rules"), ("SA-07", "test_sa-07_x")],
)
def test_rule_id_matching_ignores_case_dash_and_underscore(ledger: dict[str, Any], tmp_path: Path, entry_id: str, name: str) -> None:
    node = f"tests/test_x.py::{name}"
    ledger["entries"][entry_id].update(status="closed", tests=[node])
    assert structure_errors(ledger, [node], tmp_path) == []


def test_rule_missing_minimum_id(ledger: dict[str, Any], tmp_path: Path) -> None:
    del ledger["entries"]["SA-07"]
    errors = structure_errors(ledger, [], tmp_path)
    assert any(e.startswith("SA-07:") and "missing" in e for e in errors)


def test_rule_unlisted_test_carrying_finding_id(ledger: dict[str, Any], tmp_path: Path) -> None:
    node = "tests/test_mcp.py::test_mv_03_non_string_method"
    errors = structure_errors(ledger, [node, "tests/test_x.py::test_contract01_is_not_an_id"], tmp_path)
    assert errors == [f"MV-03: test {node} carries the finding ID but is not listed in the ledger entry"]


def test_finding_id_detection_respects_boundaries() -> None:
    assert finding_ids_in_name("test_lc_01_and_lc02_x") == ["LC-01", "LC-02"]
    assert finding_ids_in_name("test_E2E_05_rules[param]") == ["E2E-05"]
    assert finding_ids_in_name("test_contract01_x") == []
    assert finding_ids_in_name("test_l01_l03_fresh_init") == []


def test_rule_post_fix_only_needs_proof_reason(ledger: dict[str, Any], tmp_path: Path) -> None:
    del ledger["entries"]["LC-08"]["proofReason"]
    assert any("LC-08" in e and "proofReason" in e for e in structure_errors(ledger, [], tmp_path))
    _, errors = load_and_validate(_write(tmp_path, ledger))
    assert any("LC-08" in e and "proofReason" in e for e in errors)


@pytest.mark.parametrize(
    ("source", "bad"),
    [
        ("from uxui_cli.lifecycle import init_project\n", "uxui_cli.lifecycle"),
        ("import uxui_cli.constants\n", "uxui_cli.constants"),
        ("from uxui_cli import constants\n", "uxui_cli.constants"),
        ("def helper():\n    import uxui_cli.verifier\n", "uxui_cli.verifier"),
        ("import importlib\nimportlib.import_module('uxui_cli.lifecycle')\n", "uxui_cli.lifecycle"),
        ("__import__('uxui_cli.kernel')\n", "uxui_cli.kernel"),
    ],
)
def test_rule_baseline_cli_test_imports_only_main(ledger: dict[str, Any], tmp_path: Path, source: str, bad: str) -> None:
    node = _module(tmp_path, "test_lc", source + "def test_lc_01_x():\n    pass\n") + "::test_lc_01_x"
    ledger["entries"]["LC-01"].update(status="closed", tests=[node])
    errors = structure_errors(ledger, [node], tmp_path)
    assert any("LC-01" in e and node in e and bad in e for e in errors)


def test_rule_baseline_cli_allows_main_import(ledger: dict[str, Any], tmp_path: Path) -> None:
    body = "import uxui_cli.main\nfrom uxui_cli import main\nfrom uxui_cli.main import main as m\ndef test_lc_01_x():\n    pass\n"
    node = _module(tmp_path, "test_lc", body) + "::test_lc_01_x"
    ledger["entries"]["LC-01"].update(status="closed", tests=[node])
    assert structure_errors(ledger, [node], tmp_path) == []


def test_format_rejects_crlf_unsorted_and_duplicate_keys(ledger: dict[str, Any], tmp_path: Path) -> None:
    _, errors = load_and_validate(_write(tmp_path, ledger, canonical_text(ledger).replace("\n", "\r\n")))
    assert any("CR" in e for e in errors)
    unsorted = dict(reversed(list(ledger.items())))
    _, errors = load_and_validate(_write(tmp_path, ledger, json.dumps(unsorted, ensure_ascii=False, indent=2) + "\n"))
    assert any("not canonical" in e for e in errors)
    _, errors = load_and_validate(_write(tmp_path, ledger, '{"schemaVersion": 1, "schemaVersion": 1}\n'))
    assert any("duplicate JSON key" in e for e in errors)


def test_schema_rejects_bad_fields_and_accepts_extra_findings(ledger: dict[str, Any], tmp_path: Path) -> None:
    ledger["entries"]["DOC-01"] = {"fr": [], "proof": "post-fix-only", "proofReason": "docs only", "release": "R3",
                                   "severity": "medium", "status": "open", "tests": []}
    ledger["entries"]["LC-U5"] = {"fr": ["FR-39"], "proof": "baseline-cli", "release": "R1", "severity": "low",
                                  "status": "open", "tests": []}
    _, errors = load_and_validate(_write(tmp_path, ledger))
    assert errors == []
    ledger["entries"]["LC-01"]["severity"] = "blocker"
    ledger["entries"]["LC-02"]["release"] = "R5"
    ledger["baselineCommit"] = "0" * 40
    _, errors = load_and_validate(_write(tmp_path, ledger))
    assert any("LC-01" in e and "blocker" in e for e in errors)
    assert any("LC-02" in e and "R5" in e for e in errors)
    assert any("baselineCommit must be" in e for e in errors)


def test_rule_fix_tests_named_collected_and_free_to_import_uxui_cli(ledger: dict[str, Any], tmp_path: Path) -> None:
    # Epic 1 review H1: post-fix tests of a baseline-cli entry are listed in `fixTests`, never run on the baseline.
    base = _module(tmp_path, "test_lc", "def test_lc_01_x():\n    pass\n") + "::test_lc_01_x"
    fix = _module(tmp_path, "test_lc_fix", "import uxui_cli.lifecycle\ndef test_lc_01_fix():\n    pass\n") + "::test_lc_01_fix"
    ledger["entries"]["LC-01"].update(status="closed", tests=[base], fixTests=[fix])
    assert structure_errors(ledger, [base, fix], tmp_path) == []
    assert any("LC-01" in e and "collect-only" in e for e in structure_errors(ledger, [base], tmp_path))
    ledger["entries"]["LC-01"]["fixTests"] = ["tests/test_lc_fix.py::test_unnamed"]
    assert any("does not contain" in e for e in structure_errors(ledger, [base, "tests/test_lc_fix.py::test_unnamed"], tmp_path))
    ledger["entries"]["LC-02"].update(fixTests=[fix.replace("lc_01", "lc_02")])
    assert any("LC-02" in e and "open entry lists fixTests" in e for e in structure_errors(ledger, [], tmp_path))
