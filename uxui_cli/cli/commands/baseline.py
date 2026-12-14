"""`uxui baseline` (Story 7.4; FR-52; AD-6): `verify` renders the Baseline, the `lifecycle` planner writes it.

Order: the pinned Runtime is read (`frameworkdata.open_runtime`), `verify.project_baseline` runs one full verify of
the project with it and renders the Baseline (pure), then `lifecycle.baseline_project` runs the AD-6 pipeline with
that text. Dry-run unless `--apply`. Story 7.5a: a Baseline on disk only shrinks (entries whose Issue is gone are
removed, a new Issue is never added); `--rewrite` records every current Issue again. The plan lists both.
"""
from __future__ import annotations

import argparse
from typing import Any

from ...frameworkdata import open_runtime
from ...kernel import Status, exit_code
from ...lifecycle import BaselineRequest, baseline_project
from ...verify import project_baseline
from ..output import emit
from .lifecycle import trust_catalog_of


def baseline_cmd(args: argparse.Namespace, as_json: bool) -> int:
    apply = bool(args.apply and not args.dry_run)
    catalog = trust_catalog_of(args)
    runtime = open_runtime(args.project, catalog)
    update = project_baseline(args.project, trust_catalog=catalog)
    rewrite = bool(args.rewrite)

    def render(existing: bytes | None) -> tuple[str, dict[str, Any]]:
        new = update.render(existing, rewrite=rewrite)  # Story 7.5a: shrink only, unless --rewrite
        return new.text, {"baselineEntries": new.counts(), "baselineChanges": new.changes()}

    res = baseline_project(args.project, BaselineRequest(apply=apply, rewrite=rewrite), render=render,
                           based_on_lock=runtime.lock, runtime_digest=runtime.digest, trust_catalog=catalog)
    emit(res, as_json=as_json)
    return exit_code(Status.PASS)
