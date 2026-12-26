"""Custom properties built only from tokens (feedback on alpha.10, point 15; FND-001, AD-14).

`--row-hover: color-mix(in srgb, var(--ds-semantic-color-text-primary) 8%, transparent)` names a token use once instead of
in every rule. Such a name is a valid token where every definition of it in the project's `.css` files holds a `var()`
and gives no Issue of `css-design-values` itself: Framework tokens, repo tokens the Token bridge maps, other derived
names, and values allowed anywhere; no raw color or length, no primitive, no unknown token. One raw definition, in any
theme, and the name stays unknown. Read are the files of the App scope and the shared ones (no App scope); a definition
outside `.css` (a JSX `style`) is checked where it stands.

`colors` gives a derived name its color per theme, so the contrast Checks measure it: the definition whose selector is the
narrowest that applies in the theme. Two definitions that apply alike and differ (`.card { --x: … }`), or one inside an
at-rule beside another, leave the color unknown: the place is recorded as not evaluated, never passed.
"""
from __future__ import annotations

import re
from collections.abc import Callable, Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from ..tokens import Rgba
from .adapters import css_facts
from .checks import CheckContext, css_design_value_issues, token_walk
from .contrast_value import read_color
from .facts import CUSTOM_PROPERTY, CssValueToken, DeclarationFact
from .index_view import IndexView
from .rule_selector import RuleThemes
from .safe_read import read_project_file
from .source_limits import SourceRefused
from .source_text import source_text
from .sweep import SWEEP_MAX_FILE_BYTES
from .use_contrast import ScopePalette

CSS_SUFFIX = ".css"
RESERVED = "--ds-"
# A file without a custom property of its own holding a `var()` somewhere is not parsed.
_MAY_DEFINE = re.compile(r"(?<![\w-])--(?!ds-)[\w-]+\s*:")


@dataclass(frozen=True)
class Definition:
    """One declaration of a custom property: its file's App scope (None: shared) and the names its `var()` use."""

    fact: DeclarationFact
    app_scope: str | None
    uses: frozenset[str]


def _var_names(values: Iterable[CssValueToken]) -> frozenset[str]:
    return frozenset(str(t.children[0].value) for t in token_walk(values)
                     if t.type == "function" and (t.name or "").lower() == "var" and t.children
                     and t.children[0].type == "ident")


def project_text(root: Path, rel: str, view: IndexView | None, disk_name: Callable[[str], str]) -> str | None:
    """The file's text, None when it cannot be read: the scan names such a file itself."""
    if view is not None:
        data = view.read_bytes(rel) if view.is_file(rel) else None
    else:
        data = read_project_file(root, disk_name(rel), SWEEP_MAX_FILE_BYTES).data
    try:
        return None if data is None else source_text(data)
    except UnicodeDecodeError:
        return None


def definitions(root: Path, files: Mapping[str, str | None], view: IndexView | None,
                disk_name: Callable[[str], str] = str) -> list[Definition]:
    """Every custom property declaration of the `.css` files among `files` (path -> App scope), in path order."""
    paths = [rel for rel in sorted(files) if PurePosixPath(rel).suffix.lower() == CSS_SUFFIX]
    if view is not None:
        view.prefetch(paths)
    out: list[Definition] = []
    for rel in paths:
        text = project_text(root, rel, view, disk_name)
        if text is None or "var(" not in text or not _MAY_DEFINE.search(text):
            continue
        try:
            facts = css_facts(text, rel).of_kinds((CUSTOM_PROPERTY,))
        except SourceRefused:
            continue
        out.extend(Definition(f, files[rel], _var_names(f.value_tokens)) for f in facts
                   if isinstance(f, DeclarationFact) and not f.property.startswith(RESERVED))
    return out


def _clean(d: Definition, known: frozenset[str]) -> bool:
    """No Issue at the definition, its uses of repo names aside (those are decided by `derived_names`)."""
    own = known | {n for n in d.uses if not n.startswith(RESERVED)}
    return bool(d.uses) and not css_design_value_issues((d.fact,), (), CheckContext(Path(), Path(d.fact.file), known=own))


def derived_names(found: Sequence[Definition], known: frozenset[str]) -> list[str]:
    """The derived names, each after the ones it uses (a cycle is never reached, so never valid)."""
    by_name: dict[str, list[Definition]] = {}
    for d in found:
        by_name.setdefault(d.fact.property, []).append(d)
    needs: dict[str, set[str]] = {}
    users: dict[str, list[str]] = {}
    for name, group in by_name.items():
        if name in known or not all(_clean(d, known) for d in group):
            continue
        needs[name] = {n for d in group for n in d.uses if n not in known}
        for n in needs[name]:
            users.setdefault(n, []).append(name)
    ready = [n for n, left in needs.items() if not left]
    out: list[str] = []
    while ready:
        name = ready.pop()
        out.append(name)
        for user in users.get(name, ()):
            needs[user].discard(name)
            if not needs[user]:
                ready.append(user)
    return out


def of_scope(found: Sequence[Definition], app_scope: str) -> list[Definition]:
    return [d for d in found if d.app_scope is None or d.app_scope == app_scope]


def _selector(d: Definition) -> str | None:
    context = d.fact.context
    return context[-1] if context and not context[-1].startswith("@") else None


def _winner(group: Sequence[tuple[Definition, frozenset[str]]], theme: str) -> str | None:
    """The value in `theme`, None when it is not known (module text)."""
    applies = [(d, themes) for d, themes in group if theme in themes]
    if len({d.fact.value for d, _ in applies}) > 1:
        if any(c.startswith("@") for d, _ in applies for c in d.fact.context):
            return None
        narrowest = min(len(themes) for _, themes in applies)
        applies = [(d, themes) for d, themes in applies if len(themes) == narrowest]
    values = {d.fact.value for d, _ in applies}
    return values.pop() if len(values) == 1 else None


def colors(found: Sequence[Definition], names: Collection[str], palette: ScopePalette
           ) -> dict[str, dict[str, Rgba | None]]:
    """Name -> theme -> color of the derived `names`, given in the order of `derived_names`."""
    rules = RuleThemes(palette.theme_selectors)
    by_name: dict[str, list[tuple[Definition, frozenset[str]]]] = {n: [] for n in names}
    for d in found:
        if d.fact.property in by_name:
            by_name[d.fact.property].append((d, rules.of(_selector(d))))
    out: dict[str, dict[str, Rgba | None]] = {}
    for name in names:
        out[name] = {}
        for theme in palette.themes:
            value = _winner(by_name[name], theme)
            paint = read_color(value).paint if value is not None else None
            out[name][theme] = None if paint is None else paint.color(
                lambda n, t=theme: out[n].get(t) if n in out else palette.color(n, t))
    return out
