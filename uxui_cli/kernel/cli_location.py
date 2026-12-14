"""Story 8.6 (FR-28, AD-2): may a CLI found at a path run for a project?

A CLI whose real path (symlinks resolved) lies inside the project root or the project's git root is refused, so a repo
cannot grant itself a CLI that prints `PASS`. One exception: the path lies under a directory that a tracked
`.gitignore` ignores and under which no file is tracked (`<project>/.venv/` made by uv or pip). Without git every path
inside the project is refused; with a `.git` but a failing git too (fail closed). Only the file system and `git` are
used: the CLI found is never started.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from .errors import UxuiError
from .git import git_marker_root, git_work_tree_root
from .git_ignore import git_ignore_rule, git_tracked_under

# `detail` of a `CLI_NOT_RESOLVABLE` finding for a candidate inside the project or its git root.
INSIDE_PROJECT = "inside-project"
# Bound of each git call of the check (`rev-parse`, then one `check-ignore` and `ls-files` per ancestor directory);
# the same 5 s as alpha.1's `git rev-parse` calls.
CLI_LOCATION_GIT_TIMEOUT_SEC = 5
# Only rules of a `.gitignore` file tracked in the tree count, never `core.excludesFile` or `.git/info/exclude`
# (one tree gives one answer on every machine, as in AD-5).
GITIGNORE_NAME = ".gitignore"
# Directory of the `uxui_cli` package that is running (`uxui mcp` checks its own location at start-up).
RUNNING_CLI_DIR = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class CliLocation:
    """Where a candidate really is, whether it is refused, and the ignored directory that allows it (if any)."""

    real_path: Path
    refused: bool
    ignored_dir: str | None = None


def project_roots(project_root: Path) -> tuple[tuple[Path, ...], Path | None]:
    """(every root a CLI may not sit in, the git work tree root or None). A `.git` whose git fails still counts."""
    roots = [Path(project_root).resolve()]
    marker = git_marker_root(project_root)
    git_root: Path | None = None
    if marker is not None:
        roots.append(marker.resolve())
        try:
            top = git_work_tree_root(roots[0], CLI_LOCATION_GIT_TIMEOUT_SEC)
        except UxuiError:
            top = None
        git_root = top.resolve() if top is not None else None
        if git_root is not None:
            roots.append(git_root)
    return tuple(dict.fromkeys(roots)), git_root


def _ignored_untracked_dir(git_root: Path, real: Path) -> str | None:
    """The topmost ancestor directory of `real` that a tracked `.gitignore` ignores, when nothing under it is
    tracked; None otherwise (also when git fails)."""
    parts = real.relative_to(git_root).parts[:-1]
    for depth in range(1, len(parts) + 1):
        rel = "/".join(parts[:depth]) + "/"
        try:
            rule = git_ignore_rule(git_root, rel, CLI_LOCATION_GIT_TIMEOUT_SEC)
            if rule is None or rule[1].startswith("!"):
                continue
            source = rule[0]
            if PurePosixPath(source).name != GITIGNORE_NAME or not git_tracked_under(git_root, source, CLI_LOCATION_GIT_TIMEOUT_SEC):
                return None
            tracked = git_tracked_under(git_root, rel, CLI_LOCATION_GIT_TIMEOUT_SEC)
        except UxuiError:
            return None
        return rel.rstrip("/") if tracked == [] else None
    return None


def check_cli_location(path: Path, project_root: Path) -> CliLocation:
    """Real path of `path` and whether a CLI there is refused for `project_root` (see the module docstring)."""
    real = Path(os.path.realpath(path))
    roots, git_root = project_roots(project_root)
    if not any(real.is_relative_to(r) for r in roots):
        return CliLocation(real, False)
    ignored = _ignored_untracked_dir(git_root, real) if git_root is not None and real.is_relative_to(git_root) else None
    return CliLocation(real, ignored is None, ignored)


def running_cli_location(project_root: Path) -> CliLocation:
    """`check_cli_location` of the `uxui_cli` package that is running (AD-2: `uxui mcp` at start-up)."""
    return check_cli_location(RUNNING_CLI_DIR, project_root)
