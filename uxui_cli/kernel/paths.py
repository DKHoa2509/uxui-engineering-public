"""Framework root, repo-root discovery and the safe in-root path resolver."""
from __future__ import annotations

import os
from pathlib import Path

from .errors import ConflictError, InvalidError

# uxui_cli/kernel/paths.py -> repository (or installed site) root two packages up.
FRAMEWORK_ROOT = Path(__file__).resolve().parents[2]
IGNORED_DIRS = frozenset({".git", "__pycache__", "node_modules", ".venv", ".pytest_cache"})


def list_files(root: Path) -> list[Path]:
    """Sorted regular files under `root`, skipping `IGNORED_DIRS` (alpha.1 `tools/common.py:files`)."""
    base = Path(root)
    return sorted(
        p for p in base.rglob("*") if p.is_file() and not any(x in IGNORED_DIRS for x in p.relative_to(base).parts)
    )


def find_repo_root(start: Path) -> Path:
    cur = Path(start).resolve()
    if cur.is_file():
        cur = cur.parent
    for candidate in (cur, *cur.parents):
        if (candidate / "design.config.json").is_file() or (candidate / ".uxui/lock.json").is_file():
            return candidate
        if (candidate / ".git").exists():
            return candidate
    return cur


def require_existing_project(start: Path, shown: str | None = None) -> Path:
    """`start` when it exists, else `MISSING_PATH`. `find_repo_root` climbs from a missing path to a repository above
    it, so a mistyped `--project` would report on another project; entry points call this first. `shown`: the path as
    the message may name it."""
    if not Path(start).exists():
        raise InvalidError(f"Project directory does not exist: {shown if shown is not None else start}",
                           reason_code="MISSING_PATH")
    return Path(start)


def _rooted(raw: Path) -> bool:
    """Absolute, or anchored without being absolute: on Windows `/etc/passwd` (root, no drive) and `C:x` (drive,
    no root) are not `is_absolute()` yet name a place outside any project root."""
    return raw.is_absolute() or bool(raw.drive) or bool(raw.root)


def safe_inside(root: Path, rel: str | Path, *, must_exist: bool = False) -> Path:
    root_res = Path(root).resolve()
    raw_str = str(rel)
    if not raw_str or (isinstance(rel, str) and "\\" in rel) or _rooted(Path(raw_str)):
        raise ConflictError(f"Unsafe path outside project root: {rel}", reason_code="PATH_TRAVERSAL")
    raw = Path(raw_str)
    cur = root_res
    for part in raw.parts:
        if part in ("", "."):
            continue
        if part == "..":
            raise ConflictError(f"Path traversal forbidden: {rel}", reason_code="PATH_TRAVERSAL")
        cur = cur / part
        if cur.is_symlink():
            raise ConflictError(f"Symlink component not allowed: {rel}", reason_code="SYMLINK_FORBIDDEN")
    resolved = (root_res / raw).resolve()
    if not resolved.is_relative_to(root_res):
        raise ConflictError(f"Path escapes project root: {rel}", reason_code="PATH_TRAVERSAL")
    if must_exist and not resolved.exists():
        raise InvalidError(f"Missing required path: {rel}", reason_code="MISSING_PATH")
    return resolved


def project_file(root: Path, rel: str | Path) -> Path:
    """`root / rel` for a read-only service, once its real path is known to lie inside `root` (audit 2026-12-22 item 61).

    A symlink to another place inside the project is followed (`status`, `context` and `doctor` always did; what a
    command writes or verifies goes through the stricter `safe_inside`). A real path outside `root` is refused, and the
    message names only `rel`, never where it leads. The file need not exist.
    """
    root_res = Path(root).resolve()
    path = root_res / rel
    try:
        real = path.resolve()
    except (OSError, RuntimeError) as e:  # a symlink loop
        raise ConflictError(f"Symlink cannot be resolved: {rel}", reason_code="SYMLINK_FORBIDDEN") from e
    if real.is_relative_to(root_res):
        return Path(root) / rel
    if Path(os.path.normpath(path)).is_relative_to(root_res):
        raise ConflictError(f"Symlink leads outside the project root: {rel}", reason_code="SYMLINK_FORBIDDEN")
    raise ConflictError(f"Path escapes project root: {rel}", reason_code="PATH_TRAVERSAL")


def source_inside(root: Path, path: str | Path, *, exists: bool = True) -> Path:
    """Resolve `path` under a Framework source directory with alpha.1 rules and text (Story 1.2b).

    Same checks and messages as `tools/common.py:inside`; errors are `UxuiError` subclasses.
    """
    root_res = Path(root).resolve()
    raw = Path(path)
    if _rooted(raw) or (isinstance(path, str) and "\\" in path):
        raise ConflictError(f"Unsafe path: {path}", reason_code="PATH_TRAVERSAL")
    cur = root_res
    for part in raw.parts:
        # Reject symlink components even when they resolve inside the root.
        cur = cur / part
        if cur.is_symlink():
            raise ConflictError(f"Symlink not allowed: {path}", reason_code="SYMLINK_FORBIDDEN")
    resolved = (root_res / raw).resolve()
    if not resolved.is_relative_to(root_res):
        raise ConflictError(f"Path escapes root: {path}", reason_code="PATH_TRAVERSAL")
    if exists and not resolved.exists():
        raise InvalidError(f"Missing path: {path}", reason_code="MISSING_PATH")
    return resolved
