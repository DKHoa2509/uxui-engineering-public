"""Exception register entries for tests (Story 6.9; FR-25; Rule EXC-002).

An entry may expire at most `verify.EXCEPTION_MAX_DAYS` after the run date, so fixtures take a date relative to today
(`live_expires`), never a fixed far date that the cap refuses (alpha.1 fixtures used 2099-01-01) or that expires.
"""
from __future__ import annotations

from datetime import date, timedelta

LIVE_DAYS = 30  # well inside the 365-day cap, far from expiry during a test run


def live_expires(days: int = LIVE_DAYS) -> str:
    """ISO date `days` after today."""
    return (date.today() + timedelta(days=days)).isoformat()
