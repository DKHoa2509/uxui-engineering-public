"""Files in the Runtime directory the Framework did not put there (AD-6, AD-8).

`vendor/rulebook/` is replaced or removed as a whole, so a file someone added there would go with it. A tree's own
descriptor (`MANIFEST.json`, kind `consumer`) says which files belong to it. `foreign_files` (pure) names the others:
- `installed` (a Lock pins the tree): a file the descriptor does not list. A listed file with other bytes is a damaged
  Runtime, which reinstalling repairs. Without a usable descriptor, `known` paths belong to the Runtime.
- no Lock: also a listed file with other bytes (git's CRLF line endings are no difference). Only an intact
  distribution, or bytes equal to `known`, may go.
Symlinks and special files are always foreign; byproducts of the system and of Python (`_byproduct`) never are.
Write commands refuse (`planner/collisions.guard_foreign_runtime_files`); recovery and `repair`, which must finish,
move the files out first (`keep_foreign_files`).
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping

from ..frameworkdata import CONSUMER_KIND, DESCRIPTOR_NAME, as_recorded, is_legacy_lock, pinned_descriptor_sha256
from ..kernel import UxuiError, load_json, safe_inside
from .filestate import tree_file_hashes
from .layout import VENDOR_REL, kept_preimage_rel

RUNTIME_FILES_KEPT_FIELD = "runtimeFilesKept"
# Written by Finder and Explorer when a directory is viewed, and by Python when a Runtime script runs.
_SYSTEM_FILES = frozenset({".DS_Store", "Thumbs.db"})
_BYTECODE_DIR, _BYTECODE_SUFFIX = "__pycache__", ".pyc"


@dataclass(frozen=True)
class RuntimeTree:
    """A Runtime directory as read: `others` are entries that are neither a regular file nor a directory ("" is the
    path itself); `listed` the descriptor's files (None: no usable descriptor); `crlf` the files that differ from it only
    in git's CRLF line endings."""

    files: Mapping[str, str] = field(default_factory=dict)
    others: tuple[str, ...] = ()
    listed: Mapping[str, str] | None = None
    crlf: frozenset[str] = frozenset()


def _listed(directory: Path) -> dict[str, str] | None:
    path = directory / DESCRIPTOR_NAME
    if path.is_symlink() or not path.is_file():
        return None
    try:
        doc = load_json(path)
    except (UxuiError, UnicodeDecodeError):
        return None  # damaged: the callers then trust no file on its word
    files = doc.get("files") if isinstance(doc, dict) and doc.get("kind") == CONSUMER_KIND else None
    return {str(rel): str(sha) for rel, sha in files.items()} if isinstance(files, dict) else None


def read_runtime_tree(directory: Path) -> RuntimeTree:
    if not directory.is_dir():
        return RuntimeTree(others=("",) if os.path.lexists(directory) else ())
    others = tuple(sorted(p.relative_to(directory).as_posix() for p in directory.rglob("*")
                          if p.is_symlink() or not (p.is_file() or p.is_dir())))
    files, listed = tree_file_hashes(directory), _listed(directory)
    return RuntimeTree(files, others, listed, _crlf_files(directory, files, listed or {}))


def _crlf_files(directory: Path, files: Mapping[str, str], listed: Mapping[str, str]) -> frozenset[str]:
    found = {rel: (directory / rel).read_bytes() for rel, sha in files.items() if listed.get(rel, sha) != sha}
    return frozenset(rel for rel, data in as_recorded(found, {"files": listed}).items() if data != found[rel])


def pinned_file_hashes(directory: Path, files: Mapping[str, str], lock: Mapping[str, Any] | None) -> Mapping[str, str]:
    """`files` (the hashes of the Runtime tree `directory`) with `MANIFEST.json` as an alpha.1 `lock` pins it."""
    sha = pinned_descriptor_sha256(directory, lock) if lock is not None and is_legacy_lock(lock) else None
    return files if sha is None else {**files, DESCRIPTOR_NAME: sha}


def _byproduct(rel: str) -> bool:
    parts = rel.split("/")
    return parts[-1] in _SYSTEM_FILES or (_BYTECODE_DIR in parts[-2:-1] and rel.endswith(_BYTECODE_SUFFIX))


def foreign_files(tree: RuntimeTree, *, installed: bool, known: Mapping[str, str]) -> list[str]:
    """Sorted paths (relative to the Runtime directory) of the entries that are not the Framework's."""
    def ours(rel: str, sha: str) -> bool:
        if rel == DESCRIPTOR_NAME and (installed or tree.listed is not None):
            return True
        if tree.listed is None:
            return known.get(rel) == sha or (installed and rel in known)
        return rel in tree.listed and (installed or tree.listed[rel] == sha or rel in tree.crlf)

    return sorted([*tree.others, *(rel for rel, sha in tree.files.items() if not ours(rel, sha) and not _byproduct(rel))])


def keep_foreign_files(root: Path, tx_id: str, runtime_rel: str, report: dict[str, Any], *,
                       known: Mapping[str, str]) -> None:
    """Move the foreign files of the Runtime directory `runtime_rel`, about to be deleted, to
    `.uxui/transactions/kept-<txId>/vendor/rulebook/` and name each in `report` (project path -> where it is now)."""
    directory = safe_inside(root, runtime_rel)
    for rel in foreign_files(read_runtime_tree(directory), installed=True, known=known):
        saved = kept_preimage_rel(tx_id, f"{VENDOR_REL}/{rel}" if rel else VENDOR_REL)
        base, n = saved, 1
        while os.path.lexists(root / saved):  # the installed and the moved-away Runtime may both hold the path
            n += 1
            saved = f"{base}.{n}"
        target = safe_inside(root, saved)
        target.parent.mkdir(parents=True, exist_ok=True)
        os.replace(directory / rel if rel else directory, target)
        kept = report.setdefault(RUNTIME_FILES_KEPT_FIELD, {})
        name = f"{VENDOR_REL}/{rel}" if rel else VENDOR_REL
        kept[name if name not in kept else f"{runtime_rel}/{rel}"] = saved
