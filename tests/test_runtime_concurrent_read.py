"""Story 3.8 (FR-10; AD-4, AD-21, NFR-3): verify reads the Runtime consistently while a writer replaces it.

`uxui verify --json` runs in this process (`tests.runtime_trust.concurrent`) so that the test can act between the
moment `frameworkdata.open_runtime` loaded and checked the Runtime bytes and the moment it reads the Lock again.
The writer replaces the Runtime tree, the Lock and the config as `uxui update` does (two `two_releases` installs).
"""
from __future__ import annotations

from pathlib import Path

import pytest

from tests.runtime_trust.concurrent import (
    LockReadHook,
    RuntimeState,
    overwrite_runtime_files,
    trusted_catalog,
    tree_digest,
    verify_in_process,
    without_run_identity,
)
from tests.runtime_trust.project import FND_001, add_raw_color, init_local, install_release, sample_repo

NOT_RUN_EXIT = 3
# AD-21: a read loads the Lock, checks the bytes, re-reads the Lock; one retry does the same once more.
LOCK_READS_WITH_ONE_RETRY = 4
LOCK_READS_WITHOUT_RETRY = 2
# The Lock read right after the Runtime bytes were loaded and checked (the first re-read of AD-21).
FIRST_RE_READ = 2
# Bytes a writer puts in every Runtime file once the digest was checked: no Check could parse them.
GARBAGE = b"\x00 written after the digest check \x00"


def _two_runtimes(tmp_path: Path, two_releases: dict) -> tuple[Path, RuntimeState, RuntimeState]:
    """A project on r1 and saved states of r1 and r2 (the Runtime, Lock and config `uxui update` would write)."""
    r1, r2 = two_releases["r1"], two_releases["r2"]
    project, other = sample_repo(tmp_path, "project"), sample_repo(tmp_path, "other")
    install_release(project, r1)
    install_release(other, r2)
    add_raw_color(project)
    add_raw_color(other)
    old = RuntimeState.save(project, tmp_path / "state-r1")
    new = RuntimeState.save(other, tmp_path / "state-r2")
    assert old.lock()["runtimeDigest"] != new.lock()["runtimeDigest"]
    return project, old, new


def test_story_3_8_lock_replaced_once_between_load_and_re_read_retries_and_reports_the_new_lock(
        tmp_path: Path, two_releases: dict, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    project, _old, new = _two_runtimes(tmp_path, two_releases)
    catalog = trusted_catalog(two_releases["r1"]["consumerZip"], two_releases["r2"]["consumerZip"])

    def writer(read: int) -> None:
        if read == FIRST_RE_READ:  # exactly once: after r1's bytes were loaded and checked
            new.put(project)

    hook = LockReadHook(monkeypatch, project, writer)
    code, env = verify_in_process(project, capsys, catalog=catalog)
    monkeypatch.undo()
    assert hook.reads == LOCK_READS_WITH_ONE_RETRY, hook.reads
    assert env["status"] == "FAIL" and code == 1, env
    assert env["runtimeVersion"] == two_releases["r2"]["version"], env
    assert env["lockManifestSha256"] == new.lock()["manifestSha256"], env
    assert any(i.get("ruleId") == FND_001 for i in env["issues"]), env


def test_story_3_8_lock_replaced_at_every_read_is_not_run_after_one_retry(
        tmp_path: Path, two_releases: dict, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    project, old, new = _two_runtimes(tmp_path, two_releases)
    catalog = trusted_catalog(two_releases["r1"]["consumerZip"], two_releases["r2"]["consumerZip"])

    def writer(read: int) -> None:  # every read sees another Pin than the read before it
        (new if read % 2 else old).put(project)

    hook = LockReadHook(monkeypatch, project, writer)
    code, env = verify_in_process(project, capsys, catalog=catalog)
    monkeypatch.undo()
    assert hook.reads == LOCK_READS_WITH_ONE_RETRY, hook.reads
    assert (code, env["exitCode"], env["status"], env["reasonCode"]) == (
        NOT_RUN_EXIT, NOT_RUN_EXIT, "NOT_RUN", "RUNTIME_CHANGED_DURING_READ"), env
    assert env["runtimeTrust"] is None and not env.get("issues"), env


def test_story_3_8_checks_use_loaded_bytes_after_the_runtime_files_are_replaced(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    project = sample_repo(tmp_path, "project")
    init_local(project)
    add_raw_color(project)
    before = tree_digest(project)
    code, clean = verify_in_process(project, capsys)
    assert tree_digest(project) == before, "a read-only run wrote into the Consumer repo (NFR-3)"
    assert clean["status"] == "FAIL" and any(i.get("ruleId") == FND_001 for i in clean["issues"]), clean

    replaced: list[str] = []

    def writer(read: int) -> None:
        if read == FIRST_RE_READ:  # the digest was checked on the loaded bytes; the Lock itself stays
            assert overwrite_runtime_files(project, GARBAGE) > 0
            replaced.append(tree_digest(project))

    hook = LockReadHook(monkeypatch, project, writer)
    tampered_code, tampered = verify_in_process(project, capsys)
    monkeypatch.undo()
    assert hook.reads == LOCK_READS_WITHOUT_RETRY and replaced, hook.reads
    # Every Check read the bytes loaded before the writer: the same Envelope as the clean run.
    assert (tampered_code, without_run_identity(tampered)) == (code, without_run_identity(clean))
    assert tree_digest(project) == replaced[0], "a read-only run wrote into the Consumer repo (NFR-3)"
