"""`tokens export` (Story 6.8; FR-23; AD-6): `tokens` renders the file set, the `lifecycle` planner writes it.

Order: `--out` is checked first (`PATH_BOUNDARY_DENIED`, exit 2, before anything is read or planned), then the
pinned Runtime is read (`frameworkdata.open_runtime`, verified bytes), then `lifecycle.tokens_export_project` runs
the AD-6 pipeline with `render` = the pure `tokens.export_files` bound to that Runtime's token set.
"""
from __future__ import annotations

import argparse
from functools import partial

from ...frameworkdata import open_runtime
from ...kernel import Status, exit_code
from ...lifecycle import TokensExportRequest, export_out_rel, tokens_export_project
from ...tokens import export_files, runtime_export_hashes, token_set_from_runtime
from ..output import emit
from .lifecycle import trust_catalog_of


def tokens_export_cmd(args: argparse.Namespace, as_json: bool) -> int:
    apply = bool(args.apply and not args.dry_run)
    out_rel = export_out_rel(args.project, args.out) if args.out is not None else None
    catalog = trust_catalog_of(args)
    runtime = open_runtime(args.project, catalog)
    request = TokensExportRequest(fmt=args.export_format, out_rel=out_rel, apply=apply)
    res = tokens_export_project(args.project, request, render=partial(export_files, token_set_from_runtime(runtime)),
                                based_on_lock=runtime.lock, runtime_digest=runtime.digest, trust_catalog=catalog,
                                export_proof=runtime_export_hashes)
    emit(res, as_json=as_json)
    return exit_code(Status.PASS)
