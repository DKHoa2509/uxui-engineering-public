"""Smallest set of instruction files that carries the Managed block for the selected Hosts (Story 8.7; FR-32; AD-16;
audit SA-14).

Pure: the caller (`lifecycle`) reads the instruction files and passes their import lines (`instruction_imports`) and
accepted symlinks; nothing here reads the disk. A file that already loads another instruction file (an import line
such as `@AGENTS.md` in `CLAUDE.md`, or a symlink) never gets a Managed block of its own: its Host reads the block in
the loaded file. Every selected Host must read the block; among the smallest covers the one with the fewest Hosts
reading two block files wins, then Host table order (`CLAUDE.md`, `AGENTS.md`, `GEMINI.md`). A Host that still reads
two block files is a duplicate the plan states and `doctor` reports (`DUPLICATE_INSTRUCTION_SOURCE`).
"""
from __future__ import annotations

import posixpath
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from itertools import combinations

from .table import HOST_DISPLAY_NAMES, HOST_INSTRUCTION_READS, IMPORTING_INSTRUCTION_FILES

# Every instruction file, in Host table order (the tie-break of the cover).
INSTRUCTION_FILE_ORDER: tuple[str, ...] = tuple(dict.fromkeys(f for fs in HOST_INSTRUCTION_READS.values() for f in fs))
IMPORT_PREFIX = "@"


def instruction_imports(rel: str, text: str) -> tuple[str, ...]:
    """Instruction files `rel` imports: whole lines `@<path>` naming another instruction file at the repo root
    (outside fenced code blocks, which Claude Code does not evaluate). Empty for a file whose Host has no imports."""
    if rel not in IMPORTING_INSTRUCTION_FILES:
        return ()
    out: list[str] = []
    fenced = False
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("```"):
            fenced = not fenced
            continue
        if fenced or not stripped.startswith(IMPORT_PREFIX) or " " in stripped:
            continue
        target = posixpath.normpath(posixpath.join(posixpath.dirname(rel), stripped[len(IMPORT_PREFIX):]))
        if target in INSTRUCTION_FILE_ORDER and target != rel and target not in out:
            out.append(target)
    return tuple(out)


@dataclass(frozen=True)
class InstructionCover:
    """Instruction files that get the Managed block, and what the plan states about the others."""

    files: tuple[str, ...]
    # One entry per instruction file a selected Host reads that gets no block: {path, reason, coveredBy}.
    skipped: tuple[dict[str, object], ...]
    # One entry per Host reading the block in two or more files: {host, files}.
    duplicates: tuple[dict[str, object], ...]

    def report(self) -> dict[str, object]:
        """Plan Envelope field `instructionFiles`."""
        return {"files": list(self.files), "skipped": [dict(e) for e in self.skipped],
                "duplicates": [dict(e) for e in self.duplicates]}


def _selected(hosts: Iterable[str], reads: Mapping[str, Sequence[str]]) -> list[str]:
    return [h for h in reads if h in set(hosts) and reads[h]]


def _loads(imports: Mapping[str, Sequence[str]], links: Mapping[str, str]) -> dict[str, tuple[str, ...]]:
    return {rel: tuple(dict.fromkeys([*imports.get(rel, ()), *([links[rel]] if rel in links else [])]))
            for rel in {*imports, *links}}


def _reach(host: str, reads: Mapping[str, Sequence[str]], loads: Mapping[str, Sequence[str]]) -> set[str]:
    """Files whose text `host` sees: the ones it reads and, transitively, the ones they load."""
    seen: set[str] = set()
    todo = list(reads[host])
    while todo:
        rel = todo.pop()
        if rel not in seen:
            seen.add(rel)
            todo.extend(loads.get(rel, ()))
    return seen


def _order(rel: str) -> int:
    return INSTRUCTION_FILE_ORDER.index(rel) if rel in INSTRUCTION_FILE_ORDER else len(INSTRUCTION_FILE_ORDER)


def plan_instruction_cover(hosts: Iterable[str], imports: Mapping[str, Sequence[str]] | None = None,
                           links: Mapping[str, str] | None = None, *,
                           reads: Mapping[str, Sequence[str]] = HOST_INSTRUCTION_READS) -> InstructionCover:
    """The instruction files of `hosts` that get the Managed block (`imports`: file -> files its import lines load;
    `links`: accepted symlink -> its target)."""
    selected = _selected(hosts, reads)
    loads = _loads(imports or {}, links or {})
    reach = {h: _reach(h, reads, loads) for h in selected}
    candidates = sorted({f for r in reach.values() for f in r if not loads.get(f)}, key=_order)
    chosen: tuple[str, ...] = ()
    for size in range(1, len(candidates) + 1):
        covers = [c for c in combinations(candidates, size) if all(reach[h] & set(c) for h in selected)]
        if covers:
            chosen = min(covers, key=lambda c: (sum(len(reach[h] & set(c)) > 1 for h in selected),
                                                tuple(_order(f) for f in c)))
            break
    skipped: list[dict[str, object]] = []
    for rel in sorted({f for h in selected for f in reads[h]} - set(chosen), key=_order):
        loaded = list(loads.get(rel, ()))
        if loaded:
            how = "is a symlink to" if (links or {}).get(rel) in loaded and rel not in (imports or {}) else "imports"
            reason = f"{rel} {how} {', '.join(loaded)}, so it gets no Managed block of its own"
        else:
            readers = [HOST_DISPLAY_NAMES.get(h, h) for h in selected if rel in reads[h]]
            verb = "reads" if len(readers) == 1 else "read"
            reason = f"{' and '.join(readers)} already {verb} the Managed block in {', '.join(chosen)}"
        skipped.append({"path": rel, "reason": reason, "coveredBy": [f for f in chosen if f in loaded] or list(chosen)})
    duplicates = [{"host": h, "files": sorted(reach[h] & set(chosen), key=_order)}
                  for h in selected if len(reach[h] & set(chosen)) > 1]
    return InstructionCover(chosen, tuple(skipped), tuple(duplicates))


def duplicate_instruction_sources(hosts: Iterable[str], block_files: Iterable[str],
                                  imports: Mapping[str, Sequence[str]] | None = None,
                                  links: Mapping[str, str] | None = None, *,
                                  reads: Mapping[str, Sequence[str]] = HOST_INSTRUCTION_READS) -> list[dict[str, object]]:
    """Pure check behind `doctor`'s `DUPLICATE_INSTRUCTION_SOURCE`: each installed Host that sees a Managed block in
    two or more instruction files (`block_files`: files holding one, as read). One entry per Host: {host, files}."""
    loads = _loads(imports or {}, links or {})
    present = set(block_files)
    out: list[dict[str, object]] = []
    for host in _selected(hosts, reads):
        seen = sorted(_reach(host, reads, loads) & present, key=_order)
        if len(seen) > 1:
            out.append({"host": host, "files": seen})
    return out
