"""One file of a verify run, in a worker process or in the main one (Story 6.10a; FR-22; AD-10, AD-11, AD-21, AD-24).

`analyze` does for one `WorkItem` what the scan loop did in the main process: the Source adapter's facts (from the
verify cache when an entry with the same key exists, AD-21), the run's Tailwind themes, the partial/unresolved
entries, the Checks needing only this file's facts, and the sweep merged in (`sweep.merge_issues`,
`sweep.merge_partial`). Story 6.4 pre-filter: a `.ts`/`.mts`/`.cts` file whose text names no class-merge function
skips the class-string step (no facts; its sweep still runs on it); HTML in its strings is still reported as not read. Checks that gather several files
(`CheckDecl.gathers`) do not run here: only their fact kinds go back (`FileWork.gathered`).
"""
from __future__ import annotations

import functools
import hashlib
import json
from pathlib import PurePosixPath

from ...kernel import ReasonCode
from ..adapters import (ADAPTER_BY_SUFFIX, CLASS_MARKERS, FACT_KINDS_BY_SUFFIX, HTML_ADAPTER, JSX_ADAPTER,
                        AdapterDependencyMissing, SourceAdapter, css_facts, grammar_for, html_facts, jsx_facts,
                        markup_diagnostics)
from ..cache import CacheDir, CacheEntryInvalid, decode_facts, encode_facts
from ..checks import lost_links, run_checks
from ..class_results import unresolved_entry
from ..consistency_signals import extract_file_signals
from ..disabled_checks import file_checks
from ..facts import SourceFacts
from ..file_kinds import JSX_EXT, TS_EXT
from ..file_results import partial_entry
from ..source_limits import SourceRefused
from ..sweep import SweptSummary, lexer_of, merge_issues, merge_partial, summarize
from ..token_bridge_run import count_bridged_uses
from .job import FileWork, ScanJob, WorkItem


def _key(job: ScanJob, item: WorkItem, suffix: str) -> str:
    grammar = grammar_for(item.rel) if suffix in (*JSX_EXT, *TS_EXT) else None
    parts = [job.key_base, ADAPTER_BY_SUFFIX.get(suffix), grammar, item.rel, job.owner.get(item.rel), job.source_kind,
             hashlib.sha256(item.text.encode("utf-8")).hexdigest()]
    return hashlib.sha256(json.dumps(parts).encode("utf-8")).hexdigest()


def _cacheable(adapter: SourceAdapter) -> bool:
    """Only the Framework's own Source adapters are cached (a seam a test puts in is never mistaken for them)."""
    base = adapter.func if isinstance(adapter, functools.partial) else adapter
    return base in (css_facts, html_facts, jsx_facts)


def _facts(job: ScanJob, item: WorkItem, suffix: str, out: FileWork) -> SourceFacts:
    cache = CacheDir(job.cache_dir if _cacheable(job.adapters[suffix]) else None)
    key = _key(job, item, suffix) if cache.on else ""
    cached = cache.get(key) if cache.on else None
    if cached is not None:
        try:
            out.cache_hit = True  # Story 7.6a
            return decode_facts(cached)
        except CacheEntryInvalid:
            cached = None  # a bad entry is a miss: analysed again and rewritten
    out.cache_hit = False if cache.on else None
    facts = job.adapters[suffix](item.text, item.rel)
    cache.put(key, encode_facts(facts))
    return facts


def _sweep(job: ScanJob, item: WorkItem, suffix: str) -> SweptSummary | None:
    if item.sweep_text is None:
        return None
    read = None if item.adapter else job.adapters.get(suffix)  # its diagnostics, when no Source adapter reads it
    adapter = None if read is None else (lambda text, rel: _known(job, read(text, rel), rel, item.sweep_owner))
    return summarize(job.root, item.sweep_text, item.rel, item.sweep_owner, job.structural_of(item.sweep_owner),
                     adapter, job.known_of(item.sweep_owner), item.rel in job.definitions,
                     job.palettes.get(item.sweep_owner or ""))


def _known(job: ScanJob, facts: SourceFacts, rel: str, owner: str | None) -> SourceFacts:
    """The facts without the gaps other files of the project close: never in the cache, whose key holds one file."""
    return job.project_css.known_classes(job.project_css.known_media(facts, owner), rel)


def _emitted(out: FileWork, code: str, source: str) -> None:
    listed = out.code_sources.setdefault(code, [])
    if source not in listed:
        listed.insert(0, source)  # the Source adapter first, then the sweep's sources


def _prefiltered(job: ScanJob, item: WorkItem, suffix: str) -> bool:
    return job.ts_prefilter and suffix in TS_EXT and not any(
        name in item.text for name in (*job.merge_functions, *CLASS_MARKERS))


def _refuser(item: WorkItem, suffix: str) -> str:
    """The reader a refused file is counted under (`fileReasonCodeSources`): its Source adapter, else its sweep lexer."""
    return ADAPTER_BY_SUFFIX.get(suffix, suffix) if item.adapter else lexer_of(suffix)


def analyze(job: ScanJob, item: WorkItem) -> FileWork:
    """`FileWork` of one file; one no reader may read (`source_limits.SourceRefused`) is refused by name, whole: what
    was read of it is dropped (never clean, never cached) and the run goes on with the other files."""
    try:
        return _analyze(job, item)
    except SourceRefused:
        source = _refuser(item, PurePosixPath(item.rel).suffix.lower())
        return FileWork(item.rel, refused=True, code_sources={ReasonCode.SOURCE_FILE_REFUSED.code: [source]})


def _analyze(job: ScanJob, item: WorkItem) -> FileWork:
    suffix = PurePosixPath(item.rel).suffix.lower()
    out = FileWork(item.rel, swept=_sweep(job, item, suffix))
    out.code_sources = {code: list(found) for code, found in (out.swept.sources if out.swept else {}).items()}
    if not item.adapter:
        return out
    adapter = ADAPTER_BY_SUFFIX.get(suffix, suffix)  # Story 7.6a: names the source of the file's own codes
    owner = job.owner.get(item.rel)
    enabled = file_checks(suffix, owner, job.disabled, job.runnable)
    local = tuple(c for c in enabled if not c.gathers)
    try:
        out.ts_prefiltered = _prefiltered(job, item, suffix)
        facts = (SourceFacts(item.rel, diagnostics=markup_diagnostics(item.text, item.rel)) if out.ts_prefiltered
                 else _facts(job, item, suffix, out))
    except AdapterDependencyMissing:
        out.adapter_missing = True  # Story 6.3: the file is NOT_RUN, the other files are still checked
        _emitted(out, ReasonCode.ADAPTER_DEPENDENCY_MISSING.code, adapter)
        return out
    out.ran = [c.check_id for c in enabled]
    before = len(job.tailwind.not_run)
    try:
        facts = job.tailwind.apply(item.rel, _known(job, facts, item.rel, owner), enabled,
                                   ADAPTER_BY_SUFFIX.get(suffix))
    finally:  # handed back through `FileWork`, also when run in the main process (a refused file: dropped)
        out.tailwind_not_run = job.tailwind.not_run[before:]
        del job.tailwind.not_run[before:]
    own = partial_entry(item.rel, facts)
    for code in own["reasonCodes"] if own is not None else ():
        _emitted(out, code, adapter)  # Story 7.6a: the Source adapter's own file codes
    out.partial = merge_partial(item.rel, out.swept, own)
    out.unresolved = unresolved_entry(item.rel, facts, enabled, ADAPTER_BY_SUFFIX.get(suffix))
    out.bridged_uses = count_bridged_uses(facts.facts, job.bridged.get(owner or "", frozenset()),
                                          item.rel in job.definitions)  # Story 7.1a
    ctx = job.context(item.path, item.rel, owner)
    out.signals = extract_file_signals(item.rel, facts, adapter == JSX_ADAPTER, ctx.contrast,
                                       lost_links(facts.facts, ctx) if adapter == HTML_ADAPTER else ())
    skips = ctx.contrast.skips.places if ctx.contrast is not None else []
    skipped = len(skips)
    try:
        out.issues = merge_issues(out.swept, run_checks(facts, FACT_KINDS_BY_SUFFIX[suffix], local, ctx))
    finally:  # Story 7.3b: handed back through `FileWork`, also when run in the main process (a refused file: dropped)
        out.contrast_skips = skips[skipped:]
        del skips[skipped:]
    kinds = frozenset().union(*(c.gathers for c in enabled))
    if kinds:
        out.gathered = SourceFacts(item.rel, facts.of_kinds(kinds), facts.diagnostics)
    return out
