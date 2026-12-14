"""The Baseline `uxui baseline` hands to the `lifecycle` planner (Stories 7.4, 7.5a; FR-52; AD-6, AD-12, AD-13). Pure.

`render_baseline` turns the Issues of one full verify run (after live exceptions, never filtered by a Baseline) into
the Baseline text and its counts: entries in total, per App scope (the engine's assignment of the entry's `file`) and
in the shared part (`appScope` null: a file no App scope in scope checks, AD-13).
Story 7.5a: with a Baseline on disk, `--apply` only shrinks it (the entries whose Issue the run still reports; a new
Issue is never added) and `--rewrite` records the run's Issues again; the plan states the entries added and removed.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from ..fingerprint import FINGERPRINT_FIELD, posix_nfc_path
from .document import FILE_FIELD, RULE_ID_FIELD, BaselineEntry, baseline_text, entries_of
from .load import Baseline
from .scope import ScopeOf

SHARED_KEY = "shared"
# Entries listed by name in the plan's `baselineChanges` per side at most (their counts are always complete).
MAX_LISTED_CHANGES = 50


def _named(entries: Iterable[BaselineEntry]) -> list[dict[str, Any]]:
    return [{FILE_FIELD: e.file, RULE_ID_FIELD: e.rule_id, FINGERPRINT_FIELD: e.fingerprint}
            for e in sorted(entries)][:MAX_LISTED_CHANGES]


@dataclass(frozen=True)
class RenderedBaseline:
    text: str
    entries: tuple[BaselineEntry, ...]
    # App scope -> number of entries (every App scope in scope, 0 included); `shared`: entries of no App scope.
    by_app_scope: Mapping[str, int]
    shared: int
    added: tuple[BaselineEntry, ...] = field(default=())
    removed: tuple[BaselineEntry, ...] = field(default=())

    def counts(self) -> dict[str, Any]:
        """Plan Envelope field `baselineEntries`."""
        return {"total": len(self.entries), "byAppScope": dict(self.by_app_scope), SHARED_KEY: self.shared,
                "added": len(self.added), "removed": len(self.removed)}

    def changes(self) -> dict[str, Any]:
        """Plan Envelope field `baselineChanges`: the entries added and removed (first `MAX_LISTED_CHANGES`)."""
        return {"added": _named(self.added), "removed": _named(self.removed)}


def scope_counts(entries: Iterable[BaselineEntry], app_scopes: Sequence[str],
                 scope_of: ScopeOf) -> tuple[dict[str, int], int]:
    """(App scope -> entries, shared entries) of `entries`."""
    by_scope = {name: 0 for name in app_scopes}
    shared = 0
    for entry in entries:
        owner = scope_of(entry.file)
        if owner is None or owner not in by_scope:
            shared += 1
        else:
            by_scope[owner] += 1
    return by_scope, shared


def _key(entry: BaselineEntry) -> tuple[str, str]:
    return posix_nfc_path(entry.file), entry.fingerprint


def render_baseline(issues: Sequence[Mapping[str, Any]], *, occurrence_limit: int, app_scopes: Sequence[str],
                    scope_of: ScopeOf, existing: Baseline | None = None, rewrite: bool = False) -> RenderedBaseline:
    """Baseline of `issues`. `occurrence_limit`: the highest occurrence an Issue of the run can have. `existing`: the
    Baseline on disk (None: none yet, every Issue is recorded); without `rewrite` only its entries still reported stay."""
    current = entries_of(issues, occurrence_limit)
    old = {_key(e): e for e in (existing.entries if existing is not None else ())}
    if existing is not None and not rewrite:
        current = [e for e in current if _key(e) in old]
    now = {_key(e) for e in current}
    added = tuple(e for e in current if _key(e) not in old)
    removed = tuple(e for k, e in old.items() if k not in now)
    by_scope, shared = scope_counts(current, app_scopes, scope_of)
    return RenderedBaseline(text=baseline_text(current), entries=tuple(current), by_app_scope=by_scope, shared=shared,
                            added=added, removed=removed)
