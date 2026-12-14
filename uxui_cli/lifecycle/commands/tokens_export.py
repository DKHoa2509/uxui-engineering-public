"""`uxui tokens export` through the AD-6 pipeline (Story 6.8; FR-23; AD-6, AD-8).

`cli` reads the pinned Runtime, checks `--out` (`export_out_rel`, `PATH_BOUNDARY_DENIED` before any plan) and passes
`render`, the pure `tokens.export_files` bound to that Runtime's token set. This command only snapshots, renders the
targets the snapshot's Lock and the request name, and hands its snapshot-and-plan step to `run_write`. A directory
without a Lock is `UNINITIALIZED` (exit 2): the Lock is where the export is recorded.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable, Mapping

from ...frameworkdata import TrustCatalog
from ..recovery_proof import ExportProof
from ..planner import (
    Snapshot,
    TokensExportRequest,
    WritePlan,
    export_capture_paths,
    export_targets,
    plan_tokens_export,
    require_installed_root,
    run_write,
    take_snapshot,
    with_export_hashes,
    with_paths,
    with_runtime_presence,
)

# (format, project-relative output directory) -> {project-relative path: text}; pure (`tokens.export_files`).
ExportRender = Callable[[str, str], Mapping[str, str]]


def tokens_export_project(project_root: Path, request: TokensExportRequest, *, render: ExportRender,
                          based_on_lock: Mapping[str, Any] | None, runtime_digest: str,
                          trust_catalog: TrustCatalog | None = None,
                          inject_crash_stage: str | None = None,
                          export_proof: ExportProof | None = None) -> dict[str, Any]:
    """Write (or plan) the token exports. `based_on_lock` / `runtime_digest`: the Lock the rendered Runtime was read
    against and its AD-20 digest; a snapshot with another Lock is `STALE_PLAN`."""
    root = require_installed_root(project_root, "export tokens to")
    digests = trust_catalog.digests if trust_catalog else ()

    def build() -> tuple[Snapshot, WritePlan]:
        snap = take_snapshot(root, lock=True, config=False)
        files = {fmt: dict(render(fmt, out)) for fmt, out in export_targets(snap.lock, request).items()}
        snap = with_runtime_presence(with_paths(snap, export_capture_paths(snap.lock, files)))
        snap = with_export_hashes(snap, digests=digests, export_proof=export_proof)  # Story 6.8 follow-up
        return snap, plan_tokens_export(snap, request, files, based_on_lock=based_on_lock, runtime_digest=runtime_digest)

    return run_write(root, build, apply=request.apply, inject_crash_stage=inject_crash_stage,
                     digests=digests, export_proof=export_proof)
