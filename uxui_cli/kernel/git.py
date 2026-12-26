"""The only place that starts a `git` subprocess (AD-2, AD-5).

Fixed argument lists, never a shell, every `GIT_*` variable removed from the environment so the
caller's repository settings (hooks, GIT_DIR, GIT_INDEX_FILE ...) cannot redirect the call. An index other than the
usual one is an explicit argument (`index_file`, from `git_index_file.git_hook_index_file`).
"""
from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

from .errors import InvalidError, UnavailableError
from .git_programs import EMPTY_VARIABLE, LIST_KEYS_ARGS, programs_off

# Timeouts kept from alpha.1 call sites: `git status` in verify (15 s), `git rev-parse` (5 s).
GIT_STATUS_TIMEOUT_SEC = 15
GIT_REV_PARSE_TIMEOUT_SEC = 5
# Story 1.8: listing and reading every blob of a Framework commit (a few hundred files) for a release build.
GIT_EXPORT_TIMEOUT_SEC = 120

# `core.fsmonitor` of a repository names a program that `status`, `diff` and `ls-files` start: reading a project must not.
# So does a hook: `status` and `diff` run `post-index-change` when they write a refreshed index (`git_programs`: the rest).
# `--no-optional-locks`: `status` and `diff` then never write the refreshed index back; the project stays as it was.
_GIT = ("git", "--no-optional-locks", "-c", "core.fsmonitor=false", "-c", "core.hooksPath=/dev/null")
# Else git starts `git status` inside each submodule, with the filters the config of that submodule names.
_NO_SUBMODULE_STATUS = "--ignore-submodules=dirty"
_STATUS_ARGS = ("status", "--porcelain", _NO_SUBMODULE_STATUS)
_HEAD_ARGS = ("rev-parse", "HEAD")
# Story 1.8 (FR-16): every change a release build must see, untracked files included; ignored files are not changes.
_WORKTREE_STATUS_ARGS = ("status", "--porcelain=v1", "-z", "--untracked-files=all", _NO_SUBMODULE_STATUS)
_LS_FILES_ARGS = ("ls-files", "-z")
_TOPLEVEL_ARGS = ("rev-parse", "--show-toplevel")


INDEX_FILE_VARIABLE = "GIT_INDEX_FILE"


def _git_env(index_file: Path | None = None) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
    env[EMPTY_VARIABLE] = ""
    return env if index_file is None else {**env, INDEX_FILE_VARIABLE: str(index_file)}


def _run(cwd: Path, args: tuple[str, ...], timeout: float) -> subprocess.CompletedProcess[str] | None:
    try:
        return subprocess.run(
            [*_GIT, *args],
            cwd=str(cwd),
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            env=_git_env(),
            shell=False,
        )
    except OSError:
        return None


def _run_bytes(cwd: Path, args: tuple[str, ...], stdin: bytes | None = None,
               timeout: float = GIT_EXPORT_TIMEOUT_SEC) -> bytes | None:
    """stdout bytes of a successful git call (no text decoding: blob bytes and `-z` lists), else None."""
    try:
        r = subprocess.run(
            [*_GIT, *args],
            cwd=str(cwd),
            input=stdin if stdin is not None else b"",
            capture_output=True,
            timeout=timeout,
            env=_git_env(),
            shell=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    return r.stdout if r.returncode == 0 else None


def _z_list(raw: bytes) -> list[str]:
    return [x.decode("utf-8", errors="surrogateescape") for x in raw.split(b"\0") if x]


def _programs_off(repo: Path, timeout: float) -> tuple[str, ...] | None:
    """Options for a call that compares the work tree (`git_programs`), None when git fails: do not make the call."""
    keys = _run_bytes(repo, LIST_KEYS_ARGS, timeout=timeout)
    return None if keys is None else programs_off(keys)


def git_status_porcelain(repo: Path) -> str | None:
    """stdout of `git status --porcelain`, or None when git is missing or fails."""
    off = _programs_off(repo, GIT_STATUS_TIMEOUT_SEC)
    r = None if off is None else _run(repo, (*off, *_STATUS_ARGS), GIT_STATUS_TIMEOUT_SEC)
    if r is None or r.returncode != 0:
        return None
    return r.stdout


def git_head_sha(repo: Path) -> str | None:
    """Stripped stdout of `git rev-parse HEAD`, or None when git is missing or fails."""
    r = _run(repo, _HEAD_ARGS, GIT_REV_PARSE_TIMEOUT_SEC)
    if r is None or r.returncode != 0:
        return None
    return r.stdout.strip()


def git_toplevel(repo: Path) -> Path | None:
    """Root of the git work tree that holds `repo`, or None when `repo` is not inside one."""
    r = _run(repo, _TOPLEVEL_ARGS, GIT_REV_PARSE_TIMEOUT_SEC)
    if r is None or r.returncode != 0 or not r.stdout.strip():
        return None
    return Path(r.stdout.strip())


def git_marker_root(start: Path) -> Path | None:
    """Nearest directory from `start` up to the file-system root holding a `.git` file or directory.

    Story 3.4a (AD-5): "not in any git repo" means this is None. It never starts git, so a failing git
    (`NO_GIT`) is not mistaken for "no git".
    """
    cur = Path(start).resolve()
    for candidate in (cur, *cur.parents):
        if os.path.lexists(candidate / ".git"):
            return candidate
    return None


def git_worktree_changes(repo: Path) -> list[str] | None:
    """`git status --porcelain=v1 -z --untracked-files=all` entries (modified, staged, untracked not ignored).

    Empty list = clean work tree; None = git missing or failed.
    """
    off = _programs_off(repo, GIT_EXPORT_TIMEOUT_SEC)
    raw = None if off is None else _run_bytes(repo, (*off, *_WORKTREE_STATUS_ARGS))
    return None if raw is None else _pair_renames(_z_list(raw))


# Porcelain v1 status letters whose `-z` entry is followed by a separate origin-path field.
_RENAME_STATUSES = frozenset("RC")


def _pair_renames(items: list[str]) -> list[str]:
    """One entry per change: a rename/copy `XY new` and its origin field become `XY new <- old`."""
    out: list[str] = []
    it = iter(items)
    for item in it:
        if _RENAME_STATUSES & set(item[:2]):
            item = f"{item} <- {next(it, '')}"
        out.append(item)
    return out


def git_ls_files(repo: Path) -> list[str] | None:
    """`git ls-files -z`: tracked paths of the index (POSIX, repo-relative), or None on failure."""
    raw = _run_bytes(repo, _LS_FILES_ARGS)
    return None if raw is None else _z_list(raw)


def git_ls_tree(repo: Path, commit: str) -> dict[str, tuple[str, str, str]] | None:
    """`git ls-tree -r -z --full-tree <commit>`: path -> (mode, object type, object id), or None on failure."""
    raw = _run_bytes(repo, ("ls-tree", "-r", "-z", "--full-tree", commit))
    if raw is None:
        return None
    out: dict[str, tuple[str, str, str]] = {}
    for entry in _z_list(raw):
        meta, path = entry.split("\t", 1)
        mode, kind, oid = meta.split(" ")
        out[path] = (mode, kind, oid)
    return out


def git_read_blobs(repo: Path, oids: list[str], timeout: float = GIT_EXPORT_TIMEOUT_SEC) -> dict[str, bytes] | None:
    """Raw bytes of each blob (`git cat-file --batch`: no smudge, no line-ending conversion), or None."""
    if not oids:
        return {}
    raw = _run_bytes(repo, ("cat-file", "--batch"), stdin=("\n".join(oids) + "\n").encode("ascii"), timeout=timeout)
    if raw is None:
        return None
    out: dict[str, bytes] = {}
    pos = 0
    for oid in oids:
        header_end = raw.index(b"\n", pos)
        header = raw[pos:header_end].decode("ascii").split(" ")
        if len(header) != 3 or header[0] != oid or header[1] != "blob":
            return None  # `<oid> missing` or not a blob
        size = header[2]
        start = header_end + 1
        out[oid] = raw[start : start + int(size)]
        pos = start + int(size) + 1  # content is followed by one LF
    return out


# --- Story 3.5 (FR-11, AD-13): Scope `changed` / `staged` ------------------------------------------------------
# Every call takes the caller's timeout (`verify.gitTimeoutSeconds`). Git that cannot start is `NO_GIT`, a call past
# the timeout `TIMEOUT` (both NOT_RUN, exit 3); a failing call returns None and the caller names the error.
_VERSION_PATTERN = re.compile(r"git version (\d+)\.(\d+)")
# `ls-files --others` honours `.gitignore` files of the tree only, never `core.excludesFile` or `.git/info/exclude`,
# so one tree gives one Scope file on every machine (AD-5).
_UNTRACKED_ARGS = ("ls-files", "-z", "--others", "--exclude-per-directory=.gitignore")
_INDEX_ARGS = ("ls-files", "-s", "-z")
# Names only, renames split into delete + add, deleted paths left out: a Scope file holds paths that still exist.
_DIFF_NAMES_ARGS = ("diff", "--name-only", "-z", "--no-renames", "--diff-filter=d", _NO_SUBMODULE_STATUS)


def _call(cwd: Path, args: tuple[str, ...], timeout: float, stdin: bytes = b"",
          index_file: Path | None = None, options: tuple[str, ...] = ()) -> subprocess.CompletedProcess[bytes]:
    try:
        return subprocess.run([*_GIT, *options, *args], cwd=str(cwd), input=stdin, capture_output=True, timeout=timeout,
                              env=_git_env(index_file), shell=False)
    except subprocess.TimeoutExpired as e:
        raise UnavailableError(f"git {args[0]} did not finish within {timeout} s (verify.gitTimeoutSeconds)",
                               reason_code="TIMEOUT") from e
    except OSError as e:
        raise UnavailableError(f"git could not be started: {e}", reason_code="NO_GIT") from e


def _stdout(cwd: Path, args: tuple[str, ...], timeout: float, index_file: Path | None = None,
            options: tuple[str, ...] = ()) -> bytes | None:
    r = _call(cwd, args, timeout, index_file=index_file, options=options)
    return r.stdout if r.returncode == 0 else None


def _line(cwd: Path, args: tuple[str, ...], timeout: float) -> str | None:
    out = _stdout(cwd, args, timeout)
    text = out.decode("utf-8", errors="surrogateescape").strip() if out is not None else ""
    return text or None


def git_version(cwd: Path, timeout: float) -> tuple[int, int] | None:
    """(major, minor) of `git --version`, None when unreadable; raises `NO_GIT` when git cannot start."""
    m = _VERSION_PATTERN.search(_line(cwd, ("--version",), timeout) or "")
    return (int(m.group(1)), int(m.group(2))) if m else None


def git_work_tree_root(cwd: Path, timeout: float) -> Path | None:
    """`git rev-parse --show-toplevel` of `cwd`, None when `cwd` is not in a work tree."""
    top = _line(cwd, _TOPLEVEL_ARGS, timeout)
    return Path(top) if top else None


def git_commit(repo: Path, rev: str, timeout: float) -> str | None:
    """Commit id `rev` names, or None. A `rev` starting with `-` would be read as an option: refused."""
    if rev.startswith("-"):
        raise InvalidError(f"Base {rev!r} is not a revision", reason_code="BASE_NOT_FOUND")
    return _line(repo, ("rev-parse", "--verify", "--quiet", rev + "^{commit}"), timeout)


def git_upstream(repo: Path, timeout: float) -> str | None:
    """Upstream of the current branch (`@{upstream}`), or None."""
    return _line(repo, ("rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{upstream}"), timeout)


def git_merge_base(repo: Path, a: str, b: str, timeout: float) -> str | None:
    return _line(repo, ("merge-base", a, b), timeout)


def git_diff_names(repo: Path, base: str, *, cached: bool, timeout: float,
                   index_file: Path | None = None) -> list[str] | None:
    """Paths (git-root relative) that differ from commit `base`: the work tree, or the index when `cached`.

    An unchanged file with a clean filter may be among them (`git_programs`), a changed one is never left out."""
    keys = _stdout(repo, LIST_KEYS_ARGS, timeout)
    off = None if keys is None else programs_off(keys)
    if off is None:
        return None
    out = _stdout(repo, (*_DIFF_NAMES_ARGS, *(("--cached",) if cached else ()), base, "--"), timeout, index_file, off)
    return None if out is None else _z_list(out)


def git_untracked(repo: Path, timeout: float) -> list[str] | None:
    """Untracked paths not ignored by a `.gitignore` of the tree, relative to `repo` (run it at the git root)."""
    out = _stdout(repo, _UNTRACKED_ARGS, timeout)
    return None if out is None else _z_list(out)


def git_index(repo: Path, timeout: float, index_file: Path | None = None) -> dict[str, tuple[str, str]] | None:
    """Stage-0 index entries: path (relative to `repo`, the git root) -> (mode, blob id)."""
    out = _stdout(repo, _INDEX_ARGS, timeout, index_file)
    if out is None:
        return None
    entries: dict[str, tuple[str, str]] = {}
    for entry in _z_list(out):
        meta, path = entry.split("\t", 1)
        mode, oid, stage = meta.split(" ")
        if stage == "0":
            entries[path] = (mode, oid)
    return entries
