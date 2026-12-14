"""Story 2.9 (FR-6; AD-6, AD-9, AD-22; LC-07, LC-15): Backup slots only from committed Transactions.

Post-fix tests (they import `uxui_cli` or patch the commit in process); the `baseline-cli` tests are in
`tests/test_lifecycle_backup_slots_baseline.py`. Setup runs the CLI child through `tests/lifecycle_guards/consumer.py`.
"""
from __future__ import annotations

import importlib
import json
from pathlib import Path
from typing import Any

import pytest

from tests.frameworkdata.trust import trusting
from tests.lifecycle_guards.consumer import Release, build_release, init, ok, refused, rollback, update
from uxui_cli.config import DEFAULT_BACKUP_RETENTION, backup_retention, load_schema
from uxui_cli.kernel import UxuiError
from uxui_cli.lifecycle import (
    BACKUP_SLOT_SCHEMA_VERSION,
    backup_slot_errors,
    repair_project,
    slots_to_prune,
    update_project,
)

R1, R2, R3, R4, R5 = (f"4.0.0-alpha.{n}" for n in range(1, 6))
LOCK_REL = ".uxui/lock.json"
CONFIG_REL = "design.config.json"
TX_REL = ".uxui/transactions"
BACKUPS_REL = f"{TX_REL}/backups"
JOURNAL_REL = f"{TX_REL}/active.json"
SLOT_NEW_PREFIX = "slot-new-"
# Patch target inside the package (named, not imported: outside code reaches lifecycle only through its barrel).
JOURNAL_MODULE = "uxui_cli.lifecycle.journal"
PUBLISH_TARGET = f"{JOURNAL_MODULE}.publish_slot"


@pytest.fixture(scope="module")
def releases(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Release]:
    base = tmp_path_factory.mktemp("backup-slot-releases")
    return {v: build_release(base, v, new_skill=False) for v in (R1, R2, R3, R4, R5)}


def _project(tmp_path: Path, releases: dict[str, Release], *versions: str, retention: int | None = None) -> Path:
    project = tmp_path / "consumer"
    project.mkdir(parents=True)
    ok(init(project, releases[R1]))
    if retention is not None:
        cfg = json.loads((project / CONFIG_REL).read_text(encoding="utf-8"))
        cfg["lifecycle"] = {"backupRetention": retention}
        (project / CONFIG_REL).write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
    for v in versions:
        ok(update(project, releases[v]))
    return project


def _slots(project: Path) -> dict[str, str]:
    """Slot directory name -> descriptor `version`."""
    backups = project / BACKUPS_REL
    if not backups.is_dir():
        return {}
    return {d.name: json.loads((d / "meta.json").read_text(encoding="utf-8"))["version"] for d in sorted(backups.iterdir())}


def _pending(project: Path) -> list[str]:
    return sorted(p.name for p in (project / TX_REL).iterdir() if p.name.startswith(SLOT_NEW_PREFIX))


def _lock_version(project: Path) -> str:
    return str(json.loads((project / LOCK_REL).read_text(encoding="utf-8"))["runtimeVersion"])


def _update_in_process(project: Path, rel: Release, **kw: Any) -> dict[str, Any]:
    return update_project(project, artifact_zip=rel.zip_path, artifact_sha256=rel.sha256, target_version=rel.version,
                          apply=True, trust_catalog=trusting(rel.zip_path), **kw)


def test_LC_07_slot_is_published_only_after_the_lock_is_written(
        tmp_path: Path, releases: dict[str, Release], monkeypatch: pytest.MonkeyPatch) -> None:
    project = _project(tmp_path, releases)
    seen: dict[str, Any] = {}
    real = importlib.import_module(JOURNAL_MODULE).publish_slot

    def publish(root: Path, name: str, retention: int) -> None:
        seen.update(lock=_lock_version(project), state=json.loads((project / JOURNAL_REL).read_text())["state"],
                    slots=_slots(project), pending=_pending(project))
        real(root, name, retention)

    monkeypatch.setattr(PUBLISH_TARGET, publish)
    env = _update_in_process(project, releases[R2])
    assert env["transaction"]["state"] == "COMMITTED"
    assert seen["lock"] == R2 and seen["state"] == "LOCK_WRITTEN"
    assert seen["slots"] == {} and len(seen["pending"]) == 1  # until then only in the Transaction directory
    assert list(_slots(project).values()) == [R1] and _pending(project) == []


@pytest.mark.parametrize("stage", ["PREPARED", "PREIMAGES_SAVED", "RUNTIME_SWAPPED", "FILES_WRITTEN"])
def test_LC_07_transaction_recovered_backward_publishes_and_prunes_nothing(
        stage: str, tmp_path: Path, releases: dict[str, Release]) -> None:
    project = _project(tmp_path, releases, R2, R3)
    before = _slots(project)
    with pytest.raises(RuntimeError):
        _update_in_process(project, releases[R4], inject_crash_stage=stage)
    assert _slots(project) == before and len(_pending(project)) == 1
    repair_project(project, apply=True)  # recovers the open Journal under the lock
    assert _slots(project) == before and _pending(project) == [] and _lock_version(project) == R3


@pytest.mark.parametrize("stage", ["LOCK_WRITTEN", "COMMITTED"])
def test_LC_07_transaction_recovered_forward_publishes_its_slot(
        stage: str, tmp_path: Path, releases: dict[str, Release]) -> None:
    project = _project(tmp_path, releases, R2, R3)
    with pytest.raises(RuntimeError):
        _update_in_process(project, releases[R4], inject_crash_stage=stage)
    repair_project(project, apply=True)
    assert sorted(_slots(project).values()) == [R2, R3] and _pending(project) == []
    assert _lock_version(project) == R4 and not (project / JOURNAL_REL).exists()


def test_LC_07_default_retention_keeps_the_two_newest_after_four_updates(
        tmp_path: Path, releases: dict[str, Release]) -> None:
    project = _project(tmp_path, releases, R2, R3, R4, R5)
    assert sorted(_slots(project).values()) == [R3, R4]


def test_LC_07_config_retention_three_keeps_three(tmp_path: Path, releases: dict[str, Release]) -> None:
    project = _project(tmp_path, releases, R2, R3, R4, R5, retention=3)
    assert sorted(_slots(project).values()) == [R2, R3, R4]


def test_LC_07_two_slots_of_one_version_never_coexist(tmp_path: Path, releases: dict[str, Release]) -> None:
    project = _project(tmp_path, releases, R2, R3, retention=3)
    old_r2 = [n for n, v in _slots(project).items() if v == R2]
    ok(rollback(project, R2))
    ok(update(project, releases[R3]))  # keeps another alpha.2 slot: the older one goes
    slots = _slots(project)
    assert sorted(slots.values()) == [R1, R2]
    assert [n for n, v in slots.items() if v == R2] != old_r2


def test_LC_07_dry_run_plan_operations_follow_the_configured_retention(
        tmp_path: Path, releases: dict[str, Release]) -> None:
    project = _project(tmp_path, releases, R2, R3, retention=3)
    env = ok(update(project, releases[R4], apply=False))
    assert not [p for p in env["planOperations"]["delete"] if p.startswith(BACKUPS_REL)]
    project_default = _project(tmp_path / "d", releases, R2, R3)
    env = ok(update(project_default, releases[R4], apply=False))
    deleted = {p.split("/")[3] for p in env["planOperations"]["delete"] if p.startswith(BACKUPS_REL)}
    assert deleted == {n for n, v in _slots(project_default).items() if v == R1}


def test_slots_to_prune_keeps_newest_per_version() -> None:
    versions: dict[str, str | None] = {"1-aaaaaa-a": "a", "2-bbbbbb-b": "b", "3-cccccc-a": "a", "4-dddddd-x": None}
    assert slots_to_prune(versions, 2) == ["1-aaaaaa-a", "2-bbbbbb-b"]
    assert slots_to_prune(versions, 3) == ["1-aaaaaa-a"]


def test_config_schema_declares_lifecycle_backup_retention() -> None:
    sub = load_schema(2)["properties"]["lifecycle"]
    assert sub["additionalProperties"] is False
    assert {k: sub["properties"]["backupRetention"][k] for k in ("type", "minimum")} == {"type": "integer", "minimum": 1}
    assert DEFAULT_BACKUP_RETENTION == 2
    assert backup_retention({}) == 2 and backup_retention({"lifecycle": {}}) == 2
    assert backup_retention({"lifecycle": {"backupRetention": 3}}) == 3


@pytest.mark.parametrize("bad", [{"backupRetention": 0}, {"backupRetention": "3"}, {"keep": 3}, []])
def test_config_invalid_backup_retention_is_config_invalid(bad: Any) -> None:
    with pytest.raises(UxuiError) as err:
        backup_retention({"lifecycle": bad})
    assert err.value.reason_code == "CONFIG_INVALID"


@pytest.mark.parametrize("to", ["alpha.1", "4.0"])
def test_LC_15_rollback_partial_version_is_invalid_semver(to: str, tmp_path: Path, releases: dict[str, Release]) -> None:
    project = _project(tmp_path, releases, R2)
    proc = rollback(project, to, apply=False)
    env = json.loads(proc.stdout)
    assert (proc.returncode, env["status"], env["reasonCode"]) == (2, "ERROR", "INVALID_SEMVER")


def test_LC_15_valid_semver_without_exact_slot_is_backup_not_found(tmp_path: Path, releases: dict[str, Release]) -> None:
    project = _project(tmp_path, releases, R2)
    refused(rollback(project, "4.0.0-alpha", apply=False), "BACKUP_NOT_FOUND")


def test_LC_15_slot_is_found_by_its_descriptor_not_its_directory_name(
        tmp_path: Path, releases: dict[str, Release]) -> None:
    project = _project(tmp_path, releases, R2)
    (name,) = _slots(project)
    backups = project / BACKUPS_REL
    (backups / name).rename(backups / "1-abcdef-9.9.9")
    ok(rollback(project, R1, apply=False))
    (backups / "1-abcdef-9.9.9").rename(backups / name)
    meta = backups / name / "meta.json"
    doc = json.loads(meta.read_text(encoding="utf-8"))
    meta.write_text(json.dumps({**doc, "version": "9.9.9"}), encoding="utf-8")
    refused(rollback(project, R1, apply=False), "BACKUP_NOT_FOUND")


def test_slot_descriptor_written_by_update_matches_its_schema(tmp_path: Path, releases: dict[str, Release]) -> None:
    project = _project(tmp_path, releases, R2)
    (name,) = _slots(project)
    doc = json.loads((project / BACKUPS_REL / name / "meta.json").read_text(encoding="utf-8"))
    assert doc["schemaVersion"] == BACKUP_SLOT_SCHEMA_VERSION and doc["version"] == R1
    assert backup_slot_errors(doc) == []
    alpha1 = {k: v for k, v in doc.items() if k != "schemaVersion"}
    assert backup_slot_errors(alpha1) == []  # the alpha.1 form stays readable
    assert backup_slot_errors({**doc, "savedAt": 5}) and backup_slot_errors({**doc, "extra": 1})


@pytest.mark.parametrize("apply", [False, True])
def test_slot_with_descriptor_failing_schema_is_backup_integrity_failed(
        apply: bool, tmp_path: Path, releases: dict[str, Release]) -> None:
    project = _project(tmp_path, releases, R2)
    (name,) = _slots(project)
    meta = project / BACKUPS_REL / name / "meta.json"
    doc = json.loads(meta.read_text(encoding="utf-8"))
    meta.write_text(json.dumps({**doc, "schemaVersion": 99}), encoding="utf-8")
    refused(rollback(project, R1, apply=apply), "BACKUP_INTEGRITY_FAILED")
    assert _lock_version(project) == R2
