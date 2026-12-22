"""`init`, `install`, `check-update`, `update`, `rollback`, `repair`, `uninstall`: `lifecycle` services."""
from __future__ import annotations

import argparse

from ...context import check_update, detect_stack, seed_config
from ...frameworkdata import TrustCatalog
from ...kernel import Status, exit_code
from ...lifecycle import init_project, repair_project, rollback_project, uninstall_project, update_project
from ...tokens import runtime_export_hashes, runtime_export_variants, seed_token_bridge
from ..output import emit


# Namespace attribute `run.main` sets to the Trust catalog it holds (Story 2.10b, AD-4); no parser option has this dest.
TRUST_CATALOG_ARG = "trust_catalog"


def trust_catalog_of(args: argparse.Namespace) -> TrustCatalog:
    catalog = getattr(args, TRUST_CATALOG_ARG)
    if not isinstance(catalog, TrustCatalog):
        raise TypeError("run.main did not pass the Trust catalog")
    return catalog


def _parse_hosts(raw: str | None) -> list[str] | None:
    """`--agents` as a list; None when the flag was not given (Story 2.12: the config is then the source)."""
    return None if raw is None else [x.strip() for x in raw.split(",") if x.strip()]


def init_cmd(args: argparse.Namespace, as_json: bool) -> int:
    apply = bool(args.apply and not args.dry_run)
    stack = detect_stack(args.project)  # Story 5.3: stack and config seed come from `context` (AD-6)
    res = init_project(
        args.project,
        hosts=_parse_hosts(args.agents),
        detected_stack=stack,
        config_seed=seed_config(stack),
        profile=args.profile,
        tier=args.tier,
        owner=args.owner,
        product=args.product,
        artifact_zip=args.artifact,
        artifact_sha256=args.sha256,
        target_version=args.target_version,
        channel=args.channel,
        mcp_enabled=args.enable_mcp,
        apply=apply,
        trust_catalog=trust_catalog_of(args),
        allow_untrusted_runtime=args.allow_untrusted_runtime,
        export_proof=runtime_export_hashes,
        seed_documents={"tokenBridge": seed_token_bridge()},  # Story 7.1a: `tokens` owns the Token bridge format
    )
    emit(res, as_json=as_json)
    return exit_code(Status.PASS)


def install_cmd(args: argparse.Namespace, as_json: bool) -> int:
    stack = detect_stack(args.project)
    res = init_project(
        args.project,
        hosts=_parse_hosts(args.agents),
        detected_stack=stack,
        config_seed=seed_config(stack),
        profile=args.profile,
        tier=args.tier,
        artifact_zip=args.artifact,
        artifact_sha256=args.sha256,
        target_version=args.target_version,
        apply=bool(args.apply),
        command="install",
        trust_catalog=trust_catalog_of(args),
        allow_untrusted_runtime=args.allow_untrusted_runtime,
        export_proof=runtime_export_hashes,        seed_documents={"tokenBridge": seed_token_bridge()},  # Story 7.1a
    )
    emit(res, as_json=as_json)
    return exit_code(Status.PASS)


def check_update_cmd(args: argparse.Namespace, as_json: bool) -> int:
    emit(check_update(args.project, channel=args.channel, catalog=args.catalog), as_json=as_json)
    return exit_code(Status.PASS)


def update_cmd(args: argparse.Namespace, as_json: bool) -> int:
    apply = bool(args.apply and not args.dry_run)
    res = update_project(
        args.project,
        artifact_zip=args.artifact,
        artifact_sha256=args.sha256,
        target_version=args.to_version,
        allow_major=args.allow_major,
        allow_downgrade=args.allow_downgrade,
        channel=args.channel,
        apply=apply,
        trust_catalog=trust_catalog_of(args),
        allow_untrusted_runtime=args.allow_untrusted_runtime,
        export_proof=runtime_export_hashes,
    )
    emit(res, as_json=as_json)
    return exit_code(Status.PASS)


def rollback_cmd(args: argparse.Namespace, as_json: bool) -> int:
    apply = bool(args.apply and not args.dry_run)
    res = rollback_project(args.project, to_version=args.to_version, apply=apply, trust_catalog=trust_catalog_of(args),
                           export_variants=runtime_export_variants, export_proof=runtime_export_hashes)
    emit(res, as_json=as_json)
    return exit_code(Status.PASS)


def repair_cmd(args: argparse.Namespace, as_json: bool) -> int:
    emit(repair_project(args.project, apply=args.apply, trust_catalog=trust_catalog_of(args),
                        export_proof=runtime_export_hashes), as_json=as_json)
    return exit_code(Status.PASS)


def uninstall_cmd(args: argparse.Namespace, as_json: bool) -> int:
    apply = bool(args.apply and not args.dry_run)
    res = uninstall_project(args.project, apply=apply, purge_backups=args.purge_backups,
                            trust_catalog=trust_catalog_of(args), export_proof=runtime_export_hashes)
    emit(res, as_json=as_json)
    return exit_code(Status.PASS)
