"""Fixed facts the ledger is checked against: PRD §7.1 versions, PRD §7.2 table, baseline commit.

Standard library only. Values here mirror the PRD; changing them is a PRD change, not a code change.
"""
from __future__ import annotations

import re
from pathlib import Path

# «mã alpha.1» per Story 1.1; the audit-regression-proof job checks out exactly this commit.
BASELINE_COMMIT = "a1e18fb7eca6fbd9c06e62f2b824a10aba40a145"
LEDGER_SCHEMA_VERSION = 1

TESTS_DIR = Path(__file__).resolve().parents[1]
LEDGER_PATH = TESTS_DIR / "audit-regression-ledger.json"
SCHEMA_PATH = TESTS_DIR / "audit-regression-ledger.schema.json"

RELEASE_ORDER = ("R1", "R2", "R3", "R4")
# PRD §7.1: the version that closes each release milestone.
RELEASE_VERSIONS = {
    "R1": "4.0.0-alpha.2",
    "R2": "4.0.0-alpha.3",
    "R3": "4.0.0-alpha.4",
    "R4": "4.0.0-beta.1",
}
# From this release on, every extra critical/high entry must also be closed (Story 1.1 SM-1 AC).
ALL_SEVERE_FROM_RELEASE = "R4"
SEVERE = frozenset({"critical", "high"})


def _ids(prefix: str, first: int, last: int) -> list[str]:
    return [f"{prefix}-{n:02d}" for n in range(first, last + 1)]


# PRD §7.2: minimum mandatory ID set and the release that must close each ID.
MINIMUM_RELEASE: dict[str, str] = {
    **{i: "R1" for i in _ids("LC", 1, 8) + _ids("MV", 1, 6) + _ids("TP", 1, 4)},
    **{i: "R2" for i in _ids("E2E", 1, 4) + _ids("SA", 1, 6)},
    **{i: "R4" for i in _ids("CT", 1, 6) + ["E2E-05", "SA-07"]},
}
# Cumulative mandatory set size per gate (Story 1.1 SM-1 AC); a self-check of MINIMUM_RELEASE.
GATE_SIZES = {"R1": 18, "R2": 28, "R3": 28, "R4": 36}

# A test name carries a finding ID when its lower-cased name has an ID token between '_'/'-'
# boundaries (`test_tp_01_x`, `test_tp01_x`, `test_e2e_05_x`); the boundary keeps words such as
# `contract01` from reading as `CT-01`.
FINDING_ID_RE = re.compile(r"(?:^|[_-])(e2e|lc|mv|tp|sa|ct)[_-]?(\d{2})(?=$|[_\-\[])")

PROOF_BASELINE = "baseline-cli"
# Story 1.1 AC: on the baseline a `baseline-cli` test fails on the finding's own assertion, not on a
# setup assertion. That assertion's message carries `finding_marker(<ID>)`; proof.py requires the
# marker of every entry listing the test in the recorded failure message.
FINDING_MARKER_FORMAT = "[audit-finding {}]"
# Failure message bytes the outcome plugin keeps per node (the marker sits at the start of the message).
FAILURE_MESSAGE_MAX_CHARS = 4000
PROOF_POST_FIX = "post-fix-only"

# Outcomes recorded by outcome_plugin and consumed by gate/proof.
OUTCOME_PASSED = "passed"
OUTCOME_FAILED_ASSERTION = "failed-assertion"
OUTCOME_FAILED_OTHER = "failed-other"
OUTCOME_ERROR = "error"
OUTCOME_SKIPPED = "skipped"

# Environment variables read by the helpers (names are part of the CI contract).
ENV_FRAMEWORK_ROOT = "UXUI_LEDGER_FRAMEWORK_ROOT"
ENV_CALL_LOG = "UXUI_LEDGER_CALL_LOG"
ENV_MODULE_FILE = "UXUI_LEDGER_MODULE_FILE"
ENV_OUTCOMES = "UXUI_LEDGER_OUTCOMES"

# pytest marker of the tests that need commits of the private Framework history (run in the history gate only).
HISTORY_PARITY_MARKER = "history_parity"

# Generous bound for one CLI call: init --apply on CI Windows runners takes several seconds.
CLI_TIMEOUT_SEC = 120
# Bound for `pytest --collect-only` over tests/ (imports every test module once).
COLLECT_TIMEOUT_SEC = 300
# Bound for one proof-job pytest run over the selected baseline-cli tests.
PROOF_RUN_TIMEOUT_SEC = 1800
# Bound for quick git plumbing calls (rev-parse).
GIT_TIMEOUT_SEC = 60


def finding_marker(entry_id: str) -> str:
    """Text a `baseline-cli` test puts in the message of the assertion that checks finding `entry_id`."""
    return FINDING_MARKER_FORMAT.format(entry_id)


def release_index(release: str) -> int:
    return RELEASE_ORDER.index(release)


def normalize_name(name: str) -> str:
    """Case-insensitive comparison key that ignores '-' and '_' (Story 1.1 AC)."""
    return name.lower().replace("-", "").replace("_", "")
