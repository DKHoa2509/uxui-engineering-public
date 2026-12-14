"""History gate list (`tests/history_parity_ids.txt`) for the public-CI gate option `--history-parity-ids`.

Public CI deselects the `history_parity` tests (`-m "not history_parity"`); the gate leaves a listed test with no PR
outcome to the private history gate. The list must equal the marked tests exactly: an ID listed but not marked (or not
collected at all) and a marked test not listed both block, so the option can never hide a test that public CI runs or
silently grow the deferred set. The private history gate runs the gate without the option.
"""
from __future__ import annotations

from pathlib import Path

from .constants import HISTORY_PARITY_MARKER


def read_deferred(path: Path | None) -> frozenset[str]:
    """Node ids of the history gate list (one per line); empty without the option."""
    if path is None:
        return frozenset()
    return frozenset(line.strip() for line in path.read_text(encoding="utf-8").split("\n") if line.strip())


def history_list_errors(listed: frozenset[str], marked: list[str]) -> list[str]:
    """Errors when the list and the collected `history_parity` tests differ; empty list means they are equal."""
    marked_set = set(marked)
    errors = [f"history gate list: {node_id} is listed but not a collected {HISTORY_PARITY_MARKER} test"
              for node_id in sorted(listed - marked_set)]
    errors += [f"history gate list: {node_id} is marked {HISTORY_PARITY_MARKER} but not listed"
               for node_id in sorted(marked_set - listed)]
    return errors
