"""`uxui baseline` through the AD-6 pipeline (Story 7.4; FR-52; AD-6, AD-8).

`cli` runs verify and passes `render`, the pure `verify` function bound to that run's Issues: it takes the Baseline
bytes the snapshot holds (None: no file) and returns the new Baseline text and its plan fields (Story 7.5a: read
only after `guard_baseline_source`, so a hand-edited Baseline stays `MODIFIED_MANAGED_FILE`). This command only snapshots
(Lock, config, Ownership manifest, the Baseline path and the paths of older `baseline` entries it moves, Story 7.4
follow-up; a Baseline path through a symlink or outside the root is `PATH_BOUNDARY_DENIED` first) and hands its snapshot-and-plan step to `run_write`. A directory
without a Lock is `UNINITIALIZED` (exit 2).
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable, Mapping

from ...frameworkdata import TrustCatalog
from ..planner import (
    BaselineRequest,
    Snapshot,
    WritePlan,
    baseline_rel,
    guard_baseline_on_disk,
    guard_baseline_source,
    moved_baselines,
    plan_baseline,
    require_installed_root,
    run_write,
    take_snapshot,
    with_paths,
    with_runtime_presence,
)

# Baseline bytes on disk (None: no file) -> (new Baseline text, its plan Envelope fields); pure.
BaselineRender = Callable[[bytes | None], tuple[str, Mapping[str, Any]]]


def baseline_project(project_root: Path, request: BaselineRequest, *, render: BaselineRender,
                     based_on_lock: Mapping[str, Any] | None, runtime_digest: str,
                     trust_catalog: TrustCatalog | None = None,
                     inject_crash_stage: str | None = None) -> dict[str, Any]:
    """Write (or plan) the Baseline. `based_on_lock` / `runtime_digest`: the Lock the verify run read the Runtime
    against and its AD-20 digest; a snapshot with another Lock is `STALE_PLAN`."""
    root = require_installed_root(project_root, "record a Baseline in")
    digests = trust_catalog.digests if trust_catalog else ()

    def build() -> tuple[Snapshot, WritePlan]:
        snap = take_snapshot(root, lock=True)
        rel = baseline_rel(snap.config)
        guard_baseline_on_disk(root, rel)
        snap = with_runtime_presence(with_paths(snap, [rel, *moved_baselines(snap.manifest, rel)]))
        guard_baseline_source(snap, rel)  # Story 7.5a: an edited Baseline is refused before its bytes are read
        text, fields = render(snap.file(rel).data)
        return snap, plan_baseline(snap, request, text, fields, based_on_lock=based_on_lock,
                                   runtime_digest=runtime_digest)

    return run_write(root, build, apply=request.apply, inject_crash_stage=inject_crash_stage, digests=digests)
