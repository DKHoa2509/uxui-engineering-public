"""The exception register of one run (Story 6.9; FR-25; AD-9, AD-10): validated after File UI selection, before any
Check runs, against the File UI of each App scope in scope (`RunSelection.checking_scope`)."""
from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from datetime import date, datetime, timezone
from typing import Any

from ..checks import registry
from ..run_selection import RunSelection
from .register import Register, RegisterContext, load_register


def check_rules() -> dict[str, tuple[str, ...]]:
    """Check ID -> Rule IDs of the Checks in force (`checks.registry`, read at call time: tests replace it)."""
    return {c.check_id: c.rule_ids for c in registry()}


def utc_today() -> date:
    """The day `expires` is compared with: the UTC one, like the Envelope `timestamp`, so that every machine and time
    zone gives one result at one moment. An entry is in force up to the end of its `expires` day, UTC."""
    return datetime.now(timezone.utc).date()


def run_register(raw: Sequence[Any], rule_index: Mapping[str, Any], run: RunSelection,
                 file_ok: Callable[[str], bool], swept_groups: Mapping[str, Sequence[str]] | None = None,
                 today: date | None = None) -> Register:
    """Live and expired entries of `raw`, or `EXCEPTION_INVALID` (`register.load_register`). Story 6.9b:
    `swept_groups`: the sweep candidates by suffix and by App scope (`sweep.Candidates.groups`)."""
    by_scope: dict[str, list[str]] = {}
    for rel in run.ui_files:
        name = run.checking_scope(rel)
        if name is not None:
            by_scope.setdefault(name, []).append(rel)
    ctx = RegisterContext(rule_index, check_rules(), today or utc_today(), by_scope, file_ok, swept_groups or {})
    return load_register(raw, ctx)
