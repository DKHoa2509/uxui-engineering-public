"""Epic 2 review MEDIUM 3 and MEDIUM 4 (FR-3; AD-5, AD-6; LC-03, Story 2.6b AC3): a damaged Backup slot is never used.

A slot whose `lock.json` or `design.config.json` is missing or not JSON, whose `schemaVersion` 2 Lock fails the Lock
schema, or (alpha.1 slot) whose Lock Pin is not the SHA-256 of its `MANIFEST.json` stops `rollback` (dry-run and
apply) with `BACKUP_INTEGRITY_FAILED`, exit 4, before any write. Commands run through the CLI child; post-fix tests of
LC-03.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from tests.lifecycle_guards.consumer import Release, build_release, init, ok, refused, rollback, tree_state, update

R1, R2 = "4.0.0-alpha.1", "4.0.0-alpha.2"
BACKUPS_REL = ".uxui/transactions/backups"


@pytest.fixture(scope="module")
def releases(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Release]:
    base = tmp_path_factory.mktemp("slot-integrity-releases")
    return {v: build_release(base, v, new_skill=False) for v in (R1, R2)}


def _project_with_slot(tmp_path: Path, releases: dict[str, Release]) -> tuple[Path, Path]:
    project = tmp_path / "consumer"
    project.mkdir()
    ok(init(project, releases[R1]))
    ok(update(project, releases[R2]))
    (slot,) = [d for d in (project / BACKUPS_REL).iterdir() if d.name.endswith(f"-{R1}")]
    return project, slot


def _damage(slot: Path, how: str) -> None:
    lock, config = slot / "lock.json", slot / "design.config.json"
    if how == "lock-missing":
        lock.unlink()
    elif how == "lock-corrupt":
        lock.write_bytes(b"{not json")
    elif how == "lock-not-object":
        lock.write_text("[]", encoding="utf-8")
    elif how == "config-missing":
        config.unlink()
    elif how == "config-corrupt":
        config.write_bytes(b"{not json")
    elif how == "lock-schema":  # v2 Lock with a field of the wrong type: fails `lock.schema.json`
        doc = json.loads(lock.read_text(encoding="utf-8"))
        doc["adapters"] = "claude"
        lock.write_text(json.dumps(doc), encoding="utf-8")


def _as_alpha1_slot(slot: Path, *, pin: str | None) -> None:
    """The slot Lock in the alpha.1 form (no `schemaVersion`, Pin `manifestSha256`)."""
    doc = json.loads((slot / "lock.json").read_text(encoding="utf-8"))
    doc.pop("schemaVersion", None)
    if pin is not None:
        doc["manifestSha256"] = pin
    (slot / "lock.json").write_text(json.dumps(doc), encoding="utf-8")


@pytest.mark.parametrize("how", ["lock-missing", "lock-corrupt", "lock-not-object", "config-missing",
                                 "config-corrupt", "lock-schema"])
@pytest.mark.parametrize("apply", [True, False])
def test_LC_03_damaged_backup_slot_is_backup_integrity_failed(
        how: str, apply: bool, tmp_path: Path, releases: dict[str, Release]) -> None:
    project, slot = _project_with_slot(tmp_path, releases)
    _damage(slot, how)
    before = tree_state(project)

    env = refused(rollback(project, R1, apply=apply), "BACKUP_INTEGRITY_FAILED")

    assert "Backup slot" in env["error"], env
    assert tree_state(project) == before


@pytest.mark.parametrize("apply", [True, False])
def test_LC_03_alpha1_slot_with_wrong_pin_is_backup_integrity_failed(
        apply: bool, tmp_path: Path, releases: dict[str, Release]) -> None:
    project, slot = _project_with_slot(tmp_path, releases)
    _as_alpha1_slot(slot, pin="0" * 64)
    before = tree_state(project)

    env = refused(rollback(project, R1, apply=apply), "BACKUP_INTEGRITY_FAILED")

    assert "Backup slot" in env["error"], env
    assert tree_state(project) == before


def test_LC_03_alpha1_slot_with_its_pin_is_used(tmp_path: Path, releases: dict[str, Release]) -> None:
    project, slot = _project_with_slot(tmp_path, releases)
    _as_alpha1_slot(slot, pin=None)
    env = ok(rollback(project, R1))
    assert env["transaction"]["state"] == "COMMITTED", env
