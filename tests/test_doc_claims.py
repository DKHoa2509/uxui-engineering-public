"""Story 1.10 (FR-58, AD-19; audit DOC-01, DOC-02, DOC-03, DOC-05): no status claim without a reproducible run.

Test names carry `doc01`…`doc05`, not ledger finding IDs: the DOC findings are not ledger entries, and
the ledger entries whose claims are checked (LC, SA, MV) stay open.
"""
from __future__ import annotations

import copy
from pathlib import Path
from typing import Any

import pytest

from tests.docclaims.checks import (
    COMPAT_DOC,
    PRD_PATH,
    READ_ONLY_DOCS,
    READ_ONLY_FINDING,
    REPORT_DOC,
    STATUS_DOCS,
    SUPERSEDED_DOCS,
    evidence_errors,
    mentions,
    open_claim_errors,
    read_only_matches,
    superseded_label_errors,
    unmatched_claims,
)
from tests.ledger.constants import LEDGER_PATH
from tests.ledger.store import entries, read_ledger

REPO_ROOT = Path(__file__).resolve().parents[1]
# Source of the generated adapters/mcp/README.md (Story 1.10 AC 2: fix the generator, not the output).
MCP_README_GENERATOR = "tools/build_adapters.py"


@pytest.fixture(scope="module")
def ledger_entries() -> dict[str, dict[str, Any]]:
    return entries(read_ledger(LEDGER_PATH))


def _read(rel: str) -> str:
    return (REPO_ROOT / rel).read_text(encoding="utf-8")


def test_doc01_doc02_ledger_names_the_disproved_claims(ledger_entries: dict[str, dict[str, Any]]) -> None:
    claims = {(i, c["doc"], c["claim"]) for i, e in ledger_entries.items() for c in e.get("docClaims") or []}
    for lc_id, l_ids in {"LC-01": ["L-02"], "LC-02": ["L-11", "L-12"], "LC-03": ["L-10"], "LC-04": ["L-03"]}.items():
        assert {(lc_id, REPORT_DOC, l_id) for l_id in l_ids} <= claims
    for host, finding_ids in {"Claude Code": ["SA-04", "SA-05"], "Codex CLI": ["SA-03", "SA-05"],
                              "Antigravity": ["SA-05"]}.items():
        assert {(f, COMPAT_DOC, host) for f in finding_ids} <= claims
    assert (READ_ONLY_FINDING, COMPAT_DOC, "Optional MCP Server") in claims


def test_doc01_doc02_every_doc_claim_matches_a_line(ledger_entries: dict[str, dict[str, Any]]) -> None:
    assert unmatched_claims(ledger_entries, REPO_ROOT) == []


def test_doc01_doc02_open_findings_leave_no_pass_on_their_claims(ledger_entries: dict[str, dict[str, Any]]) -> None:
    assert open_claim_errors(ledger_entries, REPO_ROOT) == []


@pytest.mark.parametrize(
    "line",
    [
        "| v4 suite | `pytest` | **PASS** | `L-01..L-16` all green |",
        "| Claude Code | `2.1.334` | **MANIFEST_PASS** | validated |",
        "| Claude Code | `2.1.334` | «chưa xác minh» (`SA-04`) **ADAPTER_VALIDATED** | x |",
        "| Claude Code | `2.1.334` | not checked | missing label and ID |",
    ],
)
def test_doc01_doc02_checker_rejects_status_words_on_open_claims(
    ledger_entries: dict[str, dict[str, Any]], tmp_path: Path, line: str
) -> None:
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "claims.md").write_text(f"# Report\n\n{line}\n", encoding="utf-8")
    fake = {"LC-01": {"status": "open", "docClaims": [{"doc": "docs/claims.md", "claim": "L-02"}]},
            "SA-04": {"status": "open", "docClaims": [{"doc": "docs/claims.md", "claim": "Claude Code"}]}}
    assert open_claim_errors(fake, tmp_path) != []
    closed = copy.deepcopy(fake)
    for entry in closed.values():
        entry["status"] = "closed"
    assert open_claim_errors(closed, tmp_path) == []


def test_doc01_checker_matches_ids_inside_ranges_and_table_rows() -> None:
    assert mentions("claims `L-01..L-16` hold", "L-12")
    assert mentions("findings LC-01…LC-04", "LC-03")
    assert not mentions("findings LC-01..LC-04", "L-02")
    assert not mentions("L-120 only", "L-12")
    assert mentions("| **Codex CLI** | x | y |", "Codex CLI")
    assert not mentions("Codex CLI in prose", "Codex CLI")


@pytest.mark.parametrize("doc", STATUS_DOCS)
def test_doc01_doc02_status_lines_with_pass_carry_command_and_ci_run(doc: str) -> None:
    assert evidence_errors(_read(doc), doc) == []


@pytest.mark.parametrize(
    ("line", "ok"),
    [
        ("| Browser | `python tools/run_suite.py --dist d` | **PASS** | CI run `48948216213` | 112/112 |", True),
        ("| Browser | `python tools/run_suite.py --dist d` | **PASS** | local | 112/112 |", False),
        ("| Browser | `browser_smoke.py` | **PASS** | CI run `48948216213` | 112/112 |", False),
        ("| Browser | `python tools/run_suite.py` | «chưa xác minh» | none | local only |", True),
    ],
)
def test_doc01_checker_requires_command_and_ci_run_on_pass_lines(line: str, ok: bool) -> None:
    assert (evidence_errors(line, "x.md") == []) is ok


def test_doc03_no_strictly_read_only_while_verify_trust_finding_is_open(
    ledger_entries: dict[str, dict[str, Any]]
) -> None:
    if ledger_entries[READ_ONLY_FINDING]["status"] != "open":
        pytest.skip(f"{READ_ONLY_FINDING} is closed; FR-58 allows the wording once FR-10 holds")
    found = [m for doc in READ_ONLY_DOCS for m in read_only_matches(_read(doc), doc)]
    assert found == []


def test_doc03_mcp_readme_wording_is_fixed_in_its_generator(ledger_entries: dict[str, dict[str, Any]]) -> None:
    if ledger_entries[READ_ONLY_FINDING]["status"] != "open":
        pytest.skip(f"{READ_ONLY_FINDING} is closed; Story 3.2 restores the wording in the generator")
    assert read_only_matches(_read(MCP_README_GENERATOR), MCP_README_GENERATOR) == []


@pytest.mark.parametrize(
    "text",
    ["connect via a strictly **read-only local MCP server**", "1. **Strictly Read-Only:** Never",
     "stdio server, strictly read-only, supports", "STRICTLY   read-only"],
)
def test_doc03_pattern_catches_plain_bold_and_any_case(text: str) -> None:
    assert read_only_matches(text, "x.md") != []


@pytest.mark.parametrize("doc", SUPERSEDED_DOCS)
def test_doc05_spec_and_plan_first_line_marks_superseded(doc: str) -> None:
    assert superseded_label_errors(_read(doc), doc) == []
    assert (REPO_ROOT / PRD_PATH).is_file()


@pytest.mark.parametrize(
    "first_line",
    ["# UXUI Engineering Framework v4 — Technical & Product Specification",
     "> **SUPERSEDED** by the new plan", f"> see {PRD_PATH}"],
)
def test_doc05_label_check_fails_when_label_or_prd_link_missing(first_line: str) -> None:
    assert superseded_label_errors(f"{first_line}\n\nbody\n", "docs/SPEC.md") != []


def test_mcp_readme_names_every_process_the_server_starts() -> None:
    text = (REPO_ROOT / "adapters/mcp/README.md").read_text(encoding="utf-8")
    (line,) = [x for x in text.splitlines() if "No Arbitrary Shell Execution" in x]
    for claim in ("`git`", "every scope", "`<host> --version`", "`uxui_doctor`", "`verify.workers`"):
        assert claim in line, claim
