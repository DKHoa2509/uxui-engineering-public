"""Concurrent `update --apply` never ends in `INTERNAL_ERROR` because a Backup slot changed under its snapshot.

Root cause (flake of `test_lifecycle_concurrent_updates.py`): `update` writes and prunes Backup slots under the
project lock but before its Journal opens and before the Lock changes, so the plan of a second `update`, taken
without the lock, could list a slot file (the `.lock.json.<hex>.tmp` of the slot Lock, or a file of the slot being
pruned) and fail reading it, while `writer_marker` saw no other Transaction: `FileNotFoundError` → `INTERNAL_ERROR`.
Fixed in `backup.py`: a slot is built in the Transaction directory and renamed into `backups/` only when complete
(Story 2.9: after the Lock is written, `publish_slot`),
and a pruned slot is renamed out of `backups/` before it is deleted; `fingerprint.writer_marker` also records the
`backups/` directory, so a slot published or pruned during the plan sends the command to decide under the lock.

Deterministic fault injection, in-process: writer A (`update_project`) and reader B (`uxui_cli.main.main`) are
interleaved at the exact read that used to fail. B then reaches the lock A holds: `CONCURRENT_LOCK`.
"""
from __future__ import annotations

import contextlib
import importlib
import io
import json
import os
import threading
from pathlib import Path
from typing import Any, Callable

import pytest

from tests.lifecycle_guards.consumer import Release, build_release, init, ok, update
from uxui_cli.lifecycle import update_project
from uxui_cli.main import main
from tests.frameworkdata.trust import trusting

R1, R2, R3, R4 = "4.0.0-alpha.1", "4.0.0-alpha.2", "4.0.0-alpha.3", "4.0.0-alpha.4"
LOCK_REL = ".uxui/lock.json"
BACKUPS_REL = ".uxui/transactions/backups"
# Reader B must not wait the alpha.1 5 s for the lock writer A holds during the injection.
SHORT_LOCK_TIMEOUT_SEC = 0.2
# Patch targets inside the package (named, not imported: outside code reaches lifecycle only through its barrel).
LOCK_TIMEOUT_TARGET = "uxui_cli.lifecycle.lock.LOCK_TIMEOUT_SEC"
# Story 2.9: slots are published and pruned inside the commit, after the Lock (`journal.publish_slot`).
PUBLISH_MODULE = "uxui_cli.lifecycle.journal"
# Upper bound for one step of writer A's thread (fixture safety net; a step takes milliseconds).
THREAD_STEP_TIMEOUT_SEC = 60.0


@pytest.fixture(scope="module")
def releases(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Release]:
    base = tmp_path_factory.mktemp("backup-race-releases")
    return {v: build_release(base, v, new_skill=False) for v in (R1, R2, R3, R4)}


def _argv(project: Path, rel: Release) -> list[str]:
    return ["update", "--project", str(project), "--to", rel.version, "--artifact", str(rel.zip_path),
            "--sha256", rel.sha256, "--apply", "--json"]


def _run_main(argv: list[str]) -> tuple[int, dict[str, Any]]:
    out = io.StringIO()
    artifact = [Path(argv[i + 1]) for i, a in enumerate(argv) if a == "--artifact"]  # Story 2.10b: trusted
    with contextlib.redirect_stdout(out):
        code = main(argv, trust_catalog=trusting(*artifact))
    return code, json.loads(out.getvalue())


def _update_a(project: Path, rel: Release) -> dict[str, Any]:
    return update_project(project, artifact_zip=rel.zip_path, trust_catalog=trusting(rel.zip_path), artifact_sha256=rel.sha256,
                          target_version=rel.version, apply=True)


def _assert_reader_reached_the_lock(result: tuple[int, dict[str, Any]] | None) -> None:
    assert result is not None, "fixture: reader B never ran"
    code, env = result
    assert env.get("reasonCode") != "INTERNAL_ERROR", env
    assert (code, env.get("reasonCode")) == (4, "CONCURRENT_LOCK"), env


def test_slot_lock_temp_file_renamed_during_concurrent_plan_is_not_internal_error(
        tmp_path: Path, releases: dict[str, Release], monkeypatch: pytest.MonkeyPatch) -> None:
    project = tmp_path / "consumer"
    project.mkdir()
    ok(init(project, releases[R1]))
    monkeypatch.setattr(LOCK_TIMEOUT_TARGET, SHORT_LOCK_TIMEOUT_SEC)
    real_replace, real_read_bytes = os.replace, Path.read_bytes
    pending: dict[str, Path] = {}
    reader: dict[str, tuple[int, dict[str, Any]]] = {}

    def replace(src: Any, dst: Any) -> None:
        s, d = Path(src), Path(dst)
        is_slot_lock = s.name.startswith(".lock.json.") and d.name == "lock.json" and d != project / LOCK_REL
        if is_slot_lock and "B" not in reader:
            # A has written the slot Lock's temp file and is about to rename it: B plans now.
            pending.update(src=s, dst=d)
            reader["B"] = _run_main(_argv(project, releases[R3]))
            if pending:
                pending.clear()
                real_replace(s, d)
            return
        real_replace(src, dst)

    def read_bytes(self: Path) -> bytes:
        if pending and self == pending["src"]:
            # B listed the temp file; A's rename lands between B's listing and B's read.
            src, dst = pending["src"], pending["dst"]
            pending.clear()
            real_replace(src, dst)
        return real_read_bytes(self)

    monkeypatch.setattr(os, "replace", replace)
    monkeypatch.setattr(Path, "read_bytes", read_bytes)
    env_a = _update_a(project, releases[R2])
    monkeypatch.undo()

    _assert_reader_reached_the_lock(reader.get("B"))
    assert env_a["transaction"]["state"] == "COMMITTED"
    st = ok(update(project, releases[R3]))
    assert st["transaction"]["state"] == "COMMITTED"


def _wait(event: threading.Event) -> None:
    assert event.wait(THREAD_STEP_TIMEOUT_SEC), "fixture: writer A thread stalled"


def test_slot_pruned_during_concurrent_plan_is_not_internal_error(
        tmp_path: Path, releases: dict[str, Release], monkeypatch: pytest.MonkeyPatch) -> None:
    project = tmp_path / "consumer"
    project.mkdir()
    ok(init(project, releases[R1]))
    ok(update(project, releases[R2]))
    ok(update(project, releases[R3]))  # two slots now (alpha.1, alpha.2): A's update prunes the alpha.1 slot
    oldest = sorted(p for p in (project / BACKUPS_REL).iterdir() if p.name.endswith(f"-{R1}"))[0]
    monkeypatch.setattr(LOCK_TIMEOUT_TARGET, SHORT_LOCK_TIMEOUT_SEC)
    entered, go, backup_done, reader_done = (threading.Event() for _ in range(4))
    publisher = importlib.import_module(PUBLISH_MODULE)
    real_publish: Callable[..., None] = publisher.publish_slot
    real_read_bytes = Path.read_bytes
    main_thread = threading.get_ident()
    a_result: dict[str, Any] = {}

    def publish(*args: Any, **kwargs: Any) -> None:
        # A holds the lock and has written its Lock; its slot is not yet published, the oldest not yet pruned.
        entered.set()
        _wait(go)
        try:
            real_publish(*args, **kwargs)
        finally:
            backup_done.set()
        _wait(reader_done)

    def read_bytes(self: Path) -> bytes:
        if threading.get_ident() == main_thread and not go.is_set() and oldest in self.parents:
            go.set()  # B listed the oldest slot; A writes its slot and prunes the oldest before B reads
            _wait(backup_done)
        return real_read_bytes(self)

    def run_a() -> None:
        try:
            a_result["env"] = _update_a(project, releases[R4])
        except BaseException as exc:  # reported by the main thread below
            a_result["error"] = exc

    monkeypatch.setattr(publisher, "publish_slot", publish)
    writer = threading.Thread(target=run_a)
    writer.start()
    try:
        _wait(entered)
        monkeypatch.setattr(Path, "read_bytes", read_bytes)
        result = _run_main(_argv(project, releases[R4]))
    finally:
        go.set()
        reader_done.set()
        writer.join(THREAD_STEP_TIMEOUT_SEC)
        monkeypatch.undo()

    assert "error" not in a_result, a_result.get("error")
    _assert_reader_reached_the_lock(result)
    assert a_result["env"]["transaction"]["state"] == "COMMITTED"
    assert not oldest.exists()
