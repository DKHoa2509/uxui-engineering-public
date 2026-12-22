"""Resolve the static import specifiers of a JS/TS file to project files (Stories 6.2/6.3; FR-22; AD-9, AD-2).

Pure: the caller gives the set of project files and the aliases (`alias_config`); nothing is run, `node_modules` is
never looked into. A specifier resolves to a project-relative POSIX path, or to None (a package, a URL, a file the
project does not list):

- relative (`./x`, `../x`): against the importing file's folder;
- otherwise, through the nearest `tsconfig.json` or `jsconfig.json` above the importing file (inside the project):
  `paths` (one `*` per pattern, longest matching prefix first; targets relative to `baseUrl`, else to the config
  declaring `paths`), then `baseUrl`, then the configs it references; `#x` also through the `imports` of the nearest
  `package.json` (`Aliases`);
- each base path is tried as written, then with a TypeScript suffix in place of a JS one (`./a.js` -> `./a.ts`),
  then with each suffix of `RESOLVE_SUFFIXES`, then as a folder's `index` file. A query (`?raw`) is dropped.
"""
from __future__ import annotations

import posixpath
from collections.abc import Mapping
from dataclasses import dataclass, field

from .alias_config import AliasConfig, Paths, project_path

# Suffixes tried after a suffix-less specifier, in TypeScript's order.
RESOLVE_SUFFIXES = (".tsx", ".ts", ".jsx", ".js", ".mjs", ".cjs", ".mts", ".cts")
# A JS suffix written in an import may name the TypeScript file (`moduleResolution: node16/bundler`).
TS_FOR_JS = {".js": (".ts", ".tsx"), ".jsx": (".tsx",), ".mjs": (".mts",), ".cjs": (".cts",)}
_WILDCARD = "*"
PACKAGE_IMPORT = "#"  # first character of a `package.json` `imports` specifier


def nearest_alias_config(importer: str, configs: Mapping[str, AliasConfig]) -> AliasConfig | None:
    folder = posixpath.dirname(importer)
    while True:
        if folder in configs:
            return configs[folder]
        if folder == "":
            return None
        folder = posixpath.dirname(folder)


def _candidates(base: str) -> list[str]:
    root, suffix = posixpath.splitext(base)
    found = [base] + [root + ts for ts in TS_FOR_JS.get(suffix, ())]
    found += [base + s for s in RESOLVE_SUFFIXES] + [posixpath.join(base, "index" + s) for s in RESOLVE_SUFFIXES]
    return found


def _first_file(base: str | None, files: frozenset[str]) -> str | None:
    if base is None:
        return None
    return next((c for c in _candidates(base) if c in files), None)


def matching_targets(spec: str, paths: Paths) -> list[tuple[str, tuple[str, ...]]]:
    """(text the `*` stands for, targets) of each pattern matching `spec`, the best match first."""
    matches: list[tuple[int, str, tuple[str, ...]]] = []
    for pattern, targets in paths:
        if _WILDCARD not in pattern:
            if spec == pattern:
                matches.append((len(pattern) + 1, "", targets))  # an exact pattern wins over every wildcard
            continue
        prefix, _, suffix = pattern.partition(_WILDCARD)
        if spec.startswith(prefix) and spec.endswith(suffix) and len(spec) >= len(prefix) + len(suffix):
            matches.append((len(prefix), spec[len(prefix):len(spec) - len(suffix)], targets))
    return [(star, targets) for _, star, targets in sorted(matches, key=lambda m: -m[0])]


def _alias_bases(spec: str, alias: AliasConfig) -> list[str | None]:
    bases: list[str | None] = []
    for star, targets in matching_targets(spec, alias.paths):
        bases.extend(t.replace(_WILDCARD, star, 1) for t in targets)
    if alias.base_url is not None:
        bases.append(project_path(alias.base_url, spec))
    return bases


def resolve_specifier(spec: str, importer: str, files: frozenset[str], alias: AliasConfig | None) -> str | None:
    """The project file `spec` (as written in `importer`) names, None when it names none (see the module text)."""
    spec = spec.split("?", 1)[0]
    if not spec or spec.startswith("/") or "://" in spec:
        return None
    if spec in (".", "..") or spec.startswith(("./", "../")):
        return _first_file(project_path(posixpath.dirname(importer), spec), files)
    if alias is None:
        return None
    bases = (base for config in (alias, *alias.references) for base in _alias_bases(spec, config))
    return next((hit for hit in (_first_file(b, files) for b in bases) if hit is not None), None)


@dataclass(frozen=True)
class Aliases:
    """Every alias of a project: `configs` / `packages`, folder -> what the config / `package.json` in it declares."""

    configs: Mapping[str, AliasConfig] = field(default_factory=dict)
    packages: Mapping[str, AliasConfig] = field(default_factory=dict)

    def resolve(self, spec: str, importer: str, files: frozenset[str]) -> str | None:
        found = resolve_specifier(spec, importer, files, nearest_alias_config(importer, self.configs))
        if found is None and spec.startswith(PACKAGE_IMPORT):
            found = resolve_specifier(spec, importer, files, nearest_alias_config(importer, self.packages))
        return found

    def declares(self, spec: str, importer: str) -> bool:
        """Whether a declared pattern matches `spec`, whatever its target is (`baseUrl` and `*` match
        everything: not counted)."""
        near = nearest_alias_config(importer, self.configs)
        return near is not None and any(matching_targets(spec, tuple(p for p in c.paths if p[0] != _WILDCARD))
                                        for c in (near, *near.references))
