"""Audit item 16 (AD-6, AD-8): files in `vendor/rulebook/` the Framework did not put there are never lost.

Every command that replaces or removes the Runtime directory (`init`, `install`, `update`, `rollback`, `uninstall`)
stops with `UNMANAGED_COLLISION`, names the files and writes nothing. Recovery and `repair` cannot stop there (the
repo is in the middle of a Transaction): they move such files to `.uxui/transactions/kept-<txId>/` and name them in
`runtimeFilesKept`. Without a Lock only an intact Framework distribution may be replaced; with one, a damaged
Runtime can still be reinstalled.
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from typing import Callable

import pytest

from tests.frameworkdata.trust import trusting
from tests.ledger.cli import run_cli
from tests.lifecycle_guards.consumer import (
    Release,
    build_release,
    init,
    install,
    ok,
    refused,
    rollback,
    tree_state,
    uninstall,
    update,
)
from uxui_cli.lifecycle import update_project
from uxui_cli.lifecycle.inspect import ACTIVE_TX_REL, VENDOR_REL

R1, R2 = "4.0.0-alpha.1", "4.0.0-alpha.2"
MINE = f"{VENDOR_REL}/notes/ours.md"
MINE_BYTES = b"# Written by our team\n"
Run = Callable[[Path, dict[str, Release]], subprocess.CompletedProcess[str]]


@pytest.fixture(scope="module")
def releases(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Release]:
    base = tmp_path_factory.mktemp("foreign-runtime-releases")
    return {R1: build_release(base, R1, new_skill=False), R2: build_release(base, R2, new_skill=True)}


def _add(project: Path, rel: str = MINE) -> Path:
    path = project / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(MINE_BYTES)
    return path


def _project(tmp_path: Path) -> Path:
    project = tmp_path / "project"
    project.mkdir()
    return project


def _installed(tmp_path: Path, releases: dict[str, Release], *, upto: str = R1) -> Path:
    project = _project(tmp_path)
    ok(init(project, releases[R1]))
    if upto == R2:
        ok(update(project, releases[R2]))
    return project


def _forget_framework(project: Path) -> None:
    """Only the Runtime directory is left: no Lock, no Projection, no Managed block."""
    for rel in (".uxui", ".claude"):
        shutil.rmtree(project / rel)
    (project / "CLAUDE.md").unlink()


def _assert_refused(project: Path, run: Callable[[], subprocess.CompletedProcess[str]], *paths: str) -> None:
    before = tree_state(project)
    env = refused(run(), "UNMANAGED_COLLISION")
    assert env["paths"] == list(paths) and paths[0] in env["error"]
    assert tree_state(project) == before, "a refused command wrote something"


# --- no Lock ----------------------------------------------------------------------------------------------

@pytest.mark.parametrize("run", [init, install, lambda p, r: init(p, r, apply=False)],
                         ids=["init", "install", "init-dry-run"])
def test_without_a_lock_a_directory_of_the_user_is_refused(
        tmp_path: Path, releases: dict[str, Release],
        run: Callable[[Path, Release], subprocess.CompletedProcess[str]]) -> None:
    project = _project(tmp_path)
    _add(project)
    _add(project, f"{VENDOR_REL}/MANIFEST.json")
    _assert_refused(project, lambda: run(project, releases[R1]), f"{VENDOR_REL}/MANIFEST.json", MINE)


def test_without_a_lock_a_file_at_the_runtime_path_is_refused(tmp_path: Path, releases: dict[str, Release]) -> None:
    project = _project(tmp_path)
    _add(project, VENDOR_REL)
    _assert_refused(project, lambda: init(project, releases[R1]), VENDOR_REL)


def test_without_a_lock_an_intact_distribution_is_replaced(tmp_path: Path, releases: dict[str, Release]) -> None:
    """Control: `.uxui/` lost, or an older layout without a Lock."""
    project = _installed(tmp_path, releases)
    _forget_framework(project)
    assert ok(init(project, releases[R2]))["runtimeVersion"] == R2


def test_without_a_lock_a_changed_distribution_file_is_refused(tmp_path: Path, releases: dict[str, Release]) -> None:
    project = _installed(tmp_path, releases)
    _forget_framework(project)
    rel = f"{VENDOR_REL}/skills/uxui-fixture/SKILL.md"
    _add(project, rel)
    _assert_refused(project, lambda: init(project, releases[R2]), rel)


# --- with a Lock ------------------------------------------------------------------------------------------

WITH_LOCK: dict[str, Run] = {
    "init": lambda p, r: init(p, r[R2]),
    "update": lambda p, r: update(p, r[R2]),
    "update-dry-run": lambda p, r: update(p, r[R2], apply=False),
    "rollback": lambda p, r: rollback(p, R1),
    "uninstall": lambda p, r: uninstall(p),
}


@pytest.mark.parametrize("name", WITH_LOCK)
def test_with_a_lock_an_added_file_is_refused_until_it_is_moved(
        tmp_path: Path, releases: dict[str, Release], name: str) -> None:
    project = _installed(tmp_path, releases, upto=R2 if name == "rollback" else R1)
    mine = _add(project)
    _assert_refused(project, lambda: WITH_LOCK[name](project, releases), MINE)
    shutil.move(str(mine), str(project / "ours.md"))
    mine.parent.rmdir()
    ok(WITH_LOCK[name](project, releases))


def test_with_a_lock_a_symlink_in_the_runtime_is_refused(tmp_path: Path, releases: dict[str, Release]) -> None:
    project = _installed(tmp_path, releases)
    (project / "docs").mkdir()
    try:
        (project / VENDOR_REL / "docs-link").symlink_to(project / "docs", target_is_directory=True)
    except OSError:
        pytest.skip("symlinks not available")
    env = refused(update(project, releases[R2]), "UNMANAGED_COLLISION")
    assert env["paths"] == [f"{VENDOR_REL}/docs-link"] and (project / VENDOR_REL / "docs-link").is_symlink()


@pytest.mark.parametrize("damage", ["changed", "missing", "no-descriptor"])
def test_with_a_lock_a_damaged_runtime_is_still_reinstalled(
        tmp_path: Path, releases: dict[str, Release], damage: str) -> None:
    """Control: `update` is the documented way out of `PIN_MISMATCH`."""
    project = _installed(tmp_path, releases)
    skill = project / VENDOR_REL / "skills/uxui-fixture/SKILL.md"
    if damage == "changed":
        skill.write_bytes(b"cut")
    else:
        (skill if damage == "missing" else project / VENDOR_REL / "MANIFEST.json").unlink()
    ok(update(project, releases[R2]))


def test_with_a_lock_and_no_descriptor_only_the_added_file_is_named(
        tmp_path: Path, releases: dict[str, Release]) -> None:
    project = _installed(tmp_path, releases)
    (project / VENDOR_REL / "MANIFEST.json").unlink()
    _add(project)
    _assert_refused(project, lambda: update(project, releases[R2]), MINE)


@pytest.mark.parametrize("damage", ["missing", "unreadable"])
def test_uninstall_without_a_usable_descriptor_knows_the_files_of_the_cli_payload(tmp_path: Path, damage: str) -> None:
    project = _project(tmp_path)
    ok(run_cli("init", "--project", project, "--agents", "claude", "--apply", "--json"))
    descriptor = project / VENDOR_REL / "MANIFEST.json"
    descriptor.write_bytes(b"{") if damage == "unreadable" else descriptor.unlink()
    mine = _add(project)
    _assert_refused(project, lambda: uninstall(project), MINE)
    mine.unlink()
    mine.parent.rmdir()
    ok(uninstall(project))
    assert not (project / VENDOR_REL).exists()


def test_uninstall_says_when_it_cannot_tell_whose_the_files_are(tmp_path: Path, releases: dict[str, Release]) -> None:
    """No descriptor and a Runtime other than the CLI's: the files are not called foreign, and the way out works."""
    project = _installed(tmp_path, releases)
    (project / VENDOR_REL / "MANIFEST.json").write_bytes(b"{")
    env = refused(uninstall(project), "UNMANAGED_COLLISION")
    assert "MANIFEST.json is missing or unreadable" in env["error"] and "uxui update" in env["error"]
    ok(update(project, releases[R2]))
    ok(uninstall(project))


def test_files_the_system_makes_do_not_block_an_update(tmp_path: Path, releases: dict[str, Release]) -> None:
    """Control: Finder and Python byproducts carry nothing of the user."""
    project = _installed(tmp_path, releases)
    _add(project, f"{VENDOR_REL}/.DS_Store")
    _add(project, f"{VENDOR_REL}/tools/__pycache__/verify.cpython-312.pyc")
    ok(update(project, releases[R2]))


# --- recovery and repair ----------------------------------------------------------------------------------

def _crash_update(project: Path, rel: Release, stage: str) -> None:
    with pytest.raises(RuntimeError, match="Injected crash"):
        update_project(project, artifact_zip=rel.zip_path, trust_catalog=trusting(rel.zip_path),
                       artifact_sha256=rel.sha256, target_version=rel.version, apply=True, inject_crash_stage=stage)


def _assert_kept(project: Path, report: dict[str, object]) -> None:
    kept = report["runtimeFilesKept"]
    assert isinstance(kept, dict) and list(kept) == [MINE], report
    assert (project / kept[MINE]).read_bytes() == MINE_BYTES


def test_recovery_keeps_a_file_added_to_the_new_runtime(tmp_path: Path, releases: dict[str, Release]) -> None:
    project = _installed(tmp_path, releases)
    _crash_update(project, releases[R2], "FILES_WRITTEN")
    _add(project)
    _assert_kept(project, ok(update(project, releases[R2]))["recovery"])


def test_recovery_keeps_a_file_in_the_runtime_an_older_cli_moved_away(
        tmp_path: Path, releases: dict[str, Release]) -> None:
    """The extra file breaks the Pin, so that Runtime is not trusted and is removed; the user's file is not."""
    project = _installed(tmp_path, releases)
    _crash_update(project, releases[R2], "FILES_WRITTEN")
    moved = next((project / ".uxui/transactions").glob("runtime-pre-*"))
    (moved / "notes").mkdir()
    (moved / "notes/ours.md").write_bytes(MINE_BYTES)
    env = update(project, releases[R2])
    kept = [p for p in (project / ".uxui/transactions").rglob("ours.md")]
    assert [p.read_bytes() for p in kept] == [MINE_BYTES], env.stdout
    assert MINE in env.stdout


def test_recovery_without_added_files_reports_none(tmp_path: Path, releases: dict[str, Release]) -> None:
    project = _installed(tmp_path, releases)
    _crash_update(project, releases[R2], "FILES_WRITTEN")
    assert "runtimeFilesKept" not in ok(update(project, releases[R2]))["recovery"]


def test_repair_keeps_a_file_added_to_the_runtime_it_replaces(tmp_path: Path, releases: dict[str, Release]) -> None:
    project = _installed(tmp_path, releases)
    _crash_update(project, releases[R2], "FILES_WRITTEN")
    journal = project / ACTIVE_TX_REL
    journal.write_bytes(journal.read_bytes()[:40])
    _add(project)
    _assert_kept(project, ok(run_cli("repair", "--project", project, "--apply", "--json"))["repair"])
