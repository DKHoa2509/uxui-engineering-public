"""Aliases a project declares for its imports (Stories 6.2/6.3; FR-22; AD-9, AD-2), read as data, never run.

- `tsconfig.json` / `jsconfig.json`: `compilerOptions.baseUrl` and `paths`, after `extends` (one relative path or a
  list of them; as in TypeScript the config itself wins, then the last one listed). `references` to a config file
  (the `tsconfig.app.json` of a Vite project) are tried after it: that file, not the root one, declares the aliases.
- `package.json` `imports` (`#x/*`): every relative target of an entry, whatever its condition.

A config that cannot be read gives no alias. What a file may pull in is capped (constants below).
"""
from __future__ import annotations

import json
import posixpath
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from typing import Any

from .scope import nfc

ALIAS_CONFIG_NAMES = ("tsconfig.json", "jsconfig.json")
PACKAGE_MANIFEST = "package.json"
# Configs read for one `extends` tree, referenced configs of one config and targets of one `imports` entry: far above
# real projects; a hostile file stops there.
MAX_EXTENDED_CONFIGS = 32
MAX_REFERENCES = 16
MAX_IMPORT_TARGETS = 32
_JSON = ".json"

ReadText = Callable[[str], "str | None"]
Paths = tuple[tuple[str, tuple[str, ...]], ...]


@dataclass(frozen=True)
class AliasConfig:
    """`baseUrl` (project-relative folder, None when unset) and `paths` (pattern -> project-relative targets);
    `references`: the configs it references, tried in order when it does not resolve an import."""

    base_url: str | None
    paths: Paths
    references: tuple[AliasConfig, ...] = ()

    def as_json(self) -> list[Any]:
        return [self.base_url, [[p, list(t)] for p, t in self.paths], [r.as_json() for r in self.references]]


def project_path(folder: str, rel: str) -> str | None:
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


def _load(rel: str, read: ReadText) -> dict[str, Any]:
    text = read(rel)
    if text is None:
        return {}
    try:
        data = json.loads(strip_jsonc(text))
    except (ValueError, RecursionError):
        return {}  # an unreadable config gives no alias; relative imports still resolve
    return data if isinstance(data, dict) else {}


def _extended(data: Mapping[str, Any], folder: str) -> list[str]:
    """Project files `extends` names, as listed; a package name is not one of them."""
    listed = data.get("extends")
    named = [x for x in (listed if isinstance(listed, list) else [listed]) if isinstance(x, str) and x.startswith(".")]
    found = (project_path(folder, x if x.endswith(_JSON) else x + _JSON) for x in named[-MAX_EXTENDED_CONFIGS:])
    return [rel for rel in found if rel is not None]


def _merged(config_rel: str, load: Callable[[str], dict[str, Any]]) -> AliasConfig:
    base_url: str | None = None
    declared: tuple[str, dict[str, Any]] | None = None  # (folder `paths` are relative to without `baseUrl`, `paths`)
    seen: set[str] = set()
    todo = [config_rel]  # a stack, the config that wins on top
    while todo and len(seen) < MAX_EXTENDED_CONFIGS:
        rel = todo.pop()
        if rel in seen:
            continue
        seen.add(rel)
        data, folder = load(rel), posixpath.dirname(rel)
        options = data.get("compilerOptions")
        options = options if isinstance(options, dict) else {}
        if base_url is None and isinstance(options.get("baseUrl"), str):
            base_url = project_path(folder, options["baseUrl"])
        if declared is None and isinstance(options.get("paths"), dict):
            declared = folder, options["paths"]
        todo.extend(_extended(data, folder))
    if declared is None:
        return AliasConfig(base_url, ())
    anchor = base_url if base_url is not None else declared[0]
    return AliasConfig(base_url, tuple(
        (pattern, tuple(t for t in (project_path(anchor, x) for x in targets if isinstance(x, str)) if t is not None))
        for pattern, targets in declared[1].items() if isinstance(targets, list)))


def _referenced(data: Mapping[str, Any], folder: str) -> list[str]:
    """Config files `references` names (a folder is left out: its own config is nearer to the files in it)."""
    listed = data.get("references")
    named = [r["path"] for r in (listed if isinstance(listed, list) else [])[:MAX_REFERENCES]
             if isinstance(r, dict) and isinstance(r.get("path"), str) and r["path"].endswith(_JSON)]
    return [rel for rel in (project_path(folder, p) for p in named) if rel is not None]


def load_alias_config(config_rel: str, read: ReadText) -> AliasConfig:
    """The aliases of the config at `config_rel` (see the module text)."""
    docs: dict[str, dict[str, Any]] = {}

    def load(rel: str) -> dict[str, Any]:
        if rel not in docs:
            docs[rel] = _load(rel, read)
        return docs[rel]
    referenced = _referenced(load(config_rel), posixpath.dirname(config_rel))
    return replace(_merged(config_rel, load), references=tuple(_merged(r, load) for r in referenced if r != config_rel))


def alias_configs(files: frozenset[str], read: ReadText) -> dict[str, AliasConfig]:
    """Folder -> the alias config of the `tsconfig.json` (else `jsconfig.json`) in it, for every such project file."""
    out: dict[str, AliasConfig] = {}
    for name in reversed(ALIAS_CONFIG_NAMES):  # tsconfig.json wins over jsconfig.json in the same folder
        for rel in sorted(f for f in files if posixpath.basename(f) == name):
            out[posixpath.dirname(rel)] = load_alias_config(rel, read)
    return out


def _targets(value: Any, folder: str) -> tuple[str, ...]:
    out: list[str] = []
    todo, looked = [value], 0
    while todo and looked < MAX_IMPORT_TARGETS:
        item = todo.pop()
        looked += 1
        if isinstance(item, str) and item.startswith("./"):
            found = project_path(folder, item)
            out += [found] if found is not None else []
        elif isinstance(item, (dict, list)):
            nested = list(item.values()) if isinstance(item, dict) else item
            todo.extend(reversed(nested[:MAX_IMPORT_TARGETS]))
    return tuple(dict.fromkeys(out))


def manifest_files(files: frozenset[str]) -> list[str]:
    return sorted(f for f in files if posixpath.basename(f) == PACKAGE_MANIFEST)


def package_imports(files: frozenset[str], read: ReadText) -> dict[str, AliasConfig]:
    """Folder -> the `imports` of the `package.json` in it (empty without any: Node looks no further up)."""
    out: dict[str, AliasConfig] = {}
    for rel in manifest_files(files):
        folder, declared = posixpath.dirname(rel), _load(rel, read).get("imports")
        out[folder] = AliasConfig(None, tuple((key, _targets(value, folder)) for key, value in declared.items()
                                              if key.startswith("#")) if isinstance(declared, dict) else ())
    return out
