"""Informational cross-route visual & shell consistency signals (G-01, G-05; ARC-006).

Strictly observational: never emits an Issue, never changes status, exitCode or conformanceGaps.
Collected per file in `workers.analyze` from already-parsed `SourceFacts` and aggregated per App scope:
- `shellHideRules`: CSS rules hiding a shell header/nav (`display: none` / `visibility: hidden` on `:has(...)`
  or `.site-header` / `.app-header` / `.top-nav` / `> header`).
- `multipleShellHeaders`: App scopes with >= 2 distinct files defining `<header>` elements.
- `repeatedPagePatterns`: App scopes where >= 3 distinct CSS files define distinct page-local `*-intro`,
  `*-hero` or `*-card` selectors.
- `darkColorSchemeOverrides`: CSS rules pinning `:root`/`html` to `color-scheme: light` in an App scope
  whose declared `modes.themes` includes `dark`.
- `controlNamesFromData`: per App scope, how many buttons and links are named only by a value the page writes.
- `stickyWithoutScrollPadding`: App scopes with a bar that stays and no `scroll-padding` (`sticky_bars.py`), whole runs only.
Plus the notes of `review_notes.py`, one item per file, and `repeatedComponentBuilds` (`component_builds.py`), counted over the
run and not per App scope.
"""
from __future__ import annotations

import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from .component_builds import REPEATED_COMPONENT_BUILDS, Build, aggregate_builds, file_builds
from .facts import DECLARATION, DeclarationFact, ElementFact, SourceFacts
from .review_notes import MAX_NOTE_LINES, REVIEW_NOTES, Notes, aggregate_notes, file_notes, names_from_data
from .sticky_bars import STICKY_WITHOUT_SCROLL_PADDING, Bars, aggregate_bars, file_bars
from .use_contrast import ScopePalette

CONSISTENCY_SIGNALS_FIELD = "consistencySignals"
CONTROL_NAMES_FROM_DATA = "controlNamesFromData"
_SHELL_SELECTOR = re.compile(
    r"(?i)(?::has\([^)]*\)\s*[>+~ ]*\s*(?:\.[a-z0-9_-]*(?:header|nav)[a-z0-9_-]*|header|nav)\b|"
    r"(?:^|[\s,>+~])(?:\.site-header|\.app-header|\.top-nav|header\.site-header|nav\.site-nav)\b|"
    r">\s*header\b)"
)
_ROOT_SELECTOR = re.compile(r"(?i)(?:^|,)\s*(?::root|html)\s*(?:,|$)")
_PAGE_PATTERN = re.compile(r"\.([a-z][a-z0-9_-]*-(intro|hero|card))\b", re.IGNORECASE)
_LIGHT_ONLY = re.compile(r"^\s*light(?:\s+only)?\s*$", re.IGNORECASE)
_HIDE_DECL = {("display", "none"), ("visibility", "hidden")}
_MIN_HEADER_FILES = 2
_MIN_REPEATED_PATTERN_FILES = 3


@dataclass(frozen=True)
class FileSignals:
    """Compact per-file observational data returned by workers."""

    rel: str
    has_header: bool = False
    shell_hides: tuple[dict[str, Any], ...] = ()
    page_patterns: tuple[tuple[str, str], ...] = ()  # (suffix, ".selector")
    light_color_schemes: tuple[dict[str, Any], ...] = ()
    notes: Notes = field(default_factory=dict)
    component_builds: tuple[Build, ...] = ()
    names_from_data: int = 0
    bars: Bars = ((), False)


def empty_consistency_signals() -> dict[str, list[dict[str, Any]]]:
    return {
        "shellHideRules": [],
        "multipleShellHeaders": [],
        "repeatedPagePatterns": [],
        "darkColorSchemeOverrides": [],
        **{name: [] for name in REVIEW_NOTES},
        REPEATED_COMPONENT_BUILDS: [],
        CONTROL_NAMES_FROM_DATA: [],
        STICKY_WITHOUT_SCROLL_PADDING: [],
    }


def _selector_of(context: Sequence[str]) -> str:
    """Return the innermost non-at-rule CSS selector from a `DeclarationFact.context` tuple."""
    for part in reversed(context):
        if not part.lstrip().startswith("@"):
            return part
    return ""


def extract_file_signals(rel: str, facts: SourceFacts, jsx: bool = False,
                         palette: ScopePalette | None = None, lost_links: Sequence[int] = ()) -> FileSignals:
    """Extract lightweight observational signals from one file's already-parsed facts."""
    has_header = False
    shell_hides: list[dict[str, Any]] = []
    seen_hides: set[tuple[int, str]] = set()
    page_patterns: set[tuple[str, str]] = set()
    light_schemes: list[dict[str, Any]] = []
    seen_schemes: set[tuple[int, str]] = set()

    for fact in facts.facts:
        if isinstance(fact, ElementFact):
            if fact.tag.lower() == "header":
                has_header = True
        elif isinstance(fact, DeclarationFact) and fact.kind == DECLARATION:
            selector = _selector_of(fact.context)
            if not selector:
                continue
            prop, val = fact.property.lower(), fact.value.strip().lower()
            if (prop, val) in _HIDE_DECL and _SHELL_SELECTOR.search(selector):
                key = (fact.line, selector)
                if key not in seen_hides:
                    seen_hides.add(key)
                    shell_hides.append({"file": rel, "line": fact.line, "selector": selector,
                                        "declaration": f"{fact.property}: {fact.value}"})
            if prop == "color-scheme" and _ROOT_SELECTOR.search(selector) and _LIGHT_ONLY.match(fact.value):
                key = (fact.line, selector)
                if key not in seen_schemes:
                    seen_schemes.add(key)
                    light_schemes.append({"file": rel, "line": fact.line, "selector": selector, "value": fact.value.strip()})
            for m in _PAGE_PATTERN.finditer(selector):
                page_patterns.add(("-" + m.group(2).lower(), "." + m.group(1)))

    return FileSignals(
        rel=rel,
        has_header=has_header,
        shell_hides=tuple(shell_hides),
        page_patterns=tuple(sorted(page_patterns)),
        light_color_schemes=tuple(light_schemes),
        notes=file_notes(facts.facts, jsx, palette, lost_links),
        component_builds=file_builds(rel, facts.facts),
        names_from_data=names_from_data(facts.facts, jsx),
        bars=file_bars(facts.facts),
    )


def aggregate_consistency_signals(
    file_signals: Iterable[FileSignals],
    owner: Mapping[str, str],
    scope_themes: Mapping[str, Sequence[str]],
    icon_paths: Sequence[str] = (),
    scope_densities: Mapping[str, Sequence[str]] | None = None,
    whole: bool = True,
) -> dict[str, list[dict[str, Any]]]:
    """Aggregate per-file signals into deterministic Envelope `consistencySignals`; `whole`: every file of the project was read."""
    shell_hides: list[dict[str, Any]] = []
    header_files: dict[str, set[str]] = {}
    patterns: dict[tuple[str, str], dict[str, set[str]]] = {}  # (scope, suffix) -> {file: {selector}}
    dark_overrides: list[dict[str, Any]] = []
    from_data: dict[str, int] = {}

    ordered = sorted(file_signals, key=lambda s: s.rel)
    for sig in ordered:
        scope = owner.get(sig.rel, "default")
        for h in sig.shell_hides:
            shell_hides.append({"appScope": scope, **h})
        if sig.names_from_data:
            from_data[scope] = from_data.get(scope, 0) + sig.names_from_data
        if sig.has_header:
            header_files.setdefault(scope, set()).add(sig.rel)
        for suffix, sel in sig.page_patterns:
            patterns.setdefault((scope, suffix), {}).setdefault(sig.rel, set()).add(sel)
        themes = scope_themes.get(scope, ())
        if "dark" in themes:
            for item in sig.light_color_schemes:
                dark_overrides.append({"appScope": scope, **item})

    multiple_headers = [
        {"appScope": scope, "files": sorted(files)}
        for scope, files in sorted(header_files.items())
        if len(files) >= _MIN_HEADER_FILES
    ]
    repeated_patterns = []
    for (scope, suffix), by_file in sorted(patterns.items()):
        if len(by_file) >= _MIN_REPEATED_PATTERN_FILES:
            all_selectors = sorted({s for sels in by_file.values() for s in sels})
            if len(all_selectors) >= _MIN_REPEATED_PATTERN_FILES:
                repeated_patterns.append({
                    "appScope": scope,
                    "suffix": suffix,
                    "files": sorted(by_file),
                    "selectors": all_selectors,
                })

    return {
        "shellHideRules": shell_hides,
        "multipleShellHeaders": multiple_headers,
        "repeatedPagePatterns": repeated_patterns,
        "darkColorSchemeOverrides": dark_overrides,
        **aggregate_notes(((s.rel, s.notes) for s in ordered), owner, icon_paths,
                          scope_densities or {}),
        REPEATED_COMPONENT_BUILDS: aggregate_builds(((s.rel, s.component_builds) for s in ordered), owner,
                                                    MAX_NOTE_LINES),
        CONTROL_NAMES_FROM_DATA: [{"appScope": scope, "count": n} for scope, n in sorted(from_data.items())],
        STICKY_WITHOUT_SCROLL_PADDING: aggregate_bars(((s.rel, s.bars) for s in ordered), owner,
                                                      MAX_NOTE_LINES) if whole else [],
    }
