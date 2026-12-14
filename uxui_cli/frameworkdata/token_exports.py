"""Lock record of `uxui tokens export` (Story 6.8; FR-23; AD-6, AD-8, AD-22): formats, file names, `tokensExports`.

The Lock belongs to this package (AD-22), so the shape of what the export command records in it lives here: one
entry per format, `{format, path}` with the project-relative output path. `lifecycle` writes the entries through
the AD-6 Transaction; `tokens` reads them from a trusted Lock to decide whether a file is a Framework token file.
A Lock without the field (written before 6.8, or by a command that dropped it) records no export.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from .lock_format import is_legacy_lock

# Formats of `uxui tokens export --format` (the Lock schema enum lists the same values).
TOKEN_EXPORT_FORMATS: tuple[str, ...] = ("tailwind-v3", "tailwind-v4", "ts")
# File each format writes into `--out`. Fixed names: the Framework zone admits these file names only (AD-7, AD-8).
TOKEN_EXPORT_FILE_NAMES: dict[str, str] = {
    "tailwind-v3": "tailwind-preset.cjs",
    "tailwind-v4": "tailwind-theme.css",
    "ts": "tokens.ts",
}
# Lock field holding the export entries.
LOCK_TOKENS_EXPORTS_FIELD = "tokensExports"


def lock_tokens_exports(lock: Mapping[str, Any] | None) -> dict[str, str]:
    """format -> project-relative path the Lock records; empty for no Lock, an alpha.1 Lock or no record.

    Entries that do not name a known format with that format's file name are left out (they prove nothing)."""
    if not isinstance(lock, Mapping) or is_legacy_lock(lock):
        return {}
    raw = lock.get(LOCK_TOKENS_EXPORTS_FIELD)
    if not isinstance(raw, list):
        return {}
    out: dict[str, str] = {}
    for entry in raw:
        if not isinstance(entry, Mapping):
            continue
        fmt, path = entry.get("format"), entry.get("path")
        if fmt in TOKEN_EXPORT_FILE_NAMES and isinstance(path, str) and path.rsplit("/", 1)[-1] == TOKEN_EXPORT_FILE_NAMES[fmt]:
            out[fmt] = path
    return out


def lock_with_tokens_exports(lock: Mapping[str, Any], exports: Mapping[str, str]) -> dict[str, Any]:
    """`lock` with `tokensExports` set to `exports` (format -> path), in format order; dropped when empty."""
    out = {k: v for k, v in lock.items() if k != LOCK_TOKENS_EXPORTS_FIELD}
    entries = _entries(exports.items())
    if entries:
        out[LOCK_TOKENS_EXPORTS_FIELD] = entries
    return out


def _entries(items: Iterable[tuple[str, str]]) -> list[dict[str, str]]:
    order = {fmt: i for i, fmt in enumerate(TOKEN_EXPORT_FORMATS)}
    return [{"format": fmt, "path": path} for fmt, path in sorted(items, key=lambda kv: order[kv[0]])]
