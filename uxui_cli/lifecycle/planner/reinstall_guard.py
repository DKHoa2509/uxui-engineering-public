"""Guards of `init`/`install` against downgrade and version drift (Story 2.10a; FR-4; AD-6, AD-20; LC-04, LC-13).

Pure: inputs are the `Snapshot` (the Lock on disk, read leniently as alpha.1 `init` did), the staged Runtime and the
command's options. Order: `guard_requested_payload_version` and `guard_cli_not_older` run before the Runtime is
staged (`plan_init_config`), so `CLI_OLDER_THAN_RUNTIME` wins over `DOWNGRADE_REFUSED`; `guard_reinstall` runs in
`plan_init` and applies `update`'s version, major and Channel checks (`version_guard`) to an installed repo.
"""
from __future__ import annotations

from typing import Any

from ...kernel import ConflictError, InvalidError, UxuiError, compare_semver, parse_semver, semver_channel
from .formats import lock_on_disk
from .snapshot import Snapshot
from .version_guard import REINSTALL_REFUSAL, check_target_version, check_version_and_channel
from .write_plan import StagedRuntime

# Lock `channel` of a Runtime staged from the CLI install's payload: a local build, not a release (FR-4, LC-13).
LOCAL_BUILD_CHANNEL = "dev"


def installed_version(snap: Snapshot) -> str | None:
    """`runtimeVersion` of the Lock on disk; None when there is no Lock or it names no valid SemVer."""
    lock: dict[str, Any] | None = lock_on_disk(snap)
    version = lock.get("runtimeVersion") if lock is not None else None
    if not isinstance(version, str):
        return None
    try:
        parse_semver(version)
    except UxuiError:
        return None  # an unreadable Lock is replaced by `init`, as in alpha.1
    return version


def guard_requested_payload_version(requested: str | None, payload_version: str, *, from_payload: bool) -> None:
    """Without `--artifact` the Runtime is this CLI's payload: `--version` may only name its version."""
    if from_payload and requested is not None and requested != payload_version:
        raise InvalidError(
            f"--version {requested} needs --artifact <consumer zip> --sha256 <digest>: without --artifact, init installs "
            f"the Runtime bundled with this CLI ({payload_version})",
            reason_code="INVALID_INPUT",
        )


def guard_cli_not_older(snap: Snapshot, cli_version: str) -> None:
    """AD-20: the CLI install must be at least the installed Runtime's version."""
    installed = installed_version(snap)
    if installed is not None and compare_semver(cli_version, installed) < 0:
        raise ConflictError(
            f"This CLI ({cli_version}) is older than the Runtime installed in the repo ({installed}); nothing was "
            "written. Upgrade the uxui-engineering CLI first",
            reason_code="CLI_OLDER_THAN_RUNTIME",
        )


def runtime_channel(runtime: StagedRuntime) -> str:
    """Lock `channel`: the Channel of the installed Runtime (alpha.1 meaning); a payload Runtime is `dev`."""
    return LOCAL_BUILD_CHANNEL if runtime.local_build else semver_channel(runtime.version)


def guard_reinstall(snap: Snapshot, runtime: StagedRuntime, *, requested: str | None, desired_channel: str) -> str:
    """`VERSION_MISMATCH` against the Artifact manifest, then (installed repo only) `update`'s downgrade, major and
    Channel checks; returns the Lock `channel`."""
    check_target_version(requested, runtime.version, flag="--version")
    target_channel = runtime_channel(runtime)
    installed = installed_version(snap)
    if installed is not None:
        check_version_and_channel(installed, runtime.version, allow_downgrade=False, allow_major=False,
                                  desired_channel=desired_channel, target_channel=target_channel,
                                  text=REINSTALL_REFUSAL)
    return target_channel
