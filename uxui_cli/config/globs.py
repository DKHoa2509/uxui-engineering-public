"""Glob matching of project-relative POSIX paths for `excludeGlobs` and the Framework test/story globs (Story 5.1).

A pattern is matched against the whole path, segment by segment: `**` spans zero or more directories, `*`, `?` and
`[...]` match inside one segment (`fnmatch` rules, case-sensitive like git paths). Pure: no file is read.
"""
from __future__ import annotations

import re
from fnmatch import fnmatchcase
from functools import lru_cache

ANY_DIRS = "**"
_MAGIC = frozenset("*?[")  # a pattern segment without them matches only itself (`fnmatchcase`)
# Paths and patterns whose split form is remembered: a run matches each of ~50k project paths against many patterns.
SPLIT_MEMO_SIZE = 1 << 17


@lru_cache(maxsize=SPLIT_MEMO_SIZE)
def _parts(path: str) -> tuple[str, ...]:
    return tuple(p for p in path.split("/") if p)


@lru_cache(maxsize=SPLIT_MEMO_SIZE)
def _rooted(path: str) -> str:
    return "/" + "/".join(_parts(path))


def glob_matches(path: str, pattern: str) -> bool:
    """Whether the project-relative POSIX `path` matches `pattern` (see the module text)."""
    if _MAGIC.isdisjoint(pattern):
        return _parts(path) == _parts(pattern)  # what `_match` gives a pattern of literal segments
    if "[" not in pattern:  # `*`, `?`, `**` only: `compile_glob` is exact for them (no bracket set to translate)
        return compile_glob(pattern).fullmatch(_rooted(path) if _parts(path) else "") is not None
    return _match(_parts(path), _parts(pattern))


def any_glob_matches(path: str, patterns: tuple[str, ...] | list[str]) -> bool:
    return any(glob_matches(path, p) for p in patterns)


@lru_cache(maxsize=4096)
def _match(parts: tuple[str, ...], pats: tuple[str, ...]) -> bool:
    if not pats:
        return not parts
    head, rest = pats[0], pats[1:]
    if head == ANY_DIRS:
        return any(_match(parts[i:], rest) for i in range(len(parts) + 1))
    return bool(parts) and fnmatchcase(parts[0], head) and _match(parts[1:], rest)


def _segment_regex(seg: str) -> str:
    out: list[str] = []
    i = 0
    while i < len(seg):
        ch = seg[i]
        close = seg.find("]", i + 2) if ch == "[" else -1
        if ch == "*":
            out.append("[^/]*")
        elif ch == "?":
            out.append("[^/]")
        elif close != -1:
            body = seg[i + 1:close]
            body = "^" + body[1:] if body.startswith("!") else body
            out.append("[" + body.replace("\\", "\\\\").replace("[", "\\[") + "]")
            i = close
        else:
            out.append(re.escape(ch))
        i += 1
    return "".join(out)


@lru_cache(maxsize=256)
def compile_glob(pattern: str) -> re.Pattern[str]:
    """`pattern` as one regex with the semantics of `glob_matches`, matched with `fullmatch` against `"/" + path`
    (Story 5.2: Profile route signals test every path of an App scope, so the per-call recursion is too slow)."""
    pats = [p for p in pattern.split("/") if p]
    return re.compile("".join("(?:/[^/]+)*" if p == ANY_DIRS else "/" + _segment_regex(p) for p in pats))


def path_matches(path: str, pattern: str) -> bool:
    """`glob_matches` through `compile_glob`."""
    return compile_glob(pattern).fullmatch(_rooted(path)) is not None
