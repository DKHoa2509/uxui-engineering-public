"""`uxui repair` (Story 2.8; FR-5, FR-8; AD-6, AD-7, AD-8; LC-09): leave a damaged Journal behind.

Without `--apply` it prints the plan and writes 0 bytes. A directory without a Lock and without an open Journal is `UNINITIALIZED` (exit 2) in
both modes, before anything is read or created. Snapshot and plan in `planner/repair_snapshot.py` and
`planner/repair_plan.py`, apply in `planner/repair_runner.py`.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from ...frameworkdata import TrustCatalog

from ..recovery_proof import ExportProof
from ..planner import (RepairPlan, RepairSnapshot, plan_repair, require_installed_root, run_repair,
                       take_repair_snapshot)


def repair_project(project_root: Path, *, apply: bool = False, trust_catalog: TrustCatalog | None = None,
                   export_proof: ExportProof | None = None) -> dict[str, Any]:
    """Bring the project back to a consistent state from the Lock and the preimages on disk. `trust_catalog`: from the
    console entry point (AD-4); its digests are the Runtime trees besides the Lock's Pin that prove ownership.
    `export_proof` (from `cli`): rebuilds `tokens export` outputs from a trusted tree (Story 6.8 follow-up)."""
    digests = trust_catalog.digests if trust_catalog is not None else frozenset()
    root = require_installed_root(project_root, "repair", open_journal=True)  # Story 2.13 (LC-17): no parent search

    def build() -> tuple[RepairSnapshot, RepairPlan]:
        snap = take_repair_snapshot(root, digests, export_proof)
        return snap, plan_repair(snap, apply=apply)

    return run_repair(root, build, apply=apply, digests=digests, export_proof=export_proof)
