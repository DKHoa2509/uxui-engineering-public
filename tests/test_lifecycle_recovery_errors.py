"""Epic 2 review LOW 1 and LOW 2/3 (FR-5, FR-6; AD-7; LC-05, LC-07): recovery reads what it trusts and reports
every error it meets.

- LOW 1: forward recovery publishes the Backup slot with the retention of the config on disk
  (`lifecycle.backupRetention`), never the number the Journal carries (anyone writing `.uxui/transactions/` sets it).
- LOW 2: an OSError while publishing the slot after the Lock ends with `INCOMPLETE_TRANSACTION` and `recoveryErrors`,
  the Journal kept (the next run finishes the job), never `INTERNAL_ERROR`.
- LOW 3: an error removing a created directory, or a `runtime-pre-` that is a symlink, is collected into
  `recoveryErrors` (`INCOMPLETE_TRANSACTION`) instead of escaping as an uncollected exception; nothing outside the
  project is touched.
Post-fix tests (in process: they patch the commit and recovery).
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

import pytest

from tests.frameworkdata.trust import trusting
from tests.lifecycle_guards.consumer import Release, build_release, init, ok, update
from uxui_cli.kernel import UxuiError
from uxui_cli.lifecycle import recover_incomplete_transaction, repair_project, update_project

R1, R2, R3, R4 = (f"4.0.0-alpha.{n}" for n in range(1, 5))
TX_REL = ".uxui/transactions"
BACKUPS_REL = f"{TX_REL}/backups"
JOURNAL_REL = f"{TX_REL}/active.json"
CONFIG_REL = "design.config.json"
# Patch targets inside the package (named, not imported: outside code reaches lifecycle only through its barrel).
RECOVERY_MODULE = "uxui_cli.lifecycle.recovery"


@pytest.fixture(scope="module")
def releases(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Release]:
    base = tmp_path_factory.mktemp("recovery-error-releases")
    return {v: build_release(base, v, new_skill=False) for v in (R1, R2, R3, R4)}


def _project(tmp_path: Path, releases: dict[str, Release], *versions: str) -> Path:
    project = tmp_path / "consumer"
    project.mkdir()
    ok(init(project, releases[R1]))
    for v in versions:
        ok(update(project, releases[v]))
    return project


def _crash(project: Path, rel: Release, stage: str) -> dict[str, Any]:
    with pytest.raises(RuntimeError, match="Injected crash"):
        update_project(project, artifact_zip=rel.zip_path, artifact_sha256=rel.sha256, target_version=rel.version,
                       apply=True, trust_catalog=trusting(rel.zip_path), inject_crash_stage=stage)
    journal: dict[str, Any] = json.loads((project / JOURNAL_REL).read_text(encoding="utf-8"))
    return journal


def _slot_versions(project: Path) -> list[str]:
    return sorted(json.loads((d / "meta.json").read_text(encoding="utf-8"))["version"]
                  for d in (project / BACKUPS_REL).iterdir())


def test_LC_07_forward_recovery_prunes_with_the_config_retention_not_the_journal(
        tmp_path: Path, releases: dict[str, Release]) -> None:
    project = _project(tmp_path, releases, R2, R3)
    journal = _crash(project, releases[R4], "LOCK_WRITTEN")
    journal["backupSlot"]["retention"] = 1  # a planted number: would prune every older slot
    (project / JOURNAL_REL).write_text(json.dumps(journal), encoding="utf-8")

    repair_project(project, apply=True)

    assert _slot_versions(project) == [R2, R3]  # config default retention 2


def test_LC_05_publish_error_after_the_lock_is_incomplete_transaction_and_keeps_the_journal(
        tmp_path: Path, releases: dict[str, Release], monkeypatch: pytest.MonkeyPatch) -> None:
    project = _project(tmp_path, releases, R2)
    _crash(project, releases[R3], "LOCK_WRITTEN")

    def broken(root: Path, name: str, retention: int) -> None:
        raise PermissionError(13, "Permission denied", name)

    with monkeypatch.context() as m:
        m.setattr(f"{RECOVERY_MODULE}.publish_slot", broken)
        with pytest.raises(UxuiError) as err:
            recover_incomplete_transaction(project)
    assert err.value.reason_code == "INCOMPLETE_TRANSACTION", err.value
    assert err.value.fields["recoveryErrors"] and (project / JOURNAL_REL).is_file()

    report = recover_incomplete_transaction(project)  # the cause is gone: the next run finishes the job
    assert report is not None and report["direction"] == "forward" and not (project / JOURNAL_REL).exists()
    assert _slot_versions(project) == [R1, R2]


def test_LC_05_created_directory_error_is_collected(
        tmp_path: Path, releases: dict[str, Release], monkeypatch: pytest.MonkeyPatch) -> None:
    project = _project(tmp_path, releases)
    journal = _crash(project, releases[R2], "FILES_WRITTEN")
    created = [*journal["createdDirectories"], ".claude/skills/made-by-tx"]  # an empty directory in the zone
    journal["createdDirectories"] = created
    (project / JOURNAL_REL).write_text(json.dumps(journal), encoding="utf-8")
    for rel in created:
        (project / rel).mkdir(parents=True, exist_ok=True)

    def broken(self: Path) -> None:
        raise PermissionError(13, "Permission denied", str(self))

    with monkeypatch.context() as m:
        m.setattr(Path, "rmdir", broken)
        with pytest.raises(UxuiError) as err:
            recover_incomplete_transaction(project)
    assert err.value.reason_code == "INCOMPLETE_TRANSACTION", err.value
    assert {e["path"] for e in err.value.fields["recoveryErrors"]} >= set(created)
    assert (project / JOURNAL_REL).is_file()


def test_LC_05_symlinked_runtime_pre_is_collected_and_nothing_outside_is_touched(
        tmp_path: Path, releases: dict[str, Release]) -> None:
    project = _project(tmp_path, releases)
    journal = _crash(project, releases[R2], "FILES_WRITTEN")
    outside = tmp_path / "outside-runtime"
    outside.mkdir()
    (outside / "keep.txt").write_bytes(b"not the project's\n")
    pre = project / TX_REL / f"runtime-pre-{journal['txId']}"
    shutil.rmtree(pre)  # the old Runtime the update moved away, replaced by a symlink out of the project
    pre.symlink_to(outside, target_is_directory=True)

    with pytest.raises(UxuiError) as err:
        recover_incomplete_transaction(project)

    assert err.value.reason_code == "INCOMPLETE_TRANSACTION", err.value
    assert any("SYMLINK_FORBIDDEN" in e["error"] or "symlink" in e["error"].lower()
               for e in err.value.fields["recoveryErrors"]), err.value.fields
    assert sorted(p.name for p in outside.iterdir()) == ["keep.txt"]
    assert (outside / "keep.txt").read_bytes() == b"not the project's\n"


JOURNAL_MODULE = "uxui_cli.lifecycle.journal"


def _update_in_process(project: Path, rel: Release) -> dict[str, Any]:
    return update_project(project, artifact_zip=rel.zip_path, artifact_sha256=rel.sha256, target_version=rel.version,
                          apply=True, trust_catalog=trusting(rel.zip_path))


def test_LC_05_publish_error_in_the_commit_is_finished_by_forward_recovery(
        tmp_path: Path, releases: dict[str, Release], monkeypatch: pytest.MonkeyPatch) -> None:
    """The slot publish of the commit itself fails once: the Lock is written, so forward recovery finishes the
    commit and the command reports it committed (no INTERNAL_ERROR)."""
    project = _project(tmp_path, releases, R2)

    def broken(root: Path, name: str, retention: int) -> None:
        raise PermissionError(13, "Permission denied", name)

    with monkeypatch.context() as m:
        m.setattr(f"{JOURNAL_MODULE}.publish_slot", broken)
        env = _update_in_process(project, releases[R3])

    assert env["transaction"]["state"] == "COMMITTED", env
    assert not (project / JOURNAL_REL).exists() and _slot_versions(project) == [R1, R2]


def test_LC_05_publish_error_in_commit_and_recovery_is_incomplete_transaction(
        tmp_path: Path, releases: dict[str, Release], monkeypatch: pytest.MonkeyPatch) -> None:
    project = _project(tmp_path, releases, R2)

    def broken(root: Path, name: str, retention: int) -> None:
        raise PermissionError(13, "Permission denied", name)

    with monkeypatch.context() as m:
        m.setattr(f"{JOURNAL_MODULE}.publish_slot", broken)
        m.setattr(f"{RECOVERY_MODULE}.publish_slot", broken)
        with pytest.raises(UxuiError) as err:
            _update_in_process(project, releases[R3])
    assert err.value.reason_code == "INCOMPLETE_TRANSACTION" and err.value.fields["recoveryErrors"], err.value
    assert (project / JOURNAL_REL).is_file()
    assert recover_incomplete_transaction(project) is not None and _slot_versions(project) == [R1, R2]
