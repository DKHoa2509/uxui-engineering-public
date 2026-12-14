"""Which installed Source adapters read a set of File UI suffixes (Story 5.3; FR-24; AD-9; audit E2E-03).

Pure, over `defaults.SOURCE_ADAPTER_SUFFIXES` (the Source adapter -> suffix table of this CLI install): `init` seeds an
App scope only with the Source adapters that read at least one of its File UI, and reports the File UI suffixes no
installed Source adapter reads. `doctor` (Story 5.6) reads the same table.
"""
from __future__ import annotations

from typing import Iterable

from .defaults import SOURCE_ADAPTER_SUFFIXES


def _lower(suffixes: Iterable[str]) -> set[str]:
    return {s.lower() for s in suffixes}


def usable_adapters(ui_suffixes: Iterable[str]) -> list[str]:
    """Installed Source adapters reading at least one of `ui_suffixes`, in table order."""
    present = _lower(ui_suffixes)
    return [name for name, reads in SOURCE_ADAPTER_SUFFIXES.items() if present & set(reads)]


def unsupported_suffixes(ui_suffixes: Iterable[str]) -> list[str]:
    """The suffixes of `ui_suffixes` no installed Source adapter reads, sorted."""
    read = {s for reads in SOURCE_ADAPTER_SUFFIXES.values() for s in reads}
    return sorted(_lower(ui_suffixes) - read)
