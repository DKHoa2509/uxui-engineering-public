"""What one file of an App scope has to know of the others before its Checks run (plan alpha.13, 1b, 1d, 1f; AD-10, AD-21).

Read once in the main process over every candidate of the project, not only the files of a narrow scope, so `--scope
changed` says the same as `--scope full`; each worker gets the result in `ScanJob.project_css`. Files of no App scope count for
each. Only what a file of the run may ask for is looked for:

- `media`: names declared with `@custom-media` in a `.css` file, asked by `@media (--x)`;
- `appearance`: selectors a `.css` file gives `appearance: none`, whatever the screen, asked by a styled `select`;
- `modules`: CSS modules a JS/TS file imports (`css_modules.py`);
- `framework`: App scopes with a `--ds-` token in any file, asked by `data-theme` and its like in a page.

The facts in the cache never depend on them (its key holds one file's text): `known_media` runs after it, like the Tailwind
themes.
"""
from __future__ import annotations

import re
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field, replace
from pathlib import Path, PurePosixPath

from .adapters import css_facts
from .appearance import SELECT_TAG, narrowing, removes_appearance
from .css_modules import Modules, known_modules, without_known
from .derived_tokens import CSS_SUFFIX, RESERVED, project_text
from .facts import AT_RULE, DECLARATION, AtRuleFact, DeclarationFact, SourceFacts
from .import_graph import IMPORT_SOURCE_SUFFIXES
from .index_view import IndexView
from .media_query import CUSTOM_MEDIA_MESSAGE
from .source_limits import SourceRefused

_ASKS_MEDIA = re.compile(r"\(\s*--[\w-]")
_ASKS_MODES = re.compile(r"\bdata-(?:brand|theme|density)\b", re.IGNORECASE)
_DECLARES_MEDIA = re.compile(r"@custom-media\s", re.IGNORECASE)
_HTML_SUFFIXES = frozenset({".html", ".htm"})
_CUSTOM_MEDIA = "custom-media"
_APPEARANCE = "appearance"

Asked = Iterable[tuple[str, str, str | None]]  # path, text, App scope of each file of the run


@dataclass(frozen=True)
class ProjectCss:
    media: Mapping[str | None, frozenset[str]] = field(default_factory=dict)
    appearance: Mapping[str | None, tuple[str, ...]] = field(default_factory=dict)
    framework: frozenset[str] = frozenset()
    modules: Modules = frozenset()  # CSS modules the project has (`css_modules.py`)

    def known_media(self, facts: SourceFacts, scope: str | None) -> SourceFacts:
        """The facts without the diagnostics of the custom media the App scope declares."""
        names = self.media.get(None, frozenset()) | self.media.get(scope, frozenset())
        told = {CUSTOM_MEDIA_MESSAGE.format(n, n) for n in names}
        if not told or not any(d.message in told for d in facts.diagnostics):
            return facts
        return replace(facts, diagnostics=tuple(d for d in facts.diagnostics if d.message not in told))

    def known_classes(self, facts: SourceFacts, rel: str) -> SourceFacts:
        return without_known(facts, rel, self.modules)

    def appearance_of(self, scope: str | None) -> tuple[str, ...]:
        own = self.appearance.get(scope, ()) if scope is not None else ()
        return (*self.appearance.get(None, ()), *own)


def _declared_media(facts: SourceFacts) -> Iterator[str]:
    for f in facts.of_kinds((AT_RULE,)):
        if isinstance(f, AtRuleFact) and f.supported and f.name == _CUSTOM_MEDIA:
            name = f.prelude.split(None, 1)[0] if f.prelude.strip() else ""
            if name.startswith("--"):
                yield name


def _without_appearance(facts: SourceFacts) -> Iterator[str]:
    for f in facts.of_kinds((DECLARATION,)):
        if isinstance(f, DeclarationFact) and removes_appearance(f) and not narrowing(f.context):
            yield f.context[-1]


def _framework(files: Mapping[str, str | None], scopes: Sequence[str], read: Callable[[str], str | None]) -> frozenset[str]:
    """The App scopes of `scopes` with a Framework token in a file; style files first, they nearly always have it."""
    left, found = set(scopes), set()
    for rel in sorted(files, key=lambda r: (PurePosixPath(r).suffix.lower() != CSS_SUFFIX, r)):
        if not left:
            break
        owner = files[rel]
        if (owner is None or owner in left) and RESERVED in (read(rel) or ""):
            found.update(left if owner is None else {owner})
            left -= found
    return frozenset(found)


def project_css(root: Path, files: Mapping[str, str | None], asked: Asked, view: IndexView | None,
                disk_name: Callable[[str], str] = str, listed: Iterable[str] = ()) -> ProjectCss:
    """`files`: every candidate of the project -> its App scope (module text); `listed`: every file of the project."""
    asked = list(asked)
    media = select = False
    scopes: set[str] = set()
    for rel, text, scope in asked:
        suffix = PurePosixPath(rel).suffix.lower()
        if suffix == CSS_SUFFIX:
            media = media or _ASKS_MEDIA.search(text) is not None
            select = select or SELECT_TAG in text.lower()
        elif suffix in _HTML_SUFFIXES and scope is not None and _ASKS_MODES.search(text):
            scopes.add(scope)

    def read(rel: str) -> str | None:
        return project_text(root, rel, view, disk_name)

    names: dict[str | None, set[str]] = {}
    selectors: dict[str | None, dict[str, None]] = {}
    paths = [rel for rel in sorted(files) if PurePosixPath(rel).suffix.lower() == CSS_SUFFIX] if media or select else []
    if view is not None:
        view.prefetch(paths)
    for rel in paths:
        text = read(rel) or ""
        asks = (media and _DECLARES_MEDIA.search(text) is not None, select and _APPEARANCE in text.lower())
        if not any(asks):
            continue
        try:
            facts = css_facts(text, rel)
        except SourceRefused:
            continue  # the scan refuses the file by name
        if asks[0]:
            names.setdefault(files[rel], set()).update(_declared_media(facts))
        if asks[1]:
            selectors.setdefault(files[rel], {}).update(dict.fromkeys(_without_appearance(facts)))
    modules = known_modules(((rel, text) for rel, text, _ in asked if PurePosixPath(rel).suffix.lower() in
                             IMPORT_SOURCE_SUFFIXES), frozenset(files), frozenset(listed), read)
    return ProjectCss({k: frozenset(v) for k, v in names.items()}, {k: tuple(v) for k, v in selectors.items()},
                      _framework(files, sorted(scopes), read) if scopes else frozenset(), modules)
