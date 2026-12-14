"""Which Host instruction files get the Managed block (Story 8.7; FR-32; AD-8, AD-16; audit SA-14).

The planner reads the import lines of the instruction files it captured (`hosts.instruction_imports` on the decoded
text) and hands them, with the accepted symlinks, to the pure `hosts.plan_instruction_cover`; `hosts` never reads the
disk. `with_import_targets` is the snapshot step that captures the files those lines import.
"""
from __future__ import annotations

from typing import Iterable

from ...hosts import InstructionCover, instruction_imports, plan_instruction_cover
from ..managed_block import decode_instruction_file
from .instruction_links import INSTRUCTION_FILE_RELS
from .snapshot import Snapshot, with_paths


def instruction_imports_of(snap: Snapshot) -> dict[str, tuple[str, ...]]:
    """Captured instruction file -> instruction files its import lines load. A file that is not UTF-8 stops the
    command with `NON_UTF8_FILE` (Story 2.4), as merging into it would."""
    out: dict[str, tuple[str, ...]] = {}
    for rel in sorted(INSTRUCTION_FILE_RELS):
        if rel in snap.instruction_links or rel not in snap.files:
            continue
        data = snap.files[rel].data
        targets = instruction_imports(rel, decode_instruction_file(data, rel)) if data is not None else ()
        if targets:
            out[rel] = targets
    return out


def with_import_targets(snap: Snapshot) -> Snapshot:
    """Capture every instruction file an already captured one imports (the cover may choose it)."""
    return with_paths(snap, [t for targets in instruction_imports_of(snap).values() for t in targets])


def instruction_cover(snap: Snapshot, hosts: Iterable[str]) -> InstructionCover:
    """The smallest set of instruction files carrying the Managed block for `hosts` (pure over `snap`)."""
    return plan_instruction_cover(hosts, instruction_imports_of(snap), snap.instruction_links)
