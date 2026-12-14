"""Classes of one file resolved under the themes of its App scope (Story 6.7; FR-23; AD-10, AD-11).

The Source adapters stay pure (text, path) -> facts: each `class_token` keeps its `raw` text, and this step resolves it
again under every theme of the App scope (`tailwind.resolve_class(raw, theme)`), one per config candidate:
- declarations: the union over the themes (a literal under any candidate is an Issue at the place of use, AD-11);
- unresolved: no theme gives a declaration and at least one says the class should have one (a color or length
  utility): an `unresolved-class` diagnostic (`TAILWIND_CLASS_UNRESOLVED`), never guessed;
- `theme_kinds`: the theme sections (`color`, `length`) the class was looked up in, under any theme: where the App
  scope could not read that section of a candidate, the file's Check is `NOT_RUN` (`TAILWIND_CONFIG_UNRESOLVED`).
The adapter's own `unresolved-class` diagnostics (resolved without a theme) are replaced. A class not resolved whose
theme section is `hidden` (some candidate could not give it) is no `unresolved-class`: the unread config decides it.
"""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, replace

from ..adapters.tailwind import UNRESOLVED_MESSAGE, resolve_class
from ..adapters.tailwind_theme import TailwindTheme
from ..facts import UNRESOLVED_CLASS, ClassTokenFact, Diagnostic, Fact, SourceFacts


@dataclass(frozen=True)
class ThemedFacts:
    facts: SourceFacts
    kinds: frozenset[str]  # theme sections the file's classes were looked up in


def _resolve(fact: ClassTokenFact, themes: Sequence[TailwindTheme]) -> tuple[ClassTokenFact, bool, frozenset[str]]:
    results = [resolve_class(fact.raw, theme) for theme in themes]
    declarations = tuple(dict.fromkeys(d for r in results if r.declarations for d in r.declarations))
    alpha = next((r.alpha for r in results if r.declarations and r.alpha is not None), None)
    variants = next((r.variants for r in results if r.declarations), results[0].variants if results else fact.variants)
    unresolved = not declarations and any(r.unresolved for r in results)
    kinds = frozenset(k for r in results for k in r.theme_kinds)
    if not declarations:
        alpha = next((r.alpha for r in results if r.alpha is not None), None)
    themed = replace(fact, declarations=declarations or None, alpha=alpha, variants=variants)
    return themed, unresolved, kinds


def apply_themes(facts: SourceFacts, themes: Sequence[TailwindTheme],
                 hidden: frozenset[str] = frozenset()) -> ThemedFacts:
    """`facts` with every `class_token` resolved under `themes` (see the module text)."""
    out: list[Fact] = []
    diagnostics = [d for d in facts.diagnostics if d.kind != UNRESOLVED_CLASS]
    kinds: set[str] = set()
    for fact in facts.facts:
        if not isinstance(fact, ClassTokenFact) or not fact.raw:
            out.append(fact)
            continue
        themed, unresolved, found = _resolve(fact, themes)
        out.append(themed)
        kinds |= found
        if unresolved and not found & hidden:
            diagnostics.append(Diagnostic(UNRESOLVED_CLASS, fact.file, fact.line, fact.column, fact.snippet,
                                          UNRESOLVED_MESSAGE))
    return ThemedFacts(replace(facts, facts=tuple(out), diagnostics=tuple(diagnostics)), frozenset(kinds))
