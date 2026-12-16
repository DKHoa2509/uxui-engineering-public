"""`tokens export` (Story 6.8; FR-23; AD-6): `tokens` renders the file set, the `lifecycle` planner writes it.

Order: `--out` is checked first (`PATH_BOUNDARY_DENIED`, exit 2, before anything is read or planned), then the
pinned Runtime is read (`frameworkdata.open_runtime`, verified bytes), then `lifecycle.tokens_export_project` runs
the AD-6 pipeline with `render` = the pure `tokens.export_files` bound to that Runtime's token set.
"""
from __future__ import annotations

import argparse
from functools import partial
from pathlib import Path

from ...frameworkdata import open_runtime
from ...kernel import Status, exit_code, load_source_json
from ...lifecycle import TokensExportRequest, export_out_rel, tokens_export_project
from ...tokens import export_files, runtime_export_hashes, token_set_from_runtime
from ..output import emit
from .lifecycle import trust_catalog_of

_PROJECT_CONFIG_FILE = "design.config.json"


def _config_preset(project: Path) -> str | None:
    cfg_path = project / _PROJECT_CONFIG_FILE
    if not cfg_path.is_file():
        return None
    try:
        cfg = load_source_json(cfg_path)
    except Exception:
        return None
    modes = cfg.get("modes") if isinstance(cfg, dict) else None
    preset = modes.get("preset") if isinstance(modes, dict) else None
    return preset if isinstance(preset, str) and preset else None


def tokens_export_cmd(args: argparse.Namespace, as_json: bool) -> int:
    apply = bool(args.apply and not args.dry_run)
    out_rel = export_out_rel(args.project, args.out) if args.out is not None else None
    catalog = trust_catalog_of(args)
    runtime = open_runtime(args.project, catalog)
    preset = getattr(args, "preset", None) or _config_preset(args.project)
    request = TokensExportRequest(fmt=args.export_format, out_rel=out_rel, apply=apply)
    res = tokens_export_project(args.project, request,
                                render=partial(export_files, token_set_from_runtime(runtime, preset=preset)),
                                based_on_lock=runtime.lock, runtime_digest=runtime.digest, trust_catalog=catalog,
                                export_proof=runtime_export_hashes)
    emit(res, as_json=as_json)
    return exit_code(Status.PASS)
