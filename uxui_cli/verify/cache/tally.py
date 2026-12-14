"""How much of the private verify cache one run used (Story 7.6a; FR-22; AD-21, AD-24; NFR-1).

A run counts each cache item it looked up: a hit is an item a previous run kept and this run used as is; a miss is
an item this run had to compute again (and kept, when it could). Items: the Source adapter facts of one file, the
import specifiers of one JS/TS file, the resolved import graph, the «valid» verdict of the Baseline bytes and one
index blob of a staged run. Nothing is counted when the cache is off.

The Envelope field `cache` is `{state, hits, misses}`: `off` when the cache is off, `cold` when no item was a hit,
`warm` when none was a miss, `partial` otherwise. It is a measurement only: it never changes `status`,
`reasonCode(s)` or `conformanceGaps` (NFR-1 budgets differ by cache state, so a timing says which one it had).
"""
from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

CACHE_FIELD = "cache"
STATE_OFF, STATE_COLD, STATE_PARTIAL, STATE_WARM = "off", "cold", "partial", "warm"
CACHE_STATES = (STATE_OFF, STATE_COLD, STATE_PARTIAL, STATE_WARM)


@dataclass
class CacheTally:
    """Hits and misses of cache items in one run (main process; workers hand theirs back per file)."""

    hits: int = 0
    misses: int = 0

    def count(self, hit: bool | None) -> None:
        """One item looked up (`None`: nothing was looked up, e.g. the cache is off)."""
        if hit is True:
            self.hits += 1
        elif hit is False:
            self.misses += 1

    def count_all(self, hits: Iterable[bool | None]) -> None:
        for hit in hits:
            self.count(hit)

    def add(self, other: CacheTally) -> None:
        self.hits += other.hits
        self.misses += other.misses


def cache_state(on: bool, hits: int, misses: int) -> str:
    if not on:
        return STATE_OFF
    if hits == 0:
        return STATE_COLD
    return STATE_WARM if misses == 0 else STATE_PARTIAL


def cache_field(on: bool, *tallies: CacheTally) -> dict[str, Any]:
    """The Envelope `cache` value of a run whose cache was `on`, over every tally of the run."""
    hits = sum(t.hits for t in tallies) if on else 0
    misses = sum(t.misses for t in tallies) if on else 0
    return {"state": cache_state(on, hits, misses), "hits": hits, "misses": misses}
