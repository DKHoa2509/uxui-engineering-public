"""Pure planner of `init` and `install` (FR-01, FR-13, L-01..L-03, L-15; AD-6, AD-8; Story 2.2).

alpha.1 logic of `init_project`, split at the IO points: `plan_init_config` runs before the artifact is
staged (config errors keep their alpha.1 precedence over artifact errors), `plan_init` after. None of them reads or writes a file: inputs come from the `Snapshot`, the
`StagedRuntime`, the config schemas and the commit SHA the command read beforehand.
Story 2.10a (FR-4; LC-04, LC-13): on an installed repo they apply `update`'s version, major and Channel checks
(`reinstall_guard`), keep a Backup slot when the Runtime is replaced, and a rerun that changes nothing writes nothing.
Story 2.12 (FR-8, AD-9; LC-11, LC-13): an existing config is the source of Hosts and Channel (`--agents`/`--channel`
are `CONFIG_IS_SOURCE`), it is converted in memory only and never written; only a fresh config is created.
Story 5.3 (FR-24, FR-53; AD-6, AD-9; E2E-03): a fresh config takes the stack-derived keys of `config_seed` (built by
`context.seed_config`; this planner never reads the stack): App scopes, Profiles, `sourceRoots`, Source adapters.
`--profile` overrides the Profile of every App scope. Envelope: `outOfScopeAppScopes` (App scopes of the config with
`inScope: false`) and, for a fresh config, the seed's `warnings`.
Story 5.6 (FR-55; AD-7, AD-8; TR-08, TR-18, TR-19): seeded files follow `paths` (`seeded_files.py`: a repo-declared
path is drafted after the commit, never by the Transaction); `plannedFiles` keeps its alpha.1 shape (sorted paths) and
the added field `plannedFileActions` carries `{path, action}` items; a path git ignores adds a `TARGET_GITIGNORED`
warning (`planned_files.py`); Envelope field `paths` (every resolved `paths` key).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Collection, Mapping

from ...config import (DEFAULT_CHANNEL, DEFAULT_OWNER, app_scopes, backup_retention, build_default_config, config_channel,
                       config_hosts, config_paths, convert_config, refuse_source_flags)
from ...frameworkdata import build_init_lock, lock_tokens_exports, lock_with_tokens_exports
from ...hosts import HOST_INSTRUCTION_READS, managed_instruction_body
from ...kernel import VERSION, dump_json, sha256_bytes
from ..ownership import SOURCE_RUNTIME, build_managed_manifest, managed_entry
from ..preview import preview_json_diff
from .blocks import plan_instruction_blocks, stray_block_warnings
from .collisions import guard_foreign_runtime_files, guard_unmanaged_writes
from .drift import guard_modified_managed
from .formats import format_upgrades, framework_dirs, lock_on_disk, upgraded_entries
from .instruction_files import instruction_cover
from .instruction_links import instruction_link_entries
from .operations import with_operations
from .planned_files import gitignored_warnings, planned_file_entries, planned_file_paths
from .reinstall_guard import guard_cli_not_older, guard_reinstall, guard_requested_payload_version
from .seeded_files import PROJECT_CONTEXT_REL, plan_seeded, support_paths
from .snapshot import CONFIG_REL, Snapshot
from .trust_guard import TrustPolicy, guard_runtime_trust
from .write_plan import BackupRequest, StagedRuntime, WritePlan


@dataclass(frozen=True)
class InitOptions:
    # Story 2.12: `--agents` / `--channel` as given (None: not given); only a fresh config takes them.
    hosts: list[str] | None
    detected_stack: dict[str, Any]
    # Story 5.3: `context.seed_config(detected_stack)`: `{"config": <stack-derived keys>, "warnings": [...]}`.
    config_seed: Mapping[str, Any]
    profile: str | None
    tier: str
    owner: str | None
    product: str | None
    target_version: str
    channel: str | None
    mcp_enabled: bool
    apply: bool
    # Story 2.10b (AD-4): Trust catalog, own payload digest and `--allow-untrusted-runtime`.
    trust: TrustPolicy
    # Story 2.10a: `--version` as given (None: not given), whether the Runtime comes from the CLI install's payload,
    # and the CLI install's version (AD-20: never older than the installed Runtime).
    requested_version: str | None = None
    from_payload: bool = False
    cli_version: str = VERSION
    # Story 2.12: the command name the `CONFIG_IS_SOURCE` message cites (`init` or `install`).
    command: str = "init"
    # Story 7.1a: `paths` key -> seeded document the caller drafts (`seeded_files.SEED_DOCUMENT_KEYS`).
    seed_documents: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ConfigPlan:
    existing: dict[str, Any] | None
    # The config as read in memory: the converted existing one (never written), or the fresh one `init` creates.
    config: dict[str, Any]
    notes: list[str]
    # Story 2.10a: Backup slots kept when a rerun replaces the Runtime (`lifecycle.backupRetention`, Story 2.9).
    retention: int
    # Story 2.12 (AD-9): Hosts and the Channel the planner's Channel check applies, read from `config` only.
    hosts: list[str]
    channel: str
    # Story 5.3: warnings of the seed a fresh config was built from (none for an existing config).
    warnings: tuple[dict[str, Any], ...] = ()


NO_UI = "no-ui"
SEED_CONFIG_KEY, SEED_WARNINGS_KEY, SEED_NOTES_KEY = "config", "warnings", "notes"  # keys of `context.seed_config`
GENERATED_ROOTS_KEY = "generatedRoots"  # the seed's existing generated roots survive any `--profile`


def _seeded_keys(seed: Mapping[str, Any], profile: str | None) -> dict[str, Any]:
    """The seed's config keys with `--profile` applied: `no-ui` makes the config `no-ui`; another Profile is the
    Profile of every App scope (a repo the stack calls `no-ui` then becomes a `web` config with the default roots)."""
    keys = dict(seed.get(SEED_CONFIG_KEY) or {})
    if profile is None:
        return keys
    generated = {GENERATED_ROOTS_KEY: keys[GENERATED_ROOTS_KEY]} if GENERATED_ROOTS_KEY in keys else {}
    if profile == NO_UI:
        return {"platform": NO_UI, **generated}
    if keys.get("platform") == NO_UI:
        return {"platform": "web", "profiles": [profile], **generated}
    scopes = [{**s, "profiles": [profile]} for s in keys.get("scopes") or ()]
    return {**keys, "profiles": [profile], **({"scopes": scopes} if scopes else {})}


def plan_init_config(snap: Snapshot, opts: InitOptions, schemas: Mapping[int, dict[str, Any]]) -> ConfigPlan:
    """Converted existing config, or the default one for the detected stack (after the checks that need no Runtime:
    `--version` without `--artifact`, `CONFIG_IS_SOURCE` (Story 2.12), then CLI older than the installed Runtime)."""
    # The bundled payload has the CLI install's own version (Story 1.6b).
    guard_requested_payload_version(opts.requested_version, opts.cli_version, from_payload=opts.from_payload)
    if snap.config_state.exists:  # Story 2.12: an input error, before any check of the installed Runtime
        refuse_source_flags(hosts_given=opts.hosts is not None, channel_given=opts.channel is not None, command=opts.command)
    guard_cli_not_older(snap, opts.cli_version)
    existing_cfg = snap.config
    if snap.config_state.exists:
        cfg, notes = convert_config(existing_cfg, schemas=schemas)
        return ConfigPlan(existing_cfg, cfg, notes, backup_retention(cfg, schemas=schemas),
                          config_hosts(cfg), config_channel(cfg))
    keys = _seeded_keys(opts.config_seed, opts.profile)
    platform = keys.get("platform", "web")
    new_cfg = build_default_config(
        product=opts.product or snap.root.name,
        owner=opts.owner or DEFAULT_OWNER,
        platform=platform,
        profiles=keys.get("profiles"),
        tier=opts.tier,
        hosts=opts.hosts,
        source_roots=keys.get("sourceRoots"),
        adapters=keys.get("adapters"),
        scopes=keys.get("scopes"),
        generated_roots=keys.get(GENERATED_ROOTS_KEY),
        channel=opts.channel or DEFAULT_CHANNEL,
        mcp_enabled=opts.mcp_enabled,
        schemas=schemas,
    )
    warnings = tuple(opts.config_seed.get(SEED_WARNINGS_KEY) or ()) if platform != NO_UI else ()
    # Why the stack was read as `no-ui`; not when `--profile` decided the platform.
    seed_notes = list(opts.config_seed.get(SEED_NOTES_KEY) or ()) if platform == NO_UI and opts.profile is None else []
    return ConfigPlan(None, new_cfg, ["fresh schemaVersion 2 config created", *seed_notes], backup_retention(None),
                      config_hosts(new_cfg), config_channel(new_cfg), warnings)


def instruction_files(hosts: list[str]) -> list[str]:
    """Every instruction file `hosts` read (Story 8.7: Antigravity reads `AGENTS.md` and `GEMINI.md`): the files a
    command captures; the ones that get the Managed block come from `instruction_cover`."""
    return sorted({f for h in hosts for f in HOST_INSTRUCTION_READS.get(h, ())})


def init_capture_paths(cfg: dict[str, Any], runtime: StagedRuntime, hosts: list[str],
                       managed_files: Collection[str] = ()) -> list[str]:
    """Paths `plan_init` reads, in alpha.1 read order: projection, instruction files, user files, config;
    then the Ownership manifest's managed files (Story 2.5 drift check)."""
    return [*runtime.projected, *instruction_files(hosts), *support_paths(cfg), PROJECT_CONTEXT_REL, *managed_files]


def _check_projection_collisions(snap: Snapshot, projected: Mapping[str, bytes], seeded: Collection[str]) -> None:
    """Refuse to overwrite a file the Framework does not own (shared check, Story 2.4), or a Runtime-sourced
    managed file the user changed (shared check, Story 2.5; AD-8)."""
    guard_unmanaged_writes(snap, projected, seeded)
    guard_modified_managed(snap, "Refusing to overwrite locally modified managed file: {joined}; copy your changes "
                                 "elsewhere and restore the file, then run init again")


def _backup(snap: Snapshot, runtime: StagedRuntime, retention: int, slot_name: str | None) -> BackupRequest | None:
    """Story 2.10a: a rerun that replaces the installed Runtime keeps a Backup slot of it (Story 2.9 rules)."""
    old_lock = lock_on_disk(snap)
    if slot_name is None or old_lock is None or not snap.runtime_present or dict(snap.runtime_files) == dict(runtime.files):
        return None
    return BackupRequest(old_lock, snap.config_state.data, slot_name, retention)


def plan_init(
    snap: Snapshot,
    opts: InitOptions,
    cfg_plan: ConfigPlan,
    new_cfg: dict[str, Any],
    runtime: StagedRuntime,
    *,
    seeded: Collection[str],
    commit_sha: str | None,
    backup_slot: str | None = None,
    ignored: Collection[str] = (),
) -> WritePlan:
    """Plan of `init`/`install`: Host Skill projection, Managed blocks, user files, config, Lock (and, Story 2.10a,
    the Backup slot `backup_slot` when an installed Runtime is replaced). `ignored` (Story 5.6): the planned paths git
    ignores, read by the command (`kernel.git_check_ignore`)."""
    channel = guard_reinstall(snap, runtime, requested=opts.requested_version, desired_channel=cfg_plan.channel)
    trust_override = guard_runtime_trust(runtime, opts.trust)  # Story 2.10b: before anything is planned
    managed = snap.manifest
    guard_foreign_runtime_files(snap, runtime.files)
    _check_projection_collisions(snap, runtime.projected, seeded)
    file_writes: dict[str, bytes] = dict(runtime.projected)
    new_managed_files: dict[str, Any] = upgraded_entries(managed.get("files", {}))
    for rel, content in runtime.projected.items():
        new_managed_files[rel] = managed_entry(sha256_bytes(content), SOURCE_RUNTIME)

    hosts = cfg_plan.hosts
    body = managed_instruction_body(runtime.version, hosts, new_cfg.get("profiles", []), runtime.skill_catalog)
    cover = instruction_cover(snap, hosts)  # Story 8.7 (FR-32): smallest set of files, imports followed
    block_writes, block_entries = plan_instruction_blocks(snap, cover.files, body, only_changed=True)
    file_writes.update(block_writes)
    new_managed_blocks: dict[str, Any] = {**managed.get("managedBlocks", {}), **block_entries}

    seeded_plan = plan_seeded(snap, new_cfg, opts.seed_documents)
    file_writes.update(seeded_plan.in_transaction)
    if cfg_plan.existing is None and not snap.config_state.exists:  # AD-9: created once, never written again
        file_writes[CONFIG_REL] = dump_json(new_cfg).encode("utf-8")
    skipped = {*seeded_plan.existing, *([CONFIG_REL] if snap.config_state.exists else [])}
    entries = planned_file_entries(snap, file_writes, block_writes, seeded_plan.drafts, skipped)

    new_lock = build_init_lock(runtime.version, hosts=hosts, asset_name=runtime.asset_name,
                               asset_sha256=runtime.asset_sha256, manifest_sha256=runtime.manifest_sha256,
                               runtime_digest=runtime.runtime_digest, commit_sha=commit_sha,
                               runtime_trust=trust_override, channel=channel)
    # Story 6.8 follow-up: a re-run keeps the export record (as `update`); the export files stay Managed files.
    new_lock = lock_with_tokens_exports(new_lock, lock_tokens_exports(lock_on_disk(snap)))
    ensure_dirs = tuple(new_cfg["sourceRoots"]) if new_cfg["platform"] == "web" else ()
    # Story 2.3 (AD-8): the config and the user files `init` drafts are `seeded`, recorded by path only.
    new_seeded = {*seeded, CONFIG_REL, *seeded_plan.recorded}
    new_managed = build_managed_manifest(
        new_managed_files, new_managed_blocks, seeded=new_seeded,
        directories=framework_dirs(snap, [*file_writes, *seeded_plan.drafts], runtime=True, extra_dirs=ensure_dirs))
    envelope = {
        "action": "init",
        "applied": opts.apply,
        "projectRoot": str(snap.root),
        "runtimeVersion": runtime.version,
        "manifestSha256": runtime.manifest_sha256,
        "detectedStack": opts.detected_stack,
        "migrationNotes": cfg_plan.notes,
        "configDiff": preview_json_diff(None, new_cfg) if cfg_plan.existing is None else "",
        "plannedFiles": planned_file_paths(entries),  # alpha.1 shape: sorted path strings (AD-5, AD-22)
        "hosts": sorted(set(hosts)),
        "lock": new_lock,
        "formatUpgrades": format_upgrades(snap),
        "instructionLinks": instruction_link_entries(snap.instruction_links),  # Story 2.13 (LC-18)
        # Story 5.3 (FR-53): App scopes the config leaves out of scope (`inScope: false`), by name.
        "outOfScopeAppScopes": [s.name for s in app_scopes(new_cfg) if not s.in_scope],
        # Story 5.6 (FR-55, TR-19): where the seeded files and the Baseline live (`paths.root` moves them all).
        "paths": config_paths(new_cfg),
        # Story 5.6 (TR-08), added field: `{path, action}` per planned path, `skip-seeded` included.
        "plannedFileActions": entries,
        "skillProjection": dict(runtime.skill_projection),  # Story 8.4 (FR-31): directories, skipped, duplicates
        "instructionFiles": cover.report(),  # Story 8.7 (FR-32): files, skipped (with reason), duplicates
    }
    warnings = [*cfg_plan.warnings, *gitignored_warnings(entries, ignored),
                *stray_block_warnings(snap, block_entries, block_writes)]
    if warnings:
        envelope["warnings"] = warnings
    return with_operations(snap, WritePlan(
        tx_kind="init", envelope=envelope, staged_vendor=runtime.vendor_dir, file_writes=file_writes, file_deletes=[],
        new_lock=new_lock, new_managed=new_managed, ensure_dirs=ensure_dirs, report_recovery=True,
        staged_files=runtime.files, backup=_backup(snap, runtime, cfg_plan.retention, backup_slot),
        seeded_drafts=seeded_plan.drafts))
