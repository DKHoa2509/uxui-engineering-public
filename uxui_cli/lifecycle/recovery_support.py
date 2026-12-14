"""Small helpers of `recovery` (Epic 2 review LOW 1, LOW 2/3; FR-5, FR-6; AD-7).

- `recovery_error`: one `recoveryErrors` item; a `UxuiError` keeps its Reason code (`SYMLINK_FORBIDDEN`, ...).
- `slot_retention`: the Backup slot retention forward recovery prunes with: `lifecycle.backupRetention` of the
  config on disk. When the config cannot be read or is invalid, pruning keeps at least as many slots as the
  default and as the Journal asks (a larger number only keeps more; the Journal's number never prunes more).
"""
from __future__ import annotations

from pathlib import Path

from ..config import DEFAULT_BACKUP_RETENTION, backup_retention
from ..kernel import UxuiError, load_json, safe_inside
from .zone import CONFIG_REL


def recovery_error(path: str, exc: BaseException) -> dict[str, str]:
    code = f"[{exc.reason_code}] " if isinstance(exc, UxuiError) else ""
    return {"path": path, "error": f"{code}{type(exc).__name__}: {exc}"}


def slot_retention(root: Path, journal_retention: object) -> int:
    try:
        cfg = load_json(safe_inside(root, CONFIG_REL))
        return backup_retention(cfg if isinstance(cfg, dict) else None)
    except (UxuiError, OSError, UnicodeDecodeError):
        asked = journal_retention if isinstance(journal_retention, int) else DEFAULT_BACKUP_RETENTION
        return max(DEFAULT_BACKUP_RETENTION, asked)
