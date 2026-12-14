"""Version, major and Channel checks shared by `update` and by `init`/`install` on an installed repo (FR-4; AD-6).

Pure. alpha.1 ran them in `update` only; Story 2.10a (LC-04) runs the same function for a rerun of `init`/`install`,
which has no `--allow-downgrade`/`--allow-major`, so it always refuses (the message names the command to use).
"""
from __future__ import annotations

from dataclasses import dataclass

from ...kernel import ConflictError, compare_semver, parse_semver


@dataclass(frozen=True)
class RefusalText:
    """End of the `DOWNGRADE_REFUSED` / `MAJOR_UPGRADE_REFUSED` messages: how the command's user gets past them."""

    downgrade: str
    major: str


# alpha.1 `update` messages, unchanged.
UPDATE_REFUSAL = RefusalText(downgrade="refused without --allow-downgrade", major="requires explicit --allow-major")
# Story 2.10a: `init`/`install` never change the installed version backwards or across a major.
REINSTALL_REFUSAL = RefusalText(
    downgrade="refused: init/install never downgrade an installed repo; use `uxui rollback` or `uxui update --allow-downgrade`",
    major="refused: init/install never change the major version of an installed repo; use `uxui update --allow-major`",
)


def check_target_version(requested: str | None, artifact_version: str, *, flag: str = "--to") -> None:
    """`--to` (`update`) / `--version` (`init`, `install`) must name the staged Artifact manifest's version."""
    if requested and artifact_version != requested:
        raise ConflictError(f"Requested {flag} {requested} does not match artifact version {artifact_version}",
                            reason_code="VERSION_MISMATCH")


def check_version_and_channel(old_ver: str, new_ver: str, *, allow_downgrade: bool, allow_major: bool,
                              desired_channel: str, target_channel: str, text: RefusalText) -> None:
    """Refuse a downgrade, a major upgrade without opt-in, or a Runtime the desired Channel excludes."""
    if compare_semver(new_ver, old_ver) < 0 and not allow_downgrade:
        raise ConflictError(f"Downgrade from {old_ver} to {new_ver} {text.downgrade}", reason_code="DOWNGRADE_REFUSED")
    if parse_semver(new_ver)[0] > parse_semver(old_ver)[0] and not allow_major:
        raise ConflictError(f"Major upgrade from {old_ver} to {new_ver} {text.major}", reason_code="MAJOR_UPGRADE_REFUSED")
    if desired_channel == "stable" and target_channel != "stable":
        raise ConflictError(
            f"Channel '{desired_channel}' excludes prerelease {new_ver} (channel={target_channel})",
            reason_code="CHANNEL_EXCLUDED",
        )
