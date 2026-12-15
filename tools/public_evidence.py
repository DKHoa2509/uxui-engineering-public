"""Non-binding inventory and result projection. Does not implement or import any gate."""
from __future__ import annotations

import csv
import json
import os
from collections import defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path
from tempfile import gettempdir

ROOT = Path(__file__).resolve().parents[1]
PUBLIC_BASE = "cbb4ce1ea68f175e192d730f434ad77d321ae824"
PUBLIC_TREE = "7064b8775424ba1bd7714d5410f17a818a2bde45"
MAP = ROOT / "docs" / "public-history-evidence.tsv"
HISTORY_IDS = Path("tests/history_parity_ids.txt")
LEDGER = Path("tests/audit-regression-ledger.json")
LEGACY = "NOT_REPRODUCED"
RAW_OUTCOMES = frozenset({"passed", "skipped", "failed-assertion", "failed-other", "error"})
FIELDS = ("history_node", "public_class", "public_node", "limit")
CLASSES = frozenset({
    "UNRESOLVED", "SYNTHETIC_LEGACY_BEHAVIOR", "CURRENT_PUBLIC_CONTRACT", "PUBLIC_ANCESTOR_SNAPSHOT",
})
TEST_PREFIX = "tests/"
BASELINE_LIMIT = (
    "Current CLI result only. The original baseline-cli requires the real alpha.1 CLI at the "
    "ledger baseline commit, the finding's own assertion failure, and proven invocation of that CLI."
)


@dataclass(frozen=True)
class Entry:
    history_node: str
    public_class: str
    public_node: str
    limit: str


def checked_scratch_parent(scratch_parent: Path | None) -> Path:
    parent = (scratch_parent or Path(gettempdir())).resolve()
    if not parent.is_dir():
        raise ValueError("--scratch-parent must be an existing directory")
    # MCP and verify regard even a damaged .git marker as a repository boundary.
    # A failed rev-parse therefore does not make that parent safe for these fixtures.
    if any(os.path.lexists(p / ".git") for p in (parent, *parent.parents)):
        raise ValueError("Choose a short --scratch-parent outside every .git marker, even an invalid one")
    return parent


def load_map(path: Path = MAP) -> list[Entry]:
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle, delimiter="\t")
        if tuple(reader.fieldnames or ()) != FIELDS:
            raise ValueError("Unexpected history map columns")
        rows = list(reader)
    if any(set(row) != set(FIELDS) or any(not row[k] for k in FIELDS) for row in rows):
        raise ValueError("Unexpected blank or extra history map fields")
    return [Entry(**r) for r in rows]


def baseline_nodes(ledger: dict) -> dict[str, list[str]]:
    """Invert the canonical ledger's existing closed baseline-cli obligations, with no reclassification."""
    found: defaultdict[str, list[str]] = defaultdict(list)
    for fid, record in sorted(ledger["entries"].items()):
        if (record["status"], record["proof"]) == ("closed", "baseline-cli"):
            tests = record["tests"]
            if not tests or len(tests) != len(set(tests)):
                raise ValueError(f"Missing or duplicated baseline node in {fid}")
            for node in tests:
                found[node].append(fid)
    return dict(sorted(found.items()))


def validate_map(rows: list[Entry], history: list[str], source: Path) -> None:
    if [r.history_node for r in rows] != history or len(set(history)) != len(history):
        raise ValueError("Expected each canonical history node exactly once and in original order")
    used: set[str] = set()
    for row in rows:
        if not row.limit.strip() or row.public_class not in CLASSES:
            raise ValueError(f"Unrecognized public claim or missing limit: {row.history_node}")
        if row.public_class == "UNRESOLVED":
            if row.public_node != "-":
                raise ValueError("An unresolved row cannot name executed evidence")
            continue
        path, sep, test = row.public_node.partition("::")
        if (not sep or not test.startswith("test_") or not path.startswith(TEST_PREFIX)
                or ".." in Path(path).parts or not (source / path).is_file()
                or row.public_node in history or row.public_node in used):
            raise ValueError(f"Expected a distinct exact public fixture ID: {row.public_node}")
        used.add(row.public_node)


def inventories(source: Path, map_path: Path = MAP) -> tuple[list[Entry], dict[str, list[str]], str]:
    history = (source / HISTORY_IDS).read_text(encoding="utf-8").splitlines()
    rows = load_map(map_path)
    validate_map(rows, history, source)
    ledger = json.loads((source / LEDGER).read_text(encoding="utf-8"))
    nodes = baseline_nodes(ledger)
    findings = {fid for ids in nodes.values() for fid in ids}
    if (len(rows), len(findings), len(nodes)) != (43, 46, 83):
        raise ValueError("Anchor obligations have changed; review and re-pin the prototype")
    if set(nodes).intersection(history):
        raise ValueError("A historical test cannot stand in for the current CLI")
    return rows, nodes, ledger["baselineCommit"]


def selected_nodes(rows: list[Entry], nodes: dict[str, list[str]]) -> list[str]:
    return sorted(set(nodes) | {r.public_node for r in rows if r.public_node != "-"})


def project_results(
    rows: list[Entry], nodes: dict[str, list[str]], original: str, outcomes: dict[str, str], returncode: int | None,
) -> dict:
    selected = selected_nodes(rows, nodes)
    if set(outcomes) - set(selected) or set(outcomes.values()) - RAW_OUTCOMES:
        raise ValueError("Unexpected fixture result or state outside the planned node set")
    if outcomes and returncode is None:
        raise ValueError("Results cannot be attributed to a run without its exit code")
    observed = returncode == 0 and bool(selected) and all(outcomes.get(n) == "passed" for n in selected)
    return {
        "kind": "PUBLIC_RELEASE_EVIDENCE_PROTOTYPE_NOT_A_GATE",
        "publicSource": {"commit": PUBLIC_BASE, "tree": PUBLIC_TREE},
        "legacyHistoryStatus": LEGACY,
        "legacyBaselineStatus": LEGACY,
        "releaseEligibility": "NOT_EVALUATED",
        "localPublicFixtureStatus": "OBSERVED" if observed else ("NOT_RUN" if returncode is None else "INCOMPLETE"),
        "publicTestExitCode": returncode,
        "exactPublicNodesSelected": len(selected),
        "exactPublicNodesPassed": sum(outcomes.get(n) == "passed" for n in selected),
        "historyCases": [
            {**asdict(row), "historical": LEGACY, "publicOutcome": outcomes.get(row.public_node, "not-run")}
            for row in rows
        ],
        "baselineCli": {
            "unexecutedOriginalCommit": original,
            "limit": BASELINE_LIMIT,
            "findings": sorted({fid for ids in nodes.values() for fid in ids}),
            "nodes": [
                {"node": node, "findings": ids, "original": LEGACY, "currentOutcome": outcomes.get(node, "not-run")}
                for node, ids in nodes.items()
            ],
        },
    }
