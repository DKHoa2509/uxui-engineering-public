"""`git check-ignore` / tracked-path queries (Stories 5.6 and 8.6), split out of `git.py` to keep files short.

Every subprocess still starts in `git.py` (`_call`/`_stdout`: fixed argv, no shell, `GIT_*` env removed).
"""
from __future__ import annotations

from pathlib import Path

from .errors import UnavailableError
from .git import _call, _stdout, _z_list

# Story 5.6 (FR-55): one `git check-ignore` over the paths `init` plans to write (a local index read, like `git status`).
GIT_CHECK_IGNORE_TIMEOUT_SEC = 15
# `git check-ignore` exit codes: 0 some path ignored, 1 none ignored (128: not a work tree or a usage error).
_CHECK_IGNORE_OK = (0, 1)
_CHECK_IGNORE_ARGS = ("check-ignore", "-z", "--stdin")


def git_check_ignore(repo: Path, paths: list[str], timeout: float = GIT_CHECK_IGNORE_TIMEOUT_SEC) -> list[str] | None:
    """Story 5.6 (FR-55, TR-18): the paths of `paths` (relative to `repo`) a `.gitignore` or exclude file of the work
    tree ignores, per git itself (tracked files are never reported). None when `repo` is not in a work tree, git
    cannot start or does not finish in time: the caller then has nothing to warn about."""
    if not paths:
        return []
    try:
        r = _call(repo, _CHECK_IGNORE_ARGS, timeout, stdin=b"\0".join(p.encode("utf-8", errors="surrogateescape") for p in paths))
    except UnavailableError:  # git cannot start or times out: nothing to warn about
        return None
    return _z_list(r.stdout) if r.returncode in _CHECK_IGNORE_OK else None


# --- Story 8.6 (FR-28, AD-2): may a CLI run from a git-ignored directory of the project? ------------------------
_CHECK_IGNORE_VERBOSE_ARGS = ("check-ignore", "--verbose", "-z", "--stdin")  # `-z` needs the path on stdin
_TRACKED_UNDER_ARGS = ("--literal-pathspecs", "ls-files", "-z", "--cached", "--")


def git_ignore_rule(repo: Path, rel: str, timeout: float) -> tuple[str, str] | None:
    """(source file, pattern) of the rule `git check-ignore -v` reports for `rel` (relative to `repo`, the git root),
    None when no rule matches or git fails. A negated pattern (`!…`) comes back as is: it means "not ignored"."""
    r = _call(repo, _CHECK_IGNORE_VERBOSE_ARGS, timeout, stdin=rel.encode("utf-8", errors="surrogateescape") + b"\0")
    fields = r.stdout.decode("utf-8", errors="surrogateescape").split("\0") if r.returncode == 0 else []
    return (fields[0], fields[2]) if len(fields) >= 4 and fields[0] and fields[2] else None


def git_tracked_under(repo: Path, rel: str, timeout: float) -> list[str] | None:
    """Index paths at or under `rel` (relative to `repo`), or None when git fails."""
    out = _stdout(repo, (*_TRACKED_UNDER_ARGS, rel), timeout)
    return None if out is None else _z_list(out)
