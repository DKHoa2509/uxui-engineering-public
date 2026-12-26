"""How a Check declares itself (Story 6.1, AD-10): in its own module, the one source of the Check -> Rule mapping.

Each Check module defines one `CheckDecl`: kebab-case ID, Rule IDs, the fact kinds it consumes, its layer (`static`
for every Check of `uxui verify`) and `run`, which turns facts into Issues. A Check never reads a file: it gets the
facts of one file (only the kinds it declares, in source order), the file's diagnostics, and a `CheckContext`.
It runs only when every Rule ID it declares is in the opened Runtime; else it is `NOT_RUN` / `RULE_NOT_IN_RUNTIME`.
"""
from __future__ import annotations

import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ...config import DEFAULT_STRUCTURAL_VALUES
from ..css_literals import LengthKey, structural_keys
from ..facts import FACT_KINDS, Diagnostic, Fact
from ..index_view import IndexView
from ..use_contrast import ScopePalette

# Story 6.9 (audit CT-20): the Framework structural lengths, the context default (`alpha.1` entry `css_issues`).
DEFAULT_STRUCTURAL_KEYS = structural_keys(DEFAULT_STRUCTURAL_VALUES)

STATIC_TIER = "static"  # every Check of `verify` reads source facts only (AD-10)
CHECK_ID_PATTERN = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")  # kebab-case (AD-10)


@dataclass(frozen=True)
class CheckContext:
    """What a Check may know besides the facts: the project `root`, the file's absolute `path` (an HTML link target
    is resolved against it; its existence is checked in `view` for a staged run), the Framework token CSS names
    (`known`), the px values of its breakpoint tokens (`breakpoints`, Story 6.6) and the config `modes`; Story 6.9: the
    structural lengths of the file's App scope (`structural`, from `checks.raw-length-value.structuralValues`)."""

    root: Path
    path: Path
    known: frozenset[str] = frozenset()
    modes: Mapping[str, Sequence[str]] = field(default_factory=dict)
    view: IndexView | None = None
    breakpoints: frozenset[float] = frozenset()
    structural: frozenset[LengthKey] = DEFAULT_STRUCTURAL_KEYS
    # Story 7.1a (AD-14): the file is a `tokenSources` file of a Token bridge in use in its App scope; `known` then
    # also holds the repo tokens the bridge maps there.
    token_definitions: bool = False
    # Story 7.3b: the token colors of the file's App scope the per-use contrast Checks read (None: not computed).
    contrast: ScopePalette | None = None
    # Plan alpha.13 (`project_css.ProjectCss`): selectors other files of the App scope give `appearance: none`, and
    # whether the App scope uses Framework tokens at all.
    appearance: tuple[str, ...] = ()
    framework: bool = True


# (facts of the declared kinds, diagnostics of the file, context) -> Issues.
CheckRun = Callable[[Sequence[Fact], Sequence[Diagnostic], CheckContext], list[dict[str, Any]]]


@dataclass(frozen=True)
class CheckDecl:
    check_id: str
    rule_ids: tuple[str, ...]
    fact_kinds: frozenset[str]
    run: CheckRun
    tier: str = STATIC_TIER
    # Story 6.3: Source adapters (names, `filesByAdapter` keys) whose files the Check reads; empty: every adapter that
    # emits a kind it declares. `html-document` reads HTML documents only, not the `element` facts of JSX.
    adapters: frozenset[str] = frozenset()
    # Story 6.10a (AD-24): fact kinds the Check needs from several files at once. Empty (every R2 Check): it runs in the
    # worker on one file's facts, and no fact leaves the worker. Else the worker hands back these kinds only and the
    # Check runs in the main process on them (they must be kinds it declares).
    gathers: frozenset[str] = frozenset()
    # Whether the Check reads what a class sets (`class_token.declarations`): a class Tailwind could not resolve then
    # leaves it `NOT_RUN` for the file. False: it reads only the class names, which are always known.
    resolves_classes: bool = True

    def applies_to(self, adapter: str | None) -> bool:
        return not self.adapters or adapter in self.adapters

    def __post_init__(self) -> None:
        if not CHECK_ID_PATTERN.match(self.check_id):
            raise ValueError(f"Check ID {self.check_id!r} is not kebab-case")
        if not self.rule_ids:
            raise ValueError(f"Check {self.check_id}: no Rule ID")
        unknown = set(self.fact_kinds) - set(FACT_KINDS)
        if not self.fact_kinds or unknown:
            raise ValueError(f"Check {self.check_id}: fact kinds {sorted(self.fact_kinds)} not in {FACT_KINDS}")
        if not self.gathers <= self.fact_kinds:
            raise ValueError(f"Check {self.check_id}: gathers {sorted(self.gathers)} not in its fact kinds")
