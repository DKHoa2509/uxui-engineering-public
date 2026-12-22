"""Preimages recovery keeps for the user (AD-7, AD-8).

A `kept` file holds content the Framework cannot prove it wrote, so its preimage is not put back. That preimage may
be the only copy of what the user had (the file may have been cut by a killed process), so it moves to
`.uxui/transactions/kept-<txId>/<path>` before the Transaction's directories are removed, and the Envelope names it in
`preimagesKept`. No command reads or deletes these files again: they are the user's to compare and remove.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from ..kernel import safe_inside
from .atomic_write import remove_write_temp, replace_file
from .layout import kept_preimage_rel

PREIMAGES_KEPT_FIELD = "preimagesKept"


def keep_preimage(root: Path, tx_id: str, rel: str, data: bytes, report: dict[str, Any]) -> None:
    """Store the preimage of `rel` durably and name its path in `report`."""
    saved = kept_preimage_rel(tx_id, rel)
    remove_write_temp(root, saved, tx_id)  # an earlier recovery may have died here
    replace_file(safe_inside(root, saved), data, tx_id)
    report.setdefault(PREIMAGES_KEPT_FIELD, {})[rel] = saved
