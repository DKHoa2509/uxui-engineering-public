"""The project Lock `.uxui/lock.json`: location, read, write, delete and the two builders (AD-20, AD-22).

Story 2.1a moved this code unchanged from `uxui_cli/lifecycle.py`: same fields, same order, same
bytes (`kernel.write_json`). `lifecycle` decides when the Lock is written (last step of a
Transaction); this module decides what it holds. Story 2.3: the builders write `schemaVersion` 2
(`lock_format`: JSON Schema, Pin `runtimeDigest` per AD-20); an alpha.1 Lock is still read as is.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Mapping

from uxui_cli.kernel import (
    ORIGIN_REPO_DEFAULT,
    RUNTIME_API_VERSION,
    git_head_sha,
    load_json,
    safe_inside,
    semver_channel,
    write_json,
)

from .install_source import framework_source_root
from .lock_format import LOCK_SCHEMA_VERSION, lock_schema_version, require_lock_object, validate_lock
from .trust import LOCK_TRUST_FIELD

# Project-relative location of the Lock.
LOCK_REL = ".uxui/lock.json"
# `configSchemaVersion`: the `design.config.json` schema version the Lock was written with.
LOCK_CONFIG_SCHEMA_VERSION = 2
# Adapter install mode recorded per Host (only project-local installs exist in alpha.1).
ADAPTER_MODE_PROJECT = "project"
# Placeholder commit id when git is unavailable (alpha.1 value; 7 = shortest abbreviated sha).
UNKNOWN_COMMIT_SHA = "0000000"
MIN_SHA_LEN = 7
# A Lock `commitSha` (same pattern as `lock.schema.json`): abbreviated or full lowercase hex, no `+dirty` suffix.
COMMIT_SHA_RE = re.compile(r"[0-9a-f]{7,40}")
# Story 2.10a (LC-13): Lock `assetName` of a Runtime installed from the CLI install's bundled payload (no Release
# artifact, so `assetSha256` is null).
PAYLOAD_ASSET_NAME = "uxui-cli-bundled-payload"


def lock_file(project_root: Path) -> Path:
    """Path of the Lock inside `project_root` (`kernel.safe_inside`)."""
    return safe_inside(project_root, LOCK_REL)


def read_lock(path: Path, *, rel: str | None = None) -> dict[str, Any]:
    """Parse the Lock at `path` (also a Backup slot copy); fail-closed JSON parse. Not a JSON object: `PIN_MISMATCH`,
    as `open_runtime` answers it. Errors name `rel` when given (the project's own Lock: `LOCK_REL`)."""
    return require_lock_object(load_json(path, rel=rel), rel if rel is not None else str(path))


def write_lock(path: Path, lock: dict[str, Any]) -> None:
    """Write the Lock atomically (temp file + `os.replace`); a `schemaVersion` 2 Lock is schema-checked first.

    A Backup slot keeps the Lock it backed up byte for byte, so an alpha.1 Lock is written there unchanged.
    """
    if lock_schema_version(lock) >= LOCK_SCHEMA_VERSION:
        validate_lock(lock)
    write_json(path, lock)


def delete_lock(path: Path) -> None:
    """Remove the Lock if it is a file (uninstall)."""
    if path.is_file():
        path.unlink()


def current_commit_sha(repo: Path) -> str:
    """HEAD of the Framework checkout `repo`, or `UNKNOWN_COMMIT_SHA` without git or outside a checkout."""
    sha = git_head_sha(repo)
    if sha is not None and len(sha) >= MIN_SHA_LEN:
        return sha
    return UNKNOWN_COMMIT_SHA


def framework_commit_sha() -> str:
    """`current_commit_sha` of the Framework checkout the CLI runs from (the Lock's `commitSha`)."""
    return current_commit_sha(framework_source_root())


def _adapters(version: str, hosts: list[str]) -> dict[str, Any]:
    return {h: {"version": version, "mode": ADAPTER_MODE_PROJECT} for h in sorted(set(hosts))}


def lock_with_hosts(lock: dict[str, Any], hosts: list[str]) -> dict[str, Any]:
    """`lock` with `adapters` rebuilt for `hosts` at its own `runtimeVersion` (Story 2.12, AD-9: the config's Hosts)."""
    return {**lock, "adapters": _adapters(str(lock.get("runtimeVersion")), hosts)}


def lock_commit_sha(artifact_manifest: Mapping[str, Any]) -> str | None:
    """Lock `commitSha` (Story 2.10a, LC-13): the commit the Artifact manifest names, else None; never a git call
    on the CLI's own directory (a wheel or a dirty work tree would give a made-up commit)."""
    sha = artifact_manifest.get("commitSha")
    return sha if isinstance(sha, str) and COMMIT_SHA_RE.fullmatch(sha) else None


def build_init_lock(
    version: str,
    *,
    hosts: list[str],
    asset_name: str,
    asset_sha256: str | None,
    manifest_sha256: str,
    runtime_digest: str,
    commit_sha: str | None = None,
    runtime_trust: str | None = None,
    channel: str | None = None,
) -> dict[str, Any]:
    """Lock of a fresh `init`/`install` of Runtime `version`.

    Story 2.10a (LC-13): `commit_sha` comes from the Artifact manifest (`lock_commit_sha`) or is None; `asset_sha256`
    is None for a Runtime from the CLI's payload (no Release artifact); `channel` is the installed Runtime's Channel
    (default `semver_channel(version)`; `dev` for a payload Runtime, a local build).
    Story 2.10b: `runtime_trust` (`LOCK_TRUST_OVERRIDDEN`) records that `--allow-untrusted-runtime` installed it.
    """
    return _with_trust({
        "schemaVersion": LOCK_SCHEMA_VERSION,
        "runtimeVersion": version,
        "runtimeApiVersion": RUNTIME_API_VERSION,
        "originRepo": ORIGIN_REPO_DEFAULT,
        "releaseTag": f"v{version}",
        "commitSha": commit_sha,
        "channel": channel if channel is not None else semver_channel(version),
        "assetName": asset_name,
        "assetSha256": asset_sha256,
        "manifestSha256": manifest_sha256,
        "runtimeDigest": runtime_digest,
        "configSchemaVersion": LOCK_CONFIG_SCHEMA_VERSION,
        "adapters": _adapters(version, hosts),
    }, runtime_trust)


def _with_trust(lock: dict[str, Any], runtime_trust: str | None) -> dict[str, Any]:
    """`lock` with the trust override field set (`runtime_trust`) or left out (a trusted Runtime, Story 2.10b)."""
    out = {k: v for k, v in lock.items() if k != LOCK_TRUST_FIELD}
    if runtime_trust is not None:
        out[LOCK_TRUST_FIELD] = runtime_trust
    return out


def upgrade_lock(old_lock: dict[str, Any], runtime_digest: str) -> dict[str, Any]:
    """`schemaVersion` 2 form of a Lock (an alpha.1 one gains its AD-20 Pin); every other field kept."""
    out = {k: v for k, v in old_lock.items() if k not in ("schemaVersion", "runtimeDigest")}
    upgraded: dict[str, Any] = {"schemaVersion": LOCK_SCHEMA_VERSION}
    for k, v in out.items():
        upgraded[k] = v
        if k == "manifestSha256":
            upgraded["runtimeDigest"] = runtime_digest
    upgraded.setdefault("runtimeDigest", runtime_digest)
    return upgraded


def build_update_lock(
    old_lock: dict[str, Any],
    version: str,
    *,
    channel: str,
    hosts: list[str],
    asset_name: str,
    asset_sha256: str | None,
    manifest_sha256: str,
    runtime_digest: str,
    runtime_trust: str | None = None,
) -> dict[str, Any]:
    """Lock after `update` to Runtime `version`: `old_lock` (upgraded to `schemaVersion` 2) with the release fields replaced."""
    return _with_trust({
        **upgrade_lock(old_lock, runtime_digest),
        "runtimeVersion": version,
        "releaseTag": f"v{version}",
        "channel": channel,
        "assetName": asset_name,
        "assetSha256": asset_sha256,
        "manifestSha256": manifest_sha256,
        "configSchemaVersion": LOCK_CONFIG_SCHEMA_VERSION,
        "adapters": _adapters(version, hosts),
    }, runtime_trust)
