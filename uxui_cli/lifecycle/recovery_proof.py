"""Read what the Framework recorded writing, before recovery changes anything (Epic 2 review HIGH 1; AD-4, AD-7, AD-8).

`read_ownership_proof` returns the `recovery_policy.OwnershipProof` of one Consumer repo: the Ownership manifest's
file hashes and Managed block hashes (and the blocks `recovery_blocks` renders from what is trusted), and the Skill
files of the Runtime trees the caller names (installed Runtime, Runtime directories a Transaction left). `.uxui/transactions/` is written by whoever writes the repo, so a Runtime
tree counts only when it is trusted (`runtime_trusted`): it matches the Pin of the Lock on disk (the commit marker,
`verify_locked_runtime`), or its AD-20 Runtime digest is one the CLI trusts (the CLI's own payload, or a digest of
the Trust catalog the console entry point gave the command, AD-4: only `cli/run.py` loads the catalog) and every
file matches its descriptor. Paths through a symlink and unreadable files prove nothing (left out).
Story 6.8 follow-up: `export_proof` (from `cli`, bound to the pure `tokens` renderer; `lifecycle` never imports
`tokens`, AD-1) gives the SHA-256 of every format's `tokens export` rebuilt from one trusted tree: the only proof for
an export file the zone admits by name alone. Without it such a file is never deleted or put back.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable, Collection, Iterable, Mapping

from ..frameworkdata import (
    bundled_runtime_digest,
    installed_runtime_digest,
    lock_file,
    read_lock,
    verify_installed_runtime_integrity,
    verify_locked_runtime,
)
from ..kernel import UxuiError, safe_inside
from .filestate import tree_file_hashes
from .ownership import load_managed_manifest
from .recovery_blocks import rendered_block_hashes
from .recovery_policy import OwnershipProof, recorded_blocks, recorded_manifest

SKILLS_DIR = "skills"
# A trusted Runtime tree -> SHA-256 of every format's `tokens export` rebuilt from it (`tokens.runtime_export_hashes`).
ExportProof = Callable[[Path], frozenset[str]]
# What a broken token source in a tree raises while it is rendered: that tree then proves no export.
_RENDER_ERRORS = (UxuiError, OSError, KeyError, ValueError, TypeError)


def _payload_digest() -> frozenset[str]:
    try:
        return frozenset({bundled_runtime_digest()})
    except (UxuiError, OSError):
        return frozenset()  # a CLI install without its payload trusts only the Lock on disk and the given digests


def _disk_lock(root: Path) -> Mapping[str, Any] | None:
    try:
        lock = read_lock(lock_file(root))
    except (UxuiError, OSError, UnicodeDecodeError):
        return None
    return lock if isinstance(lock, Mapping) else None


def trusted_digests(extra: Collection[str] = ()) -> frozenset[str]:
    """Runtime digests whose tree may prove ownership besides the Lock's Pin."""
    return _payload_digest() | frozenset(extra)


def runtime_trusted(runtime_dir: Path, lock: Mapping[str, Any] | None, digests: Collection[str]) -> bool:
    """Whether the Runtime tree at `runtime_dir` is one the Framework trusts (see the module docstring)."""
    if runtime_dir.is_symlink() or not runtime_dir.is_dir():
        return False
    if lock is not None and verify_locked_runtime(runtime_dir, lock)[0]:
        return True
    try:
        digest = installed_runtime_digest(runtime_dir)
    except (UxuiError, OSError):
        return False
    return digest in digests and verify_installed_runtime_integrity(runtime_dir, None)[0]


def runtime_rel_trusted(root: Path, rel: str, digests: Collection[str]) -> bool:
    try:
        path = safe_inside(root, rel)
    except UxuiError:
        return False
    return runtime_trusted(path, _disk_lock(root), digests)


def runtime_skill_hashes(runtime_dir: Path) -> dict[str, str]:
    """SHA-256 of every Skill file of a Runtime tree (path under `skills/`); `{}` when absent or a symlink."""
    skills = runtime_dir / SKILLS_DIR
    if runtime_dir.is_symlink() or skills.is_symlink() or not skills.is_dir():
        return {}
    return tree_file_hashes(skills)


def read_runtime_trees(root: Path, runtime_rels: Iterable[str], *,
                       digests: Collection[str] = ()) -> tuple[dict[str, Mapping[str, str]], frozenset[str]]:
    """(Skill files of every Runtime tree among `runtime_rels`, the trees among them that are trusted)."""
    lock, trusted = _disk_lock(root), trusted_digests(digests)
    out: dict[str, Mapping[str, str]] = {}
    ok: set[str] = set()
    for rel in runtime_rels:
        try:
            path = safe_inside(root, rel)
            out[rel] = runtime_skill_hashes(path)
            if runtime_trusted(path, lock, trusted):
                ok.add(rel)
        except (UxuiError, OSError):
            continue  # a symlinked or unreadable Runtime directory proves nothing
    return out, frozenset(ok)


def read_runtime_skills(root: Path, runtime_rels: Iterable[str], *,
                        digests: Collection[str] = ()) -> dict[str, Mapping[str, str]]:
    """Skill files of each trusted Runtime tree among `runtime_rels` (an untrusted tree is left out)."""
    trees, ok = read_runtime_trees(root, runtime_rels, digests=digests)
    return {rel: tree for rel, tree in trees.items() if rel in ok}


def read_ownership_proof(root: Path, runtime_rels: Iterable[str], *, digests: Collection[str] = (),
                         export_proof: ExportProof | None = None) -> OwnershipProof:
    try:
        manifest: object = load_managed_manifest(root)
    except (UxuiError, OSError, UnicodeDecodeError):
        manifest = {}  # nothing proven by the manifest
    trees, ok = read_runtime_trees(root, runtime_rels, digests=digests)
    return OwnershipProof(recorded_manifest(manifest), tuple(trees[rel] for rel in sorted(ok)),
                          recorded_blocks(manifest), proven_blocks(root, ok), export_hashes(root, ok, export_proof))


def export_hashes(root: Path, trusted_rels: Iterable[str], export_proof: ExportProof | None) -> frozenset[str]:
    """Union of `export_proof` over the trusted Runtime trees `trusted_rels` (empty without `export_proof`)."""
    if export_proof is None:
        return frozenset()
    out: set[str] = set()
    for rel in sorted(trusted_rels):
        try:
            out |= export_proof(safe_inside(root, rel))
        except _RENDER_ERRORS:
            continue  # a tree whose tokens cannot be rendered proves no export
    return frozenset(out)


def proven_blocks(root: Path, trusted_rels: Iterable[str]) -> frozenset[str]:
    """`recovery_blocks.rendered_block_hashes` from the Lock on disk and the trusted Runtime trees `trusted_rels`."""
    return rendered_block_hashes(root, _disk_lock(root), [safe_inside(root, rel) for rel in sorted(trusted_rels)])
