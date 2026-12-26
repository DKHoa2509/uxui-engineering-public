"""Classes of CSS modules (plan alpha.13, 2c; AD-10, AD-21): `import s from './card.module.css'`, `className={s.title}`.

The class says nothing about its value; the module does, and it is checked as its own file. So `s.title` is no gap when the
module is among the files the run looks at in this project (`sweep` targets), whatever scope was asked for. The adapter
reads one file and cannot know that: it names the specifier (`MODULE_CLASS_MESSAGE`), and `without_known` takes the
diagnostic away after the cache, like `project_css.known_media`. A specifier that is not relative goes through the aliases
of the project (`import_resolve.Aliases`); one that names no file stays.
"""
from __future__ import annotations

import re
from collections.abc import Callable, Iterable
from dataclasses import replace

from .adapters import MODULE_CLASS_MESSAGE, is_css_module
from .alias_config import alias_configs, package_imports
from .facts import SourceFacts
from .import_resolve import PACKAGE_IMPORT, Aliases

# A quoted text without spaces; a specifier longer than this is not looked for.
_QUOTED = re.compile(r"""["']([^"'\s]{1,1024})["']""")
_RELATIVE = ("./", "../")

Modules = frozenset[tuple[str, str]]  # (importing file, specifier) of each module the project has


def known_modules(asked: Iterable[tuple[str, str]], files: frozenset[str], listed: frozenset[str],
                  read: Callable[[str], str | None]) -> Modules:
    """`asked`: path and text of each JS/TS file; `files`: those the run looks at; `listed`: every file of the project."""
    named = [(rel, spec) for rel, text in asked if ".module." in text
             for spec in dict.fromkeys(m.group(1) for m in _QUOTED.finditer(text)) if is_css_module(spec)]
    if not named:
        return frozenset()
    aliases = Aliases()
    if any(not spec.startswith(_RELATIVE) for _, spec in named):
        packages = package_imports(listed, read) if any(s.startswith(PACKAGE_IMPORT) for _, s in named) else {}
        aliases = Aliases(alias_configs(listed, read), packages)
    return frozenset((rel, spec) for rel, spec in named if aliases.resolve(spec, rel, files) is not None)


def without_known(facts: SourceFacts, rel: str, modules: Modules) -> SourceFacts:
    """The facts without the diagnostics of the CSS modules the project has."""
    told = {MODULE_CLASS_MESSAGE.format(spec) for importer, spec in modules if importer == rel}
    if not told or not any(d.message in told for d in facts.diagnostics):
        return facts
    return replace(facts, diagnostics=tuple(d for d in facts.diagnostics if d.message not in told))
