"""`check-update`: compares the installed Runtime with the `release-manifest.json` of a Release (read-only, offline).

The manifest is a file the user downloaded, so nothing in it is taken on trust: it must exist (`MISSING_PATH`), be a
JSON object for this product (`INVALID_INPUT`) and carry a SemVer `version` and a known `channel`. `updateAvailable` is
true only for a newer version on the asked Channel, null when no Runtime is installed; `channelMatches` tells a newer
version of another Channel apart from "up to date".
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from ..kernel import PRODUCT_NAME, InvalidError, compare_semver, load_json, now_utc, parse_semver
from .status import project_status

RELEASE_CHANNELS = ("stable", "preview", "dev")
NO_CATALOG_STATUS = "OFFLINE_NO_CATALOG"
NO_CATALOG_MESSAGE = ("Provide --catalog <release-manifest.json> for offline check; no remote GitHub release configured yet")


def _release(catalog: Path) -> tuple[str, str]:
    """(`version`, `channel`) of the release manifest at `catalog`."""
    if not catalog.is_file():
        raise InvalidError(f"Release manifest not found: {catalog}", reason_code="MISSING_PATH")
    doc = load_json(catalog)
    if not isinstance(doc, dict):
        raise InvalidError(f"{catalog} is not a release manifest: it must hold a JSON object")
    if doc.get("product", PRODUCT_NAME) != PRODUCT_NAME:
        raise InvalidError(f"{catalog} is the release manifest of {doc['product']!r}, not of {PRODUCT_NAME}")
    version, channel = doc.get("version"), doc.get("channel")
    if not isinstance(version, str):
        raise InvalidError(f"{catalog} is not a release manifest: `version` must be a SemVer string")
    parse_semver(version)
    if channel not in RELEASE_CHANNELS:
        raise InvalidError(f"{catalog} is not a release manifest: `channel` must be one of {', '.join(RELEASE_CHANNELS)}")
    return version, channel


def check_update(project: Path, *, channel: str, catalog: Path | None = None) -> dict[str, Any]:
    installed = project_status(project)["installedVersion"]
    result: dict[str, Any] = {"installedVersion": installed, "channel": channel}
    if catalog is None:
        result.update(status=NO_CATALOG_STATUS, message=NO_CATALOG_MESSAGE)
    else:
        available, available_channel = _release(catalog)
        matches = available_channel == channel
        newer = compare_semver(available, installed) > 0 if isinstance(installed, str) else None
        result.update(availableVersion=available, catalogChannel=available_channel, channelMatches=matches,
                      updateAvailable=None if newer is None else newer and matches)
        if not matches:
            result["message"] = (f"The release manifest is of Channel {available_channel}, not {channel}; "
                                 f"pass --channel {available_channel} to compare with it")
    return {**result, "networkUsed": False, "timestamp": now_utc()}
