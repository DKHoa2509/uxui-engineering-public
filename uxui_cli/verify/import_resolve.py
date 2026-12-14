"""Resolve the static import specifiers of a JS/TS file to project files (Stories 6.2/6.3; FR-22; AD-9, AD-2).

Pure: the caller gives the set of project files and a function reading a project file's text (for `tsconfig.json` /
`jsconfig.json`); nothing is run, `node_modules` is never looked into. A specifier resolves to a project-relative
POSIX path, or to None (a package, a URL, a file the project does not list):

- relative (`./x`, `../x`): against the importing file's folder;
- otherwise, through the nearest `tsconfig.json` or `jsconfig.json` above the importing file (inside the project):
  `compilerOptions.paths` (one `*` per pattern, longest matching prefix first; targets relative to `baseUrl`, else to
  the config declaring `paths`), then `compilerOptions.baseUrl`; `extends` with a relative path is followed;
- each base path is tried as written, then with a TypeScript suffix in place of a JS one (`./a.js` -> `./a.ts`),
  then with each suffix of `RESOLVE_SUFFIXES`, then as a folder's `index` file. A query (`?raw`) is dropped.
"""
from __future__ import annotations

import json
import posixpath
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

from .scope import nfc

# Suffixes tried after a suffix-less specifier, in TypeScript's order.
RESOLVE_SUFFIXES = (".tsx", ".ts", ".jsx", ".js", ".mjs", ".cjs", ".mts", ".cts")
# A JS suffix written in an import may name the TypeScript file (`moduleResolution: node16/bundler`).
TS_FOR_JS = {".js": (".ts", ".tsx"), ".jsx": (".tsx",), ".mjs": (".mts",), ".cjs": (".cts",)}
ALIAS_CONFIG_NAMES = ("tsconfig.json", "jsconfig.json")
# A deeper `extends` chain is cut there (a loop between two configs must end).
MAX_EXTENDS_DEPTH = 8
_WILDCARD = "*"

ReadText = Callable[[str], "str | None"]


@dataclass(frozen=True)
class AliasConfig:
    """`baseUrl` (project-relative folder, None when unset) and `paths` (pattern -> project-relative targets)."""

    base_url: str | None
    paths: tuple[tuple[str, tuple[str, ...]], ...]


def _project_path(folder: str, rel: str) -> str | None:
    """`folder`/`rel` normalized; None when it leaves the project."""
    joined = posixpath.normpath(posixpath.join(folder, rel))
    if joined == ".." or joined.startswith("../") or joined.startswith("/"):
        return None
    return nfc(joined)  # the project file list uses NFC keys, including for decomposed imports


def strip_jsonc(text: str) -> str:
    """`text` without `//` and `/* */` comments outside strings and without trailing commas (tsconfig is JSONC)."""
    out: list[str] = []
    i, n = 0, len(text)
    while i < n:
        ch = text[i]
        if ch == '"':
            j = i + 1
            while j < n and text[j] != '"':
                j += 2 if text[j] == "\\" else 1
            out.append(text[i:j + 1])
            i = j + 1
        elif text.startswith("//", i):
            end = text.find("\n", i)
            i = n if end < 0 else end
        elif text.startswith("/*", i):
            end = text.find("*/", i + 2)
            i = n if end < 0 else end + 2
        elif ch in "}]":
            k = len(out) - 1
            while k >= 0 and (out[k] == "" or out[k].isspace()):
                k -= 1
            if k >= 0 and out[k] == ",":
                out[k] = ""
            out.append(ch)
            i += 1
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def _load(rel: str, read: ReadText) -> dict[str, Any] | None:
    text = read(rel)
    if text is None:
        return None
    try:
        data = json.loads(strip_jsonc(text))
    except ValueError:
        return None  # an unreadable config gives no alias; relative imports still resolve
    return data if isinstance(data, dict) else None


def load_alias_config(config_rel: str, read: ReadText) -> AliasConfig:
    """The `baseUrl` / `paths` of the config at `config_rel`, after its relative `extends` chain."""
    base_url: str | None = None
    paths: tuple[tuple[str, tuple[str, ...]], ...] | None = None
    chain: list[str] = []
    rel: str | None = config_rel
    while rel is not None and rel not in chain and len(chain) < MAX_EXTENDS_DEPTH:
        chain.append(rel)
        data = _load(rel, read)
        if data is None:
            break
        folder = posixpath.dirname(rel)
        options = data.get("compilerOptions")
        options = options if isinstance(options, dict) else {}
        if base_url is None and isinstance(options.get("baseUrl"), str):
            base_url = _project_path(folder, options["baseUrl"])
        if paths is None and isinstance(options.get("paths"), dict):
            anchor = base_url if base_url is not None else _base_of(options, folder)
            paths = tuple((pattern, tuple(t for t in (_project_path(anchor, x) for x in targets if isinstance(x, str))
                                          if t is not None))
                          for pattern, targets in options["paths"].items() if isinstance(targets, list))
        parent = data.get("extends")
        rel = (_project_path(folder, parent if parent.endswith(".json") else parent + ".json")
               if isinstance(parent, str) and parent.startswith(".") else None)
    return AliasConfig(base_url, paths or ())


def _base_of(options: Mapping[str, Any], folder: str) -> str:
    base = options.get("baseUrl")
    found = _project_path(folder, base) if isinstance(base, str) else None
    return found if found is not None else folder


def alias_configs(files: frozenset[str], read: ReadText) -> dict[str, AliasConfig]:
    """Folder -> the alias config of the `tsconfig.json` (else `jsconfig.json`) in it, for every such project file."""
    out: dict[str, AliasConfig] = {}
    for name in reversed(ALIAS_CONFIG_NAMES):  # tsconfig.json wins over jsconfig.json in the same folder
        for rel in sorted(f for f in files if posixpath.basename(f) == name):
            out[posixpath.dirname(rel)] = load_alias_config(rel, read)
    return out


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


def _alias_bases(spec: str, alias: AliasConfig) -> list[str | None]:
    bases: list[str | None] = []
    matches: list[tuple[int, str, tuple[str, ...]]] = []
    for pattern, targets in alias.paths:
        if _WILDCARD not in pattern:
            if spec == pattern:
                matches.append((len(pattern) + 1, "", targets))  # an exact pattern wins over every wildcard
            continue
        prefix, _, suffix = pattern.partition(_WILDCARD)
        if spec.startswith(prefix) and spec.endswith(suffix) and len(spec) >= len(prefix) + len(suffix):
            matches.append((len(prefix), spec[len(prefix):len(spec) - len(suffix)], targets))
    for _, star, targets in sorted(matches, key=lambda m: -m[0]):
        bases.extend(t.replace(_WILDCARD, star, 1) for t in targets)
    if alias.base_url is not None:
        bases.append(_project_path(alias.base_url, spec))
    return bases


def resolve_specifier(spec: str, importer: str, files: frozenset[str], alias: AliasConfig | None) -> str | None:
    """The project file `spec` (as written in `importer`) names, None when it names none (see the module text)."""
    spec = spec.split("?", 1)[0]
    if not spec or spec.startswith("/") or "://" in spec:
        return None
    if spec in (".", "..") or spec.startswith(("./", "../")):
        return _first_file(_project_path(posixpath.dirname(importer), spec), files)
    if alias is None:
        return None
    return next((hit for hit in (_first_file(b, files) for b in _alias_bases(spec, alias)) if hit is not None), None)
