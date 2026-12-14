"""Journal `schemaVersion` 2 (AD-7, AD-22; Story 2.7): states, JSON Schema, the preimage marker and the trust check.

A Journal is trusted only when it matches `journal.schema.json`, every path it lists lies in the Framework zone
(`zone.framework_zone`, derived without the Journal), no path is both created and replaced, `createdHashes` lists
exactly `createdFiles`, its Runtime entry is consistent, and from `PREIMAGES_SAVED` on `pre-<txId>/.complete` exists,
lists exactly `replacedFiles` and every preimage matches its hash. Anything else is `UNTRUSTED_JOURNAL` (exit 4) and
recovery touches nothing.
"""
from __future__ import annotations

from importlib import resources
from pathlib import Path
from typing import Any, Mapping

from jsonschema import Draft202012Validator

from ..kernel import ConflictError, UxuiError, load_json, parse_json, safe_inside, sha256_bytes, write_json
from .layout import PREIMAGE_COMPLETE_NAME, preimage_dir_rel
from .zone import FrameworkZone

JOURNAL_SCHEMA_VERSION = 2
JOURNAL_SCHEMA_NAME = "journal.schema.json"
STATES = ("PREPARED", "PREIMAGES_SAVED", "RUNTIME_SWAPPED", "FILES_WRITTEN", "LOCK_WRITTEN", "COMMITTED")
PREPARED, PREIMAGES_SAVED, RUNTIME_SWAPPED, FILES_WRITTEN, LOCK_WRITTEN, COMMITTED = STATES
# From this state on the Lock (the commit marker) is written: recovery goes forward and only cleans up (AD-7).
FORWARD_FROM = LOCK_WRITTEN
RUNTIME_NONE, RUNTIME_INSTALL, RUNTIME_REPLACE, RUNTIME_REMOVE = "none", "install", "replace", "remove"
# Runtime action -> whether the Runtime directory existed before the Transaction.
_RUNTIME_HAD_PRIOR = {RUNTIME_INSTALL: False, RUNTIME_REPLACE: True, RUNTIME_REMOVE: True}
PATH_LISTS = ("createdFiles", "replacedFiles", "createdDirectories")


def state_index(state: str) -> int:
    return STATES.index(state)


def is_forward(journal: Mapping[str, Any]) -> bool:
    return state_index(journal["state"]) >= state_index(FORWARD_FROM)


def journal_schema() -> dict[str, Any]:
    schema: dict[str, Any] = parse_json(resources.files(__package__).joinpath(JOURNAL_SCHEMA_NAME).read_text(encoding="utf-8"))
    return schema


def journal_errors(obj: Any) -> list[str]:
    """Schema errors of a `schemaVersion` 2 Journal (empty = valid)."""
    errors = sorted(Draft202012Validator(journal_schema()).iter_errors(obj), key=lambda e: [str(x) for x in e.path])
    return [f"{'/'.join(str(x) for x in e.path) or '<root>'}: {e.message}" for e in errors]


def is_v2_journal(obj: Any) -> bool:
    """alpha.1 Journals have no `schemaVersion`; any Journal that has one is read as `schemaVersion` 2 (and must match)."""
    return isinstance(obj, dict) and "schemaVersion" in obj


def new_journal(tx_id: str, kind: str, started_at: str, *, created: Mapping[str, str], replaced: list[str],
                created_dirs: list[str], runtime_action: str, runtime_had_prior: bool,
                backup_slot: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """`created` maps each created file to the SHA-256 of the bytes the Transaction writes there; `backup_slot`
    (`{name, retention}`, Story 2.9) the Backup slot the Transaction publishes once its Lock is written."""
    extra = {"backupSlot": dict(backup_slot)} if backup_slot is not None else {}
    return {**extra, "schemaVersion": JOURNAL_SCHEMA_VERSION, "txId": tx_id, "kind": kind, "state": PREPARED,
            "startedAt": started_at, "createdFiles": sorted(created), "createdHashes": dict(sorted(created.items())),
            "replacedFiles": sorted(replaced),
            "createdDirectories": sorted(created_dirs),
            "runtime": {"action": runtime_action, "hadPrior": runtime_had_prior}}


def write_preimage_marker(root: Path, tx_id: str, preimages: Mapping[str, str]) -> None:
    """`pre-<txId>/.complete`, written atomically right after the last preimage is copied (before `PREIMAGES_SAVED`)."""
    write_json(safe_inside(root, f"{preimage_dir_rel(tx_id)}/{PREIMAGE_COMPLETE_NAME}"),
               {"txId": tx_id, "preimages": dict(sorted(preimages.items()))})


def _untrusted(why: str, paths: list[str] | None = None) -> ConflictError:
    return ConflictError(f"Untrusted Transaction Journal: {why}; nothing was recovered. Inspect "
                         ".uxui/transactions/ and remove the Journal only if no write command is running",
                         reason_code="UNTRUSTED_JOURNAL", paths=paths)


def _resolves_inside(root: Path, rel: str) -> bool:
    try:
        safe_inside(root, rel)
    except UxuiError:
        return False
    return True


def _preimage_problems(root: Path, journal: Mapping[str, Any]) -> list[str]:
    tx_id = journal["txId"]
    pre_rel = preimage_dir_rel(tx_id)
    try:
        marker_path = safe_inside(root, f"{pre_rel}/{PREIMAGE_COMPLETE_NAME}")
        marker = load_json(marker_path) if marker_path.is_file() else None
    except (UxuiError, OSError, UnicodeDecodeError) as e:
        return [f"{pre_rel}/{PREIMAGE_COMPLETE_NAME} unreadable ({e})"]
    if not isinstance(marker, dict) or marker.get("txId") != tx_id or not isinstance(marker.get("preimages"), dict):
        return [f"{pre_rel}/{PREIMAGE_COMPLETE_NAME} missing or not for this Transaction"]
    listed: dict[str, Any] = marker["preimages"]
    if set(listed) != set(journal["replacedFiles"]):
        return [f"{pre_rel}/{PREIMAGE_COMPLETE_NAME} does not list exactly the replaced files"]
    problems = []
    for rel in journal["replacedFiles"]:
        try:
            pre = safe_inside(root, f"{pre_rel}/{rel}")
            intact = pre.is_file() and sha256_bytes(pre.read_bytes()) == listed[rel]
        except (UxuiError, OSError):
            intact = False
        if not intact:
            problems.append(f"preimage of {rel} missing or changed")
    # The moved-away Runtime (`runtime-pre-<txId>/`) is not required: a recovery that restored it and then stopped
    # on a file error has already put it back in place.
    return problems


def check_trusted(root: Path, journal: Any, zone: FrameworkZone) -> dict[str, Any]:
    """Return `journal` when it is a trusted `schemaVersion` 2 Journal; else raise `UNTRUSTED_JOURNAL`."""
    errors = journal_errors(journal)
    if errors:
        raise _untrusted("it does not match the Journal schema (" + "; ".join(errors[:5]) + ")")
    outside = zone.outside([*journal["createdFiles"], *journal["replacedFiles"]])
    # Story 6.8: a directory above a created `tokens export` output (zone by file name) may have been created too;
    # Story 7.4 follow-up: so may one above a created Baseline at its `paths.baseline`.
    holders = {"/".join(f.split("/")[:i]) for f in journal["createdFiles"]
               if isinstance(f, str) and (zone.is_named_file(f) or zone.is_baseline_file(f))
               for i in range(1, f.count("/") + 1)}
    outside += sorted(d for d in journal["createdDirectories"] if not zone.may_hold_created_dir(d) and d not in holders)
    if outside:
        raise _untrusted("it lists paths outside the Framework zone: " + ", ".join(outside), outside)
    unsafe = sorted(rel for rel in [*journal["createdFiles"], *journal["replacedFiles"], *journal["createdDirectories"]]
                    if not _resolves_inside(root, rel))
    if unsafe:
        raise _untrusted("it lists paths through a symlink or outside the project: " + ", ".join(unsafe), unsafe)
    if set(journal["createdHashes"]) != set(journal["createdFiles"]):
        raise _untrusted("its createdHashes do not list exactly the created files")
    both = sorted(set(journal["createdFiles"]) & set(journal["replacedFiles"]))
    if both:
        raise _untrusted("it lists paths as both created and replaced: " + ", ".join(both), both)
    runtime = journal["runtime"]
    if runtime["action"] != RUNTIME_NONE and _RUNTIME_HAD_PRIOR[runtime["action"]] != runtime["hadPrior"]:
        raise _untrusted("its Runtime action contradicts hadPrior")
    if state_index(journal["state"]) >= state_index(PREIMAGES_SAVED):
        problems = _preimage_problems(root, journal)
        if problems:
            raise _untrusted("; ".join(problems), sorted(journal["replacedFiles"]))
    result: dict[str, Any] = journal
    return result
