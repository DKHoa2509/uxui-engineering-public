"""What one verify run hands its worker processes, and what comes back (Story 6.10a; FR-22; AD-10, AD-21, AD-24).

`ScanJob` is sent once to each worker process (pool initializer): everything a file's analysis needs besides its
text. `WorkItem` is one file: its text, whether a Source adapter reads it in this run (`adapter`) and the text
`raw-literal-sweep` sweeps (`sweep_text`). `FileWork` is the one result a worker returns for a file: Issues and the
per-file report entries of the Checks that need only that file's facts, plus (`gathered`) only the fact kinds a Check
gathering several files declares (`CheckDecl.gathers`); never the file's other facts (risk `SPA-43`: IPC load).
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ..adapters import SourceAdapter
from ..checks import CheckContext, CheckDecl
from ..consistency_signals import FileSignals
from ..contrast_diagnostics import Unevaluated
from ..css_literals import LengthKey
from ..facts import SourceFacts
from ..index_view import IndexView
from ..project_css import ProjectCss
from ..sweep import SweptSummary
from ..tailwind_config import TailwindSetup
from ..use_contrast import ScopePalette


@dataclass(frozen=True)
class ScanJob:
    root: Path
    adapters: Mapping[str, SourceAdapter]
    runnable: tuple[CheckDecl, ...]
    disabled: Mapping[str, Sequence[Mapping[str, str]]]
    owner: Mapping[str, str]
    tailwind: TailwindSetup
    known: frozenset[str]
    modes: Mapping[str, Sequence[str]]
    view: IndexView | None
    breakpoints: frozenset[float]
    structural: Mapping[str, frozenset[LengthKey]]
    default_structural: frozenset[LengthKey]
    merge_functions: tuple[str, ...]
    ts_prefilter: bool
    cache_dir: Path | None
    key_base: str
    source_kind: str  # `disk` or `index`: a staged run never shares a cache entry with the work tree
    # Stories 7.1a/7.3b (AD-14), from `token_bridge_run.BridgeScan.job_fields`: valid tokens and bridged tokens per
    # App scope, the files whose custom properties are token definitions, the token colors per App scope.
    scope_known: Mapping[str, frozenset[str]] = field(default_factory=dict)
    bridged: Mapping[str, frozenset[str]] = field(default_factory=dict)
    definitions: frozenset[str] = frozenset()
    palettes: Mapping[str, ScopePalette] = field(default_factory=dict)
    project_css: ProjectCss = field(default_factory=ProjectCss)  # what a file has to know of the other files
    shared_known: frozenset[str] | None = None  # a shared file (no App scope): `BridgeScan.shared_known`

    def structural_of(self, scope: str | None) -> frozenset[LengthKey]:
        return self.structural.get(scope or "", self.default_structural)

    def known_of(self, scope: str | None) -> frozenset[str]:
        """Framework tokens, plus the repo tokens the Token bridge maps in `scope` (a shared file: in every App scope
        using it, `shared_known`)."""
        if scope is None:
            return self.known if self.shared_known is None else self.shared_known
        return self.scope_known.get(scope, self.known)

    def context(self, path: Path, rel: str, scope: str | None) -> CheckContext:
        """The `CheckContext` of one file read by a Source adapter (worker and main process alike)."""
        return CheckContext(self.root, path, self.known_of(scope), self.modes, self.view, self.breakpoints,
                            self.structural_of(scope), token_definitions=rel in self.definitions,
                            contrast=self.palettes.get(scope) if scope is not None else None,
                            appearance=self.project_css.appearance_of(scope),
                            framework=scope in self.project_css.framework)


@dataclass(frozen=True)
class WorkItem:
    """One file: `text` for its Source adapter (`adapter`), `sweep_text` for the sweep (None: not swept)."""

    rel: str
    path: Path
    text: str
    adapter: bool
    sweep_text: str | None = None
    sweep_owner: str | None = None


@dataclass
class FileWork:
    rel: str
    adapter_missing: bool = False  # the Source adapter's parser could not be loaded: file `NOT_RUN`
    refused: bool = False  # past the limits of `source_limits`: file `NOT_RUN` (`SOURCE_FILE_REFUSED`), nothing else kept
    issues: list[dict[str, Any]] = field(default_factory=list)  # raw Issues (adapter Checks + sweep), unfiltered
    partial: dict[str, Any] | None = None
    unresolved: dict[str, Any] | None = None
    tailwind_not_run: list[dict[str, Any]] = field(default_factory=list)
    ran: list[str] = field(default_factory=list)  # Check IDs run on the file
    ts_prefiltered: bool = False  # Story 6.4 class-string step skipped (no class-merge function name in the text)
    swept: SweptSummary | None = None
    gathered: SourceFacts | None = None  # only the fact kinds of Checks that gather several files
    bridged_uses: int = 0  # Story 7.1a: `var()` uses of bridged tokens in the file
    contrast_skips: list[Unevaluated] = field(default_factory=list)  # Story 7.3b: places not evaluated, with cause
    cache_hit: bool | None = None  # Story 7.6a: facts from the verify cache (True), parsed again (False), not looked up
    # Story 7.6a: file Reason code -> what emitted it here (Source adapter name, `raw-literal-sweep` lexer)
    code_sources: dict[str, list[str]] = field(default_factory=dict)
    signals: FileSignals | None = None  # G-01/G-05 observational consistency signals
