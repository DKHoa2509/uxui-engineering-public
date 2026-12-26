"""Which Runtime a verify run reads, and what the Envelope says about it (Story 3.3, FR-10; Story 3.6 AC 5).

The Runtime is `frameworkdata.open_runtime(project, catalog)`: verified bytes plus a trust level (AD-4). Without a
Lock it is the CLI's own payload (`cli-bundled`). The repo's `packagePath` / `packageManifestSha256` are never read
(Story 2.12, AD-9): with a Lock the Pin is the Lock's and the Runtime is `vendor/rulebook/`.
`verify --release` needs a Lock: after the config checks that need no Runtime (schema, `owner`, `status`; a bad
config is `CONFIG_INVALID`, exit 2, first) a project without one is `BLOCKED` / `LOCK_MISSING`, exit 4.

`runtimeTrust` and `runtimeVersion` (the Runtime used: `PASS` is conformance to the pinned rulebook, AD-5) are set
when the run read a trusted Runtime and did not end `ERROR` or `BLOCKED`; else null, and so is
`rulesNotStaticallyChecked`. A Pin older than the CLI's own payload adds the warning `RUNTIME_OLDER_THAN_CLI`.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from ..frameworkdata import (
    LOCK_REL,
    OpenedRuntime,
    bundled_artifact_manifest,
    open_bundled_runtime,
)
from ..kernel import Status, UxuiError, compare_semver, warning_entry
from .consumer_config import check_release_config, config_schema_file
from .describe import RULES_NOT_STATICALLY_CHECKED_FIELD

RUNTIME_TRUST_FIELD = "runtimeTrust"
RUNTIME_VERSION_FIELD = "runtimeVersion"
WARNINGS_FIELD = "warnings"
LOCK_MISSING = "LOCK_MISSING"
LOCK_MISSING_MESSAGE = f"verify --release needs a Lock ({LOCK_REL}); run `uxui init` or `uxui install` first"
RUNTIME_OLDER_THAN_CLI = "RUNTIME_OLDER_THAN_CLI"
# Statuses of a run that has no trusted Runtime to report (AD-4, AD-5): the run stopped, or refused the Runtime.
_UNTRUSTED_STATUSES = frozenset({Status.ERROR.value, Status.BLOCKED.value})


def release_lock_refusal(root: Path, cfg: dict[str, Any]) -> UxuiError | None:
    """The error (Reason code, message, `configPaths`) that stops `verify --release` on a project without a Lock; None when it has one."""
    if (root / LOCK_REL).is_file():
        return None
    try:
        # Without a Lock the Runtime would be the CLI's own payload (`cli-bundled`): its schemas judge the config.
        check_release_config(cfg, open_bundled_runtime().read_json(config_schema_file(cfg)))
    except UxuiError as e:  # CONFIG_INVALID before LOCK_MISSING
        return e
    return UxuiError(LOCK_MISSING_MESSAGE, reason_code=LOCK_MISSING)


def runtime_warnings(opened: OpenedRuntime) -> list[dict[str, object]]:
    """`RUNTIME_OLDER_THAN_CLI` when the Runtime used is older than the payload of this CLI install (warning only)."""
    cli_runtime = str(bundled_artifact_manifest()["version"])
    return [warning_entry(RUNTIME_OLDER_THAN_CLI, 1)] if compare_semver(opened.version, cli_runtime) < 0 else []


def apply_runtime_fields(envelope: dict[str, Any], opened: OpenedRuntime | None) -> None:
    """Set `runtimeTrust` / `runtimeVersion` (nulls, with `rulesNotStaticallyChecked`, without a trusted Runtime)."""
    if opened is None or envelope.get("status") in _UNTRUSTED_STATUSES:
        envelope[RUNTIME_VERSION_FIELD] = None
        envelope[RULES_NOT_STATICALLY_CHECKED_FIELD] = None
        envelope[RUNTIME_TRUST_FIELD] = None
        return
    envelope[RUNTIME_VERSION_FIELD] = opened.version
    envelope[WARNINGS_FIELD] = list(envelope.get(WARNINGS_FIELD) or []) + runtime_warnings(opened)
    envelope[RUNTIME_TRUST_FIELD] = opened.trust
