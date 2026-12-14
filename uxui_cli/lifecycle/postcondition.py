"""Postcondition of a Transaction (AD-6, AD-7; Story 2.6b, LC-03): checked after the files are written, before the Lock.

The Lock is the commit marker, so it may only pin what is on disk:
- the Runtime on disk matches the Pin of the Lock about to be written (`frameworkdata.verify_locked_runtime`, the one
  Runtime-vs-Lock check `status`, `context` and `verify` also use: AD-20 digest of `MANIFEST.json`, then every file);
- the Ownership manifest on disk is the new one, and each of its `managed` entries this Transaction answers for matches
  the file on disk: every `runtime`-source file (alpha.1 entries have no source: Runtime) and every entry, file or
  Managed block, whose file the Transaction wrote. An entry of another source carried over unchanged for a file the
  Transaction did not touch is not this Transaction's postcondition (Story 2.5: such drift never stops these commands).
A failure raises `POSTCONDITION_FAILED` (exit 5); the caller rolls the Transaction back to its preimages.
"""
from __future__ import annotations

from collections.abc import Collection, Mapping
from pathlib import Path
from typing import Any

from ..frameworkdata import verify_locked_runtime
from ..kernel import UxuiError, load_json, safe_inside
from .filestate import read_file_state
from .layout import VENDOR_REL
from .ownership import MANAGED_MANIFEST_REL, SOURCE_RUNTIME, managed_drift


def _answered_entries(manifest: Mapping[str, Any], written: Collection[str]) -> dict[str, Any]:
    """The part of `manifest` this Transaction answers for (see module docstring)."""
    files = {rel: e for rel, e in manifest.get("files", {}).items()
             if rel in written or e.get("source", SOURCE_RUNTIME) == SOURCE_RUNTIME}
    blocks = {rel: m for rel, m in manifest.get("managedBlocks", {}).items() if rel in written}
    return {"files": files, "managedBlocks": blocks}


def postcondition_problems(root: Path, *, new_lock: Mapping[str, Any] | None, new_managed: Mapping[str, Any] | None,
                           written: Collection[str]) -> list[str]:
    """Every postcondition that does not hold on disk (empty = all hold)."""
    problems: list[str] = []
    if new_lock is not None:
        ok, why = verify_locked_runtime(safe_inside(root, VENDOR_REL), new_lock)
        if not ok:
            problems.append(f"{VENDOR_REL}: {why}")
    if new_managed is not None:
        manifest_path = safe_inside(root, MANAGED_MANIFEST_REL)
        if not manifest_path.is_file() or load_json(manifest_path) != new_managed:
            problems.append(f"{MANAGED_MANIFEST_REL}: differs from the manifest the Transaction wrote")
        answered = _answered_entries(new_managed, set(written))
        states = {rel: read_file_state(root, rel) for rel in [*answered["files"], *answered["managedBlocks"]]}
        drift = managed_drift(answered, states)
        problems += [f"{rel}: modified after write" for rel in drift["modified"]]
        problems += [f"{rel}: missing after write" for rel in drift["missing"]]
    return problems


def check_postconditions(root: Path, *, new_lock: Mapping[str, Any] | None, new_managed: Mapping[str, Any] | None,
                         written: Collection[str]) -> None:
    """Raise `POSTCONDITION_FAILED` unless every postcondition holds; the Lock is written only after this returns."""
    problems = postcondition_problems(root, new_lock=new_lock, new_managed=new_managed, written=written)
    if problems:
        raise UxuiError("Postcondition failed after writing files; the Transaction was rolled back and the Lock "
                        "was not written: " + "; ".join(problems), reason_code="POSTCONDITION_FAILED",
                        paths=sorted({p.split(":", 1)[0].split("#", 1)[0] for p in problems}))
