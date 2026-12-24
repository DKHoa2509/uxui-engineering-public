"""Class strings of a verify run (Story 6.4; FR-22; AD-5, AD-10, AD-11): class-merge functions, unresolved Tailwind
classes and the `.ts` files scanned for class strings.

- `configured_adapters`: the run's Source adapters, the JSX adapter given the class-merge functions in force
  (`config.class_merge_functions`: defaults plus the config's, never fewer); an adapter a test put in
  `SOURCE_ADAPTERS` is kept as it is.
- `unresolved_entry`: a file holding Tailwind classes the resolver cannot give (`unresolved-class` diagnostics) makes
  every Check that consumes `class_token` facts `NOT_RUN` for that file with `TAILWIND_CLASS_UNRESOLVED` (`check`
  level): its other Issues still count, the Check still runs on the other files and stays in `checksRun`, and the run
  is at most `PARTIAL` (`check_outcomes`). Listed in the Envelope `unresolvedTailwindClasses` with the classes.
- `.ts`/`.mts`/`.cts` files are not File UI (PRD §3): the JSX adapter reads them for class strings (`cva()` in
  `button.variants.ts`), their Issues count, and the Envelope counts them apart (`tsFilesScanned`).
"""
from __future__ import annotations

from collections.abc import Collection, Iterable, Mapping, Sequence
from functools import partial
from pathlib import PurePosixPath
from typing import Any

from ..kernel import ReasonCode
from .adapters import SourceAdapter, jsx_facts
from .checks import CheckDecl
from .engine import CheckOutcome
from .facts import CLASS_TOKEN, UNRESOLVED_CLASS, SourceFacts
from .file_kinds import TS_EXT
from .tailwind_config import TAILWIND_CONFIG_NOT_RUN, TAILWIND_CONFIG_PATHS, TAILWIND_UNRESOLVED

UNRESOLVED_TAILWIND_CLASSES = "unresolvedTailwindClasses"
TS_FILES_SCANNED = "tsFilesScanned"
# Story 6.10a: `.ts` files whose class-string step the pre-filter skipped (no class-merge function name in the text).
TS_FILES_PREFILTERED = "tsFilesPrefiltered"
TAILWIND_CLASS_UNRESOLVED = ReasonCode.TAILWIND_CLASS_UNRESOLVED.code


def configured_adapters(adapters: Mapping[str, SourceAdapter],
                        merge_functions: Sequence[str]) -> dict[str, SourceAdapter]:
    """`adapters` with each `jsx_facts` entry bound to `merge_functions`."""
    bound = partial(jsx_facts, class_merge_functions=tuple(merge_functions))
    return {suffix: bound if adapter is jsx_facts else adapter for suffix, adapter in adapters.items()}


def unresolved_entry(rel: str, facts: SourceFacts, checks: Iterable[CheckDecl],
                     adapter: str | None) -> dict[str, Any] | None:
    """`unresolvedTailwindClasses` item of one checked file, None when every class was resolved."""
    classes = list(dict.fromkeys(d.snippet for d in facts.diagnostics_of(UNRESOLVED_CLASS)))
    check_ids = [c.check_id for c in checks if CLASS_TOKEN in c.fact_kinds and c.resolves_classes
                 and c.applies_to(adapter)]
    if not classes or not check_ids:
        return None
    return {"file": rel, "checkIds": check_ids, "reasonCode": TAILWIND_CLASS_UNRESOLVED, "classes": classes}


def unresolved_check_outcomes(raw: Mapping[str, Any], files: Collection[str] | None = None) -> list[CheckOutcome]:
    """One `NOT_RUN` Check outcome per Check and file of `unresolvedTailwindClasses` and (Story 6.7) of the files
    using a theme section a Tailwind config candidate could not give (only `files` when given)."""
    entries = [*raw.get(UNRESOLVED_TAILWIND_CLASSES, []), *raw.get(TAILWIND_CONFIG_NOT_RUN, [])]
    return [CheckOutcome(check_id, ran=False, reason_code=entry["reasonCode"])
            for entry in entries if files is None or entry["file"] in files for check_id in entry["checkIds"]]


def ts_files_scanned(files: Iterable[str]) -> int:
    return sum(1 for rel in files if PurePosixPath(rel).suffix.lower() in TS_EXT)


def class_result_fields(raw: Mapping[str, Any]) -> dict[str, Any]:
    """The Envelope fields of Story 6.4, then Story 6.7 (zero and empty for a run that stopped before the scan)."""
    return {UNRESOLVED_TAILWIND_CLASSES: list(raw.get(UNRESOLVED_TAILWIND_CLASSES, [])),
            TS_FILES_SCANNED: raw.get(TS_FILES_SCANNED, 0),
            TAILWIND_CONFIG_PATHS: dict(raw.get(TAILWIND_CONFIG_PATHS, {})),
            TAILWIND_UNRESOLVED: list(raw.get(TAILWIND_UNRESOLVED, []))}


def place_class_fields(envelope: dict[str, Any]) -> None:
    """Story 6.4 adds its two fields after every earlier field, `excludedFileCount` included, then Story 6.7 its two
    (AD-5: only adds)."""
    fields = class_result_fields(envelope)
    for key in fields:
        envelope.pop(key, None)
    envelope.update(fields)
