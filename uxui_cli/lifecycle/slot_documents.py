"""The `lock.json` and `design.config.json` of a Backup slot, read for `rollback` (Epic 2 review MEDIUM 3; LC-03).

A missing, unreadable or non-JSON document, a document that is not an object, or a `schemaVersion` 2 Lock that fails
`lock.schema.json` is a problem of the slot: `planner.guard_backup_integrity` refuses it with
`BACKUP_INTEGRITY_FAILED` (exit 4) before any write, never an internal error. Reads only.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ..frameworkdata import is_legacy_lock, lock_errors
from ..kernel import UxuiError, parse_json

SLOT_LOCK, SLOT_CONFIG = "lock.json", "design.config.json"
MAX_REPORTED_ERRORS = 5  # the first schema errors are enough to name what is wrong


@dataclass(frozen=True)
class SlotDocuments:
    lock: dict[str, Any] = field(default_factory=dict)
    config: dict[str, Any] = field(default_factory=dict)
    problems: tuple[str, ...] = ()


def _read_object(path: Path) -> tuple[dict[str, Any], str | None]:
    if path.is_symlink() or not path.is_file():
        return {}, f"{path.name} missing"
    try:
        doc = parse_json(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, UxuiError) as e:
        return {}, f"{path.name} unreadable: {e}"
    if not isinstance(doc, dict):
        return {}, f"{path.name} is not a JSON object"
    return doc, None


def read_slot_documents(slot_dir: Path) -> SlotDocuments:
    lock, lock_problem = _read_object(slot_dir / SLOT_LOCK)
    config, config_problem = _read_object(slot_dir / SLOT_CONFIG)
    problems = [p for p in (lock_problem, config_problem) if p is not None]
    if lock_problem is None and not is_legacy_lock(lock):
        errors = lock_errors(lock)
        if errors:
            problems.append(f"{SLOT_LOCK} fails its schema: " + "; ".join(errors[:MAX_REPORTED_ERRORS]))
    return SlotDocuments(lock=lock, config=config, problems=tuple(problems))
