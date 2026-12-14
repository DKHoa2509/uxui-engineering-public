"""Smallest set of Projection directories covering the selected Hosts (Story 8.4, FR-31; AD-16; audit SA-13, E2E-07).

Pure: inputs are the selected Hosts and a table Host -> Skill directories it reads (most preferred first). Every
Host must read at least one chosen directory; among covers of the smallest size the one closest to each Host's
preference wins, then the lexically first. A directory a selected Host reads but the cover leaves out is reported as
skipped; a Host reading two or more chosen directories is reported as a duplicate the plan cannot avoid (`doctor`
reports it as `DUPLICATE_SKILL_SOURCE`).
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from itertools import combinations

from .table import HOST_DISPLAY_NAMES


@dataclass(frozen=True)
class SkillCover:
    """Chosen directories, the Hosts each one serves, and what the plan states about the rest."""

    directories: tuple[str, ...]
    # Chosen directory -> selected Hosts that read it, sorted.
    readers: Mapping[str, tuple[str, ...]]
    # One entry per (directory, Host) left out: {directory, host, coveredBy, reason}.
    skipped: tuple[dict[str, object], ...]
    # One entry per Host reading more than one chosen directory: {host, directories}.
    duplicates: tuple[dict[str, object], ...]

    def report(self) -> dict[str, object]:
        """Plan Envelope field `skillProjection`."""
        return {"directories": list(self.directories), "skipped": [dict(e) for e in self.skipped],
                "duplicates": [dict(e) for e in self.duplicates]}


def _selected(hosts: Iterable[str], read_dirs: Mapping[str, Sequence[str]]) -> list[str]:
    return sorted({h for h in hosts if h in read_dirs and read_dirs[h]})


def _cost(combo: tuple[str, ...], hosts: list[str], read_dirs: Mapping[str, Sequence[str]]) -> tuple[int, tuple[str, ...]]:
    """Sum over Hosts of the preference index of their best chosen directory, then the directories themselves."""
    return (sum(min(list(read_dirs[h]).index(d) for d in combo if d in read_dirs[h]) for h in hosts), combo)


def minimal_skill_dirs(hosts: Iterable[str], read_dirs: Mapping[str, Sequence[str]]) -> tuple[str, ...]:
    """Smallest set of directories such that every selected Host reads one of them (sorted)."""
    selected = _selected(hosts, read_dirs)
    candidates = sorted({d for h in selected for d in read_dirs[h]})
    for size in range(1, len(candidates) + 1):
        covers = [c for c in combinations(candidates, size) if all(set(read_dirs[h]) & set(c) for h in selected)]
        if covers:
            return min(covers, key=lambda c: _cost(c, selected, read_dirs))
    return ()


def plan_skill_cover(hosts: Iterable[str], read_dirs: Mapping[str, Sequence[str]]) -> SkillCover:
    """The cover of `hosts` with the skipped directories and unavoidable duplicates the plan states."""
    selected = _selected(hosts, read_dirs)
    chosen = minimal_skill_dirs(selected, read_dirs)
    readers = {d: tuple(h for h in selected if d in read_dirs[h]) for d in chosen}
    skipped: list[dict[str, object]] = []
    duplicates: list[dict[str, object]] = []
    for host in selected:
        covered = [d for d in read_dirs[host] if d in chosen]
        name = HOST_DISPLAY_NAMES.get(host, host)
        for d in read_dirs[host]:
            if d not in chosen:
                skipped.append({"directory": d, "host": host, "coveredBy": covered,
                                "reason": f"{name} already reads {', '.join(covered)}"})
        if len(covered) > 1:
            duplicates.append({"host": host, "directories": sorted(covered)})
    skipped.sort(key=lambda e: (str(e["directory"]), str(e["host"])))
    return SkillCover(chosen, readers, tuple(skipped), tuple(duplicates))


def duplicate_skill_sources(hosts: Iterable[str], present: Mapping[str, Iterable[str]],
                            read_dirs: Mapping[str, Sequence[str]]) -> list[dict[str, object]]:
    """Pure check behind `doctor`'s `DUPLICATE_SKILL_SOURCE` (Story 8.4): for each installed Host, every pair of
    directories it reads that hold Skills of the same name. `present`: directory -> Skill names found there.
    One entry per (Host, pair): {host, directories, skills}."""
    out: list[dict[str, object]] = []
    for host in _selected(hosts, read_dirs):
        dirs = [d for d in read_dirs[host] if d in present]
        for a, b in combinations(dirs, 2):
            common = sorted(set(present[a]) & set(present[b]))
            if common:
                out.append({"host": host, "directories": sorted([a, b]), "skills": common})
    return out
