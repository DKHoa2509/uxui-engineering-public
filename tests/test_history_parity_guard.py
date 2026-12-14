"""History gate guard: the `history_parity` tests are exactly the committed list `tests/history_parity_ids.txt`.

Public CI deselects `history_parity` tests (`-m "not history_parity"`): they need commits of the private history (old
code through `git show` / worktree, the real alpha.1 or alpha.2 release commits) and run in the history gate on a full
checkout before each public release. This guard is not marked, so it runs in public CI: a test newly marked (or a list
entry left after a test was unmarked or renamed) fails it, so the deselected set never grows silently.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from tests.ledger.constants import HISTORY_PARITY_MARKER

ROOT = Path(__file__).resolve().parents[1]
ID_LIST = ROOT / "tests/history_parity_ids.txt"
# Collecting the whole suite takes a few seconds; the limit only stops a hung child process.
COLLECT_TIMEOUT_SEC = 300


def _listed() -> list[str]:
    return [line for line in ID_LIST.read_text(encoding="utf-8").split("\n") if line.strip()]


def _marked() -> list[str]:
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider", "-m", HISTORY_PARITY_MARKER,
         "tests"],
        cwd=ROOT, capture_output=True, encoding="utf-8", timeout=COLLECT_TIMEOUT_SEC,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    return sorted(line.strip() for line in proc.stdout.split("\n") if "::" in line)


def test_history_parity_list_is_sorted_and_unique() -> None:
    listed = _listed()
    assert listed, "tests/history_parity_ids.txt is empty"
    assert listed == sorted(set(listed)), "tests/history_parity_ids.txt must be sorted (C locale) and unique"


def test_history_parity_marked_tests_equal_the_committed_list() -> None:
    marked, listed = _marked(), _listed()
    added = sorted(set(marked) - set(listed))
    removed = sorted(set(listed) - set(marked))
    assert not added and not removed, f"marked but not listed: {added}; listed but not marked: {removed}"
