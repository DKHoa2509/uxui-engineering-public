"""`--redact-paths` / `redactPaths` (Story 3.6, FR-12; audit MV-20): an Envelope without absolute paths.

With the flag, every path of the Envelope is a POSIX path relative to the project root: a path field
(`runtimeRoot`, `environment.cwd`) becomes relative when it is inside the project root, else null; inside any
other string, the project root becomes relative and any path at or under the working directory, the home
directory, the git root, the temporary directory or the Runtime is replaced, whole, by `REDACTED_PATH`. `projectRoot` (relative to the git root, Story 3.5) and
`base` (a commit id) are already free of absolute paths and stay as they are. Without the flag nothing changes
(alpha.1 path fields). The message of an error that escapes the run is redacted the same way.
"""
from __future__ import annotations

import os
import re
import tempfile
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any

from ..kernel import git_marker_root

# Stands for an absolute path outside the project root inside a free text (an error message, an Issue message).
REDACTED_PATH = "<redacted-path>"
PROJECT_ROOT_TEXT = "."  # the project root itself, relative to the project root
# Envelope fields whose whole value is one path: relative inside the project root, else null.
PATH_FIELDS = ("runtimeRoot", "configPath")  # Story 5.7: `configPath`
ENVIRONMENT_FIELD = "environment"
CWD_FIELD = "cwd"
# A path match ends where a path segment cannot continue (end, separator, quote, space or punctuation).
_PATH_END = r"(?=$|[\\/\s'\"`,;:)\]}])"
# The rest of a path after the project root: every character up to where a path match ends (separators included).
_REST = r"([^\s'\"`,;:)\]}]*)"
# An outside path starts where no path goes on: `/tmp` is not one inside `src/tmp/a.css` or `$DIR/tmp`.
_PATH_START = r"(?<![\w.\-~%$@+)\]}])"
# Longest rest of a quoted path looked at (a closing quote further on is not the path's): above any OS path limit used.
_MAX_QUOTED_REST = 4096


def _outside_pattern(spellings: list[str]) -> re.Pattern[str]:
    """A path at or under one of `spellings` (longest first): up to the closing quote when it is quoted (it may hold
    spaces), else up to where a path match ends."""
    base = "(?:" + "|".join(re.escape(s) for s in spellings) + ")"
    quoted = "|".join(f"(?<={q}){base}[\\\\/][^{q}\n]{{0,{_MAX_QUOTED_REST}}}(?={q})" for q in "'\"`")
    return re.compile(f"{quoted}|{_PATH_START}{base}(?:[\\\\/]{_REST[1:-1]}|{_PATH_END})")


def _spellings(path: Path) -> list[str]:
    """Every spelling of an absolute path that may reach a text (as given, resolved, POSIX form)."""
    found = [p for p in (path, path.resolve()) if p.is_absolute() and p.parent != p]  # `/` or `C:\\` names no place
    return sorted({s for p in found for s in (str(p), p.as_posix())}, key=len, reverse=True)


def _relative(path_text: str, root: Path) -> str | None:
    """`path_text` as a POSIX path relative to `root`, or None when it is not inside `root`."""
    path = Path(path_text)
    for base in (root, root.resolve()):
        for candidate in (path, path.resolve()):
            if candidate.is_relative_to(base):
                rel = candidate.relative_to(base).as_posix()
                return rel or PROJECT_ROOT_TEXT
    return None


def path_redactor(project_root: Path, outside: Iterable[Path]) -> Callable[[str], str]:
    """Text rewriter: the project root → relative (`.` alone), every path in `outside` → `REDACTED_PATH`."""
    root = Path(project_root)
    rules: list[tuple[re.Pattern[str], Callable[[re.Match[str]], str]]] = []
    for spelling in _spellings(root):
        # `<root>/x` → `x` (POSIX: on Windows `<root>\src\a.css` → `src/a.css`); `<root>` alone → `.`
        rules.append((re.compile(re.escape(spelling) + r"[\\/]" + _REST), lambda m: m.group(1).replace(os.sep, "/")))
        rules.append((re.compile(re.escape(spelling) + _PATH_END), lambda _m: PROJECT_ROOT_TEXT))
    others = sorted({s for p in outside for s in _spellings(Path(p))}, key=len, reverse=True)
    if others:
        rules.append((_outside_pattern(others), lambda _m: REDACTED_PATH))

    def redact(text: str) -> str:
        for pattern, repl in rules:
            text = pattern.sub(repl, text)
        return text

    return redact


def _walk(value: Any, redact: Callable[[str], str]) -> Any:
    if isinstance(value, dict):
        return {k: _walk(v, redact) for k, v in value.items()}
    if isinstance(value, list):
        return [_walk(v, redact) for v in value]
    if isinstance(value, str):
        return redact(value)
    return value


def outside_paths(project_root: Path, envelope: dict[str, Any] | None = None,
                  extra: Iterable[Path] = ()) -> list[Path]:
    """Absolute paths a verify Envelope may hold besides the project root: home, working directory, temporary
    directory, the git root above the project (`release_scope` names it), Runtime, config, and `extra` (Story 5.7:
    `config_source.redaction_paths`, the files an external config names)."""
    paths = [Path.home(), Path.cwd(), Path(tempfile.gettempdir())]
    top = git_marker_root(project_root)
    if top is not None:
        paths.append(top)
    for key in PATH_FIELDS:  # the Runtime and (Story 5.7) a config file outside the project root
        value = (envelope or {}).get(key)
        if isinstance(value, str) and Path(value).is_absolute():
            paths.append(Path(value))
    return [*paths, *extra]


def redact_envelope(envelope: dict[str, Any], project_root: Path, extra: Iterable[Path] = ()) -> dict[str, Any]:
    """The Envelope with every path relative to `project_root` (see module docstring); field order kept; `extra`: more
    outside paths (`outside_paths`)."""
    root = Path(project_root)
    out = dict(envelope)
    for key in PATH_FIELDS:
        if isinstance(out.get(key), str):
            out[key] = _relative(out[key], root)
    env = out.get(ENVIRONMENT_FIELD)
    if isinstance(env, dict) and isinstance(env.get(CWD_FIELD), str):
        out[ENVIRONMENT_FIELD] = {**env, CWD_FIELD: _relative(env[CWD_FIELD], root)}
    redacted: dict[str, Any] = _walk(out, path_redactor(root, outside_paths(root, envelope, extra)))
    return redacted


def redact_error(exc: BaseException, project_root: Path, extra: Iterable[Path] = ()) -> None:
    """Rewrite the message of an error that escapes the run (its type, Reason code and fields are kept)."""
    redact = path_redactor(Path(project_root), outside_paths(Path(project_root), extra=extra))
    exc.args = tuple(redact(a) if isinstance(a, str) else a for a in exc.args)
    if isinstance(exc, OSError):
        for attr in ("filename", "filename2"):
            name = getattr(exc, attr, None)
            if isinstance(name, str):
                setattr(exc, attr, redact(name))
    fields = getattr(exc, "fields", None)
    if isinstance(fields, dict):
        fields.update(_walk(fields, redact))
