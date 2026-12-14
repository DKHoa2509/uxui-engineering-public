"""Story 2.2 follow-up: dry-run and apply Envelopes list each path to create, replace or delete (AC1 of Story 2.2).

`planOperations` is an added Envelope field (AD-5): every alpha.1 field stays, in its order. The apply
changes exactly the listed paths, Runtime files, Lock, Ownership manifest, Backup slots and the
Transaction lock file included.

Covers FR-1, FR-2, FR-8; AD-5, AD-6.
"""
from __future__ import annotations

import hashlib
import re
import shutil
from pathlib import Path
from typing import Any

import pytest

from tests.conftest import _make_sample_web_repo
from uxui_cli.lifecycle import init_project, rollback_project, uninstall_project, update_project
from tests.frameworkdata.trust import trusting
from tests.fixtures.init_inputs import stack_inputs

COMMANDS = ("init", "install", "update", "rollback", "uninstall")
TEMPLATE_OF = {"init": "fresh", "install": "fresh", "update": "r1", "rollback": "r2", "uninstall": "r2"}
OPERATION_KEYS = ["create", "replace", "delete"]
# alpha.1 Envelope fields of each write command, in order (the dry-run; apply adds recovery/transaction).
ALPHA1_FIELDS = {
    "init": ["action", "applied", "projectRoot", "runtimeVersion", "manifestSha256", "detectedStack",
             "migrationNotes", "configDiff", "plannedFiles", "hosts", "lock"],
    "update": ["action", "applied", "fromVersion", "toVersion", "migrationNotes", "configDiff", "filesWritten",
               "filesDeleted", "newLock"],
    "rollback": ["action", "applied", "fromVersion", "toVersion", "configDiff", "filesWritten", "filesDeleted"],
    "uninstall": ["action", "applied", "projectRoot", "managedFilesToRemove", "managedBlocksToStrip",
                  "vendorRemoved", "retainedModifiedFiles", "retainedCustomerData"],
}
_SLOT_RE = re.compile(r"(\.uxui/transactions/backups/)\d+-[0-9a-f]{6}-")


def _zip(rel: dict, key: str) -> tuple[Path, str, str]:
    r = rel[key]
    return Path(r["consumerZip"]), r["consumerZipSha256"], r["version"]


@pytest.fixture(scope="module")
def templates(tmp_path_factory: pytest.TempPathFactory, two_releases: dict) -> dict[str, Path]:
    """`fresh`: sample repo; `r1`: initialized at r1; `r2`: r1 updated to r2 (one Backup slot)."""
    base = tmp_path_factory.mktemp("plan-ops-templates")
    fresh = _make_sample_web_repo(base / "fresh")
    r1 = _make_sample_web_repo(base / "r1")
    z1, s1, _ = _zip(two_releases, "r1")
    init_project(r1, hosts=["claude", "codex"], **stack_inputs(r1), profile="saas-erp-crm",
                 artifact_zip=z1, trust_catalog=trusting(z1), artifact_sha256=s1, apply=True)
    r2 = base / "r2" / "web-app"
    shutil.copytree(r1, r2, symlinks=True)
    z2, s2, v2 = _zip(two_releases, "r2")
    update_project(r2, artifact_zip=z2, trust_catalog=trusting(z2), artifact_sha256=s2, target_version=v2, apply=True)
    return {"fresh": fresh, "r1": r1, "r2": r2}


def _repo(tmp_path: Path, templates: dict[str, Path], key: str) -> Path:
    repo = tmp_path / "web-app"
    shutil.copytree(templates[key], repo, symlinks=True)
    return repo


def _call(command: str, repo: Path, rel: dict, *, apply: bool) -> dict[str, Any]:
    z1, s1, v1 = _zip(rel, "r1")
    z2, s2, v2 = _zip(rel, "r2")
    if command == "init":
        return init_project(repo, hosts=["claude"], **stack_inputs(repo), artifact_zip=z1, trust_catalog=trusting(z1),
                            artifact_sha256=s1, apply=apply)
    if command == "install":
        return init_project(repo, hosts=["gemini"], **stack_inputs(repo), target_version=v1,
                            artifact_zip=z1, trust_catalog=trusting(z1), artifact_sha256=s1, apply=apply)
    if command == "update":
        return update_project(repo, artifact_zip=z2, trust_catalog=trusting(z2), artifact_sha256=s2, target_version=v2, apply=apply)
    if command == "rollback":
        return rollback_project(repo, to_version=v1, apply=apply)
    return uninstall_project(repo, apply=apply)


def _hashes(repo: Path) -> dict[str, str]:
    return {p.relative_to(repo).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(repo.rglob("*")) if p.is_file()}


def _assert_exact(ops: dict[str, list[str]], before: dict[str, str], after: dict[str, str]) -> None:
    created = sorted(set(after) - set(before))
    deleted = sorted(set(before) - set(after))
    replaced = sorted(rel for rel in set(before) & set(after) if before[rel] != after[rel])
    assert ops == {"create": created, "replace": replaced, "delete": deleted}


def _slotless(ops: dict[str, list[str]]) -> dict[str, list[str]]:
    return {k: [_SLOT_RE.sub(r"\1<slot>-", rel) for rel in v] for k, v in ops.items()}


@pytest.mark.parametrize("command", COMMANDS)
def test_story_2_2_follow_up_apply_changes_exactly_the_listed_paths(
    command: str, tmp_path: Path, templates: dict[str, Path], two_releases: dict
) -> None:
    repo = _repo(tmp_path, templates, TEMPLATE_OF[command])
    dry = _call(command, repo, two_releases, apply=False)
    before = _hashes(repo)
    applied = _call(command, repo, two_releases, apply=True)
    _assert_exact(applied["planOperations"], before, _hashes(repo))
    # The dry-run lists the same paths; only the Backup slot's time/random name differs between two plans.
    assert _slotless(dry["planOperations"]) == _slotless(applied["planOperations"])


def test_story_2_2_follow_up_update_lists_runtime_lock_manifest_and_backup_slot(
    tmp_path: Path, templates: dict[str, Path], two_releases: dict
) -> None:
    repo = _repo(tmp_path, templates, "r1")
    ops = _call("update", repo, two_releases, apply=False)["planOperations"]
    listed = [rel for k in OPERATION_KEYS for rel in ops[k]]
    assert {".uxui/lock.json", ".uxui/managed-files.json"} <= set(ops["replace"])
    assert "design.config.json" not in {p for v in ops.values() for p in v}  # Story 2.12: the config is seeded
    assert any(rel.startswith("vendor/rulebook/") for rel in listed)
    assert any(rel.startswith(".uxui/transactions/backups/") and "/vendor_rulebook/" in rel for rel in ops["create"])
    assert not any(rel.startswith(".uxui/transactions/active.json") or "/pre-" in rel for rel in listed)


def test_story_2_2_follow_up_update_lists_the_backup_slot_it_prunes(
    tmp_path: Path, templates: dict[str, Path], two_releases: dict
) -> None:
    repo = _repo(tmp_path, templates, "r2")  # one slot already; the second update keeps 2 and prunes one
    _call("update", repo, two_releases, apply=True)
    # Story 2.9 (FR-6): one slot per version, so the slot of the same version (the newest one) is pruned, not the oldest.
    same_version = sorted(p.name for p in (repo / ".uxui/transactions/backups").iterdir())[-1]
    before = _hashes(repo)
    applied = _call("update", repo, two_releases, apply=True)
    _assert_exact(applied["planOperations"], before, _hashes(repo))
    deleted = applied["planOperations"]["delete"]
    assert any(rel.startswith(f".uxui/transactions/backups/{same_version}/") for rel in deleted)


@pytest.mark.parametrize("command", COMMANDS)
def test_story_2_2_follow_up_plan_operations_is_an_added_field(
    command: str, tmp_path: Path, templates: dict[str, Path], two_releases: dict
) -> None:
    repo = _repo(tmp_path, templates, TEMPLATE_OF[command])
    dry = _call(command, repo, two_releases, apply=False)
    fields = ALPHA1_FIELDS["init" if command == "install" else command]
    # Story 8.4: `skillProjection` (init, install, update, rollback), `directoriesToRemove` (update, rollback).
    story_8_4 = (["skillProjection", "instructionFiles"] if command in ("init", "install")  # Story 8.7
                 else ["skillProjection", "instructionFiles", "directoriesToRemove"])
    added = (["directoriesToRemove", "backupSlotsToRemove", "planOperations"] if command == "uninstall"  # Story 2.13
             else ["formatUpgrades", "instructionLinks", *story_8_4, "planOperations"])  # Stories 2.3, 2.13
    if command in ("init", "install"):  # Stories 5.3, 5.6: before Story 8.4's fields (Envelope order of `plan_init`)
        added[2:2] = ["outOfScopeAppScopes", "paths", "plannedFileActions"]
    if command == "rollback":
        added.insert(-1, "tokensExports")  # Story 6.8 follow-up
    assert list(dry)[:len(fields)] == fields and list(dry)[len(fields):] == added
    ops = dry["planOperations"]
    assert list(ops) == OPERATION_KEYS
    for paths in ops.values():
        assert paths == sorted(set(paths))
        assert all(not p.startswith("/") and "\\" not in p and ".." not in p.split("/") for p in paths)
    applied = _call(command, repo, two_releases, apply=True)
    assert list(applied)[:len(fields)] == fields and "planOperations" in applied
