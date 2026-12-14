"""`uxui release build` from the committed tree (Story 1.8; FR-16, AD-18, AD-20; audit MV-06, TP-03).

The release content comes from git at the commit being built, never from the work tree: the source
file list is `git ls-files -z` (the commit tree under `--allow-dirty`), every byte is the blob of that commit, and the payload generator and
the ZIP builder run on that export in a temporary directory. A dirty work tree stops the build with
`WORKTREE_DIRTY` unless `--allow-dirty` is given; then `commitSha` ends in `+dirty` and the channel
is `dev`. A CLI that is not a git checkout of the Framework (wheel install) stops with
`NOT_A_FRAMEWORK_CHECKOUT`. All git calls go through `kernel` (AD-2).
"""
from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Any

from uxui_cli.kernel import (
    VERSION,
    ConflictError,
    InvalidError,
    UnavailableError,
    git_head_sha,
    git_ls_files,
    git_ls_tree,
    git_read_blobs,
    git_toplevel,
    git_worktree_changes,
)

from uxui_cli.frameworkdata import DATA_DIR_REL

from .bundle import build_release_bundle
from .payload import build_runtime_payload

# `commitSha` suffix and channel of a build made with `--allow-dirty` (FR-16).
DIRTY_SUFFIX = "+dirty"
DEV_CHANNEL = "dev"
# git tree entry modes of regular files; symlinks (120000) and submodules (160000) are never shipped.
REGULAR_FILE_MODES = ("100644", "100755")
# How many uncommitted paths the WORKTREE_DIRTY message names.
DIRTY_PATHS_SHOWN = 5
SOURCE_EXPORT_DIR = "source"


def require_framework_checkout(root: Path | None) -> Path:
    """`root` when it is the top of a git work tree with a commit; else `NOT_A_FRAMEWORK_CHECKOUT`."""
    top = git_toplevel(root) if root is not None else None
    if root is None or top is None or top.resolve() != Path(root).resolve() or git_head_sha(root) is None:
        where = "a wheel install" if root is None else str(root)
        raise UnavailableError(
            f"uxui release build needs a git checkout of the Framework; this CLI runs from {where}. "
            "Clone the Framework repository and run `uxui release build` there",
            reason_code="NOT_A_FRAMEWORK_CHECKOUT",
        )
    return Path(root).resolve()


def worktree_changes(root: Path) -> list[str]:
    """Uncommitted changes git reports (tracked edits, staged changes, untracked files not ignored)."""
    changes = git_worktree_changes(root)
    if changes is None:
        raise UnavailableError(f"git status failed in {root}", reason_code="NOT_A_FRAMEWORK_CHECKOUT")
    return changes


def export_commit(root: Path, dest: Path, commit: str, *, dirty: bool = False) -> list[str]:
    """Write every file of the commit with its blob bytes from `commit` into `dest`; returns the paths.

    Clean tree: the list is `git ls-files -z` (equal to the commit tree, checked). Dirty tree
    (`--allow-dirty`): the list is the commit tree itself, whatever the index holds, so a staged
    removal or rename never drops a committed file and a staged-only file is never exported.
    """
    tracked, tree = git_ls_files(root), git_ls_tree(root, commit)
    if tracked is None or tree is None:
        raise UnavailableError(f"git could not list commit {commit} in {root}", reason_code="NOT_A_FRAMEWORK_CHECKOUT")
    if not dirty and set(tracked) != set(tree):
        raise ConflictError(
            f"git ls-files differs from commit {commit} although git status is clean; commit or reset the index",
            reason_code="WORKTREE_DIRTY",
        )
    paths = sorted(tree)
    for p in paths:
        mode, kind, _ = tree[p]
        if kind != "blob" or mode not in REGULAR_FILE_MODES:
            raise InvalidError(f"Symlink or submodule forbidden in distribution source: {p}")
    blobs = git_read_blobs(root, sorted({tree[p][2] for p in paths}))
    if blobs is None:
        raise UnavailableError(f"git could not read the blobs of commit {commit}", reason_code="NOT_A_FRAMEWORK_CHECKOUT")
    for p in paths:
        target = dest / p
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(blobs[tree[p][2]])  # private temp export, not a user file (no atomic write needed)
    return paths


def _checked_head(root: Path | None, *, allow_dirty: bool) -> tuple[Path, str, list[str]]:
    """(checkout, HEAD sha, uncommitted changes); `WORKTREE_DIRTY` on a dirty tree unless `allow_dirty`."""
    repo = require_framework_checkout(root)
    changes = worktree_changes(repo)
    if changes and not allow_dirty:
        shown = ", ".join(c[3:] if len(c) > 3 else c for c in changes[:DIRTY_PATHS_SHOWN])
        raise ConflictError(
            f"Work tree has {len(changes)} uncommitted change(s) ({shown}); commit or stash them, "
            "or pass --allow-dirty for a dev build of the last commit",
            reason_code="WORKTREE_DIRTY",
        )
    head = git_head_sha(repo)
    if head is None:
        raise UnavailableError(f"git rev-parse HEAD failed in {repo}", reason_code="NOT_A_FRAMEWORK_CHECKOUT")
    return repo, head, changes


def export_wheel_source(root: Path | None, dest: Path, *, version: str = VERSION) -> str:
    """Story 1.9b (AD-18): the wheel source tree of HEAD in `dest`; returns the commit sha.

    The export of `build_release_from_git` plus the Runtime payload built from it into
    `dest/uxui_cli/_data`, so `python -m build` on `dest` never reads the work tree. Clean tree only.
    """
    repo, head, _ = _checked_head(root, allow_dirty=False)
    export_commit(repo, Path(dest), head)
    build_runtime_payload(Path(dest), version=version, data_dir=Path(dest) / DATA_DIR_REL)
    return head


def build_release_from_git(
    root: Path | None, out_dir: Path, *, version: str = VERSION, allow_dirty: bool = False, wheel: Path | None = None
) -> dict[str, Any]:
    """Build the release bundle of HEAD of the Framework checkout `root` (None = wheel install).

    `wheel` (Story 1.9b): a wheel from `export_wheel_source` of the same commit; checked against this export.
    """
    repo, head, changes = _checked_head(root, allow_dirty=allow_dirty)
    with tempfile.TemporaryDirectory(prefix="uxui-release-export-") as tmp:
        source = Path(tmp) / SOURCE_EXPORT_DIR
        export_commit(repo, source, head, dirty=bool(changes))
        result = build_release_bundle(
            source,
            out_dir,
            version=version,
            commit_sha=head + DIRTY_SUFFIX if changes else head,
            channel=DEV_CHANNEL if changes else None,
            wheel=wheel,
        )
    result["commitSha"] = head + DIRTY_SUFFIX if changes else head
    return result
