"""The main-process side of the per-file work of one verify run (Story 6.10a; FR-22; AD-21, AD-24).

`work_items` reads each file once (Source adapter text as `kernel.read_text` gives it, or the index for a staged run;
the sweep's text from `sweep.plan_sweep`); `scan_job` builds what every worker gets once, with the verify cache
(`cache.open_cache`: a warning goes to stderr when it is off, AD-24) and the cache key part shared by every file
(CLI and parser versions, facts schema, Runtime digest, effective config); `gathered_issues` runs, in the main process, the
Checks that gather several files on the facts the workers handed back.
"""
from __future__ import annotations

import hashlib
import json
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from ..kernel import VERSION, InvalidError, read_text
from .cache import facts_parser_versions, open_cache
from .checks import CheckContext, CheckDecl, run_checks
from .facts import FACTS_SCHEMA_VERSION
from .scope import NAME_NOT_UTF8_REASON, is_utf8_name
from .source_text import source_text, without_bom
from .sweep import SweepRun
from .workers import FileWork, ScanJob, WorkItem

INVALID_INPUT = "INVALID_INPUT"
DISK_SOURCE, INDEX_SOURCE = "disk", "index"
# Story 6.4 pre-filter of `.ts` files (on in every run; a test switches it off to compare).
TS_PREFILTER = True


def _source_text(f: Path, staged: Mapping[str, bytes] | None, rel: str) -> str:
    # A source file that is not UTF-8 is bad input (exit 2), not a defect of verify; message as alpha.1, after the path.
    # Story 3.5: a `staged` run reads the content of the index, never the file on disk.
    try:
        return without_bom(read_text(f)) if staged is None else source_text(staged[rel])
    except UnicodeDecodeError as e:
        raise InvalidError(f"{rel}: {e}", reason_code=INVALID_INPUT) from e


def work_items(selected: Sequence[tuple[Path, str]], sweep: SweepRun,
               staged: Mapping[str, bytes] | None) -> list[WorkItem]:
    """One item per file the run analyses: the Source adapter's files (not the ones the safe reader refused), then
    the files only the sweep reads."""
    items: list[WorkItem] = []
    for f, rel in selected:
        if rel in sweep.refused:
            continue  # refused by the safe reader: `NOT_RUN`, no Source adapter reads it either
        if not is_utf8_name(sweep.inputs.disk_name(rel)):
            sweep.refused[rel] = NAME_NOT_UTF8_REASON  # a file the sweep does not read (Check disabled)
            continue
        text = _source_text(f, staged, rel)
        swept = sweep.texts.get(rel)
        sweep_text = None if swept is None else (text if swept[0] == text else swept[0])  # one copy when equal
        items.append(WorkItem(rel, f, text, True, sweep_text, swept[1] if swept else None))
    # A Source adapter's file that is not UTF-8 stopped the run above; one only the sweep reads is refused by name.
    sweep.refused.update(sweep.not_text)
    done = {item.rel for item in items}
    for rel, (text, owner) in sweep.texts.items():
        if rel not in done:
            items.append(WorkItem(rel, sweep.inputs.root / rel, "", False, text, owner))
    return items


# Raise it when a Source adapter reads the same text differently while the version stays (a checkout between two releases).
ADAPTER_REVISION = 1


def _key_base(cfg: Mapping[str, Any], runtime_digest: str, parsers: Sequence[str]) -> str:
    config = json.dumps(cfg, sort_keys=True, default=str)
    parts = [VERSION, ADAPTER_REVISION, FACTS_SCHEMA_VERSION, list(parsers), runtime_digest, hashlib.sha256(config.encode("utf-8")).hexdigest()]
    return hashlib.sha256(json.dumps(parts).encode("utf-8")).hexdigest()


def scan_job(cfg: Mapping[str, Any], runtime_digest: str, staged: bool, **fields: Any) -> ScanJob:
    cache = open_cache()
    if cache.warning is not None:
        sys.stderr.write(cache.warning + "\n")  # AD-24: diagnostics on stderr only; stdout keeps the Envelope
    parsers = facts_parser_versions()  # not known: no facts are kept or reused
    return ScanJob(**fields, ts_prefilter=TS_PREFILTER, cache_dir=cache.path if parsers is not None else None,
                   key_base=_key_base(cfg, runtime_digest, parsers or ()),
                   source_kind=INDEX_SOURCE if staged else DISK_SOURCE)


def gathered_issues(work: FileWork, kinds: frozenset[str], gathering: Sequence[CheckDecl],
                    ctx: CheckContext) -> list[dict[str, Any]]:
    """Issues of the Checks that gather several files (none in R2), from the facts the worker handed back."""
    if work.gathered is None:
        return []
    return run_checks(work.gathered, kinds, [c for c in gathering if c.check_id in work.ran], ctx)
