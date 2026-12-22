"""Audit item 14 (AD-7, AD-8): a process killed in the middle of a write never costs the user a file.

Every project file is replaced in one step (temporary file beside it, fsync, `os.replace`), when a Transaction
commits and when recovery puts a preimage back. Temporary files of a killed process go at the next recovery. A
preimage recovery does not put back (`kept`: the file on disk holds other content) is moved to
`.uxui/transactions/kept-<txId>/` and named in the Envelope, never deleted.
"""
from __future__ import annotations

import json
import os
import shutil
import stat
from pathlib import Path

import pytest

from tests.frameworkdata.trust import trusting
from tests.ledger.cli import run_cli
from tests.lifecycle_guards.consumer import (
    HOSTS,
    INSTRUCTION_REL,
    NEW_SKILL_REL,
    TX_DIR_REL,
    Release,
    build_release,
    envelope,
    init,
    ok,
    outside_transactions,
    refused,
    tree_state,
    update,
)
from tests.lifecycle_guards.killed_writer import TORN_BYTES, run_cli_killed_writing
from uxui_cli.lifecycle import update_project
from uxui_cli.lifecycle.inspect import ACTIVE_TX_REL

R1, R2 = "4.0.0-alpha.1", "4.0.0-alpha.2"
USER_TEXT = b"# Team rules\n\nNever lose this paragraph.\n"
LEGACY_TX_ID = "0123456789ab"
needs_unprivileged = pytest.mark.skipif(hasattr(os, "geteuid") and os.geteuid() == 0, reason="root ignores 0444")


@pytest.fixture(scope="module")
def releases(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Release]:
    base = tmp_path_factory.mktemp("atomic-write-releases")
    return {R1: build_release(base, R1, new_skill=False), R2: build_release(base, R2, new_skill=True)}


def _repo(tmp_path: Path) -> Path:
    project = tmp_path / "project"
    project.mkdir()
    (project / INSTRUCTION_REL).write_bytes(USER_TEXT)
    return project


def _installed(tmp_path: Path, releases: dict[str, Release]) -> Path:
    project = _repo(tmp_path)
    ok(init(project, releases[R1]))
    return project


def _init_args(project: Path, rel: Release) -> list[object]:
    return ["init", "--project", project, "--agents", HOSTS, "--artifact", rel.zip_path, "--sha256", rel.sha256,
            "--apply", "--json"]


def _update_args(project: Path, rel: Release) -> list[object]:
    return ["update", "--project", project, "--to", rel.version, "--artifact", rel.zip_path, "--sha256", rel.sha256,
            "--apply", "--json"]


def _crash_update(project: Path, rel: Release, stage: str) -> None:
    with pytest.raises(RuntimeError, match="Injected crash"):
        update_project(project, artifact_zip=rel.zip_path, trust_catalog=trusting(rel.zip_path),
                       artifact_sha256=rel.sha256, target_version=rel.version, apply=True, inject_crash_stage=stage)


def _temp_files(project: Path) -> list[str]:
    return sorted(p.relative_to(project).as_posix() for p in project.rglob(".*tmp") if p.is_file())


def _torn(project: Path) -> bytes:
    """Cut `CLAUDE.md` after a few bytes: what a CLI that wrote in place left when killed. Returns the old bytes."""
    path = project / INSTRUCTION_REL
    before = path.read_bytes()
    path.write_bytes(before[:TORN_BYTES])
    return before


# --- commit -----------------------------------------------------------------------------------------------

def test_init_killed_while_writing_an_instruction_file_keeps_the_user_text(
        tmp_path: Path, releases: dict[str, Release]) -> None:
    project = _repo(tmp_path)
    run_cli_killed_writing(INSTRUCTION_REL, project, tmp_path / "hook", *_init_args(project, releases[R1]))
    assert (project / INSTRUCTION_REL).read_bytes() == USER_TEXT, "the file on disk was cut by the killed process"

    env = ok(init(project, releases[R1]))
    assert env["recovery"]["direction"] == "backward"
    assert USER_TEXT.strip() in (project / INSTRUCTION_REL).read_bytes()
    assert _temp_files(project) == []


@pytest.mark.parametrize("name", ["SKILL.md", "design.config.json", "managed-files.json", "lock.json"])
def test_leftovers_of_a_process_killed_writing_any_file_are_gone_after_the_next_run(
        tmp_path: Path, releases: dict[str, Release], name: str) -> None:
    project = _repo(tmp_path)
    run_cli_killed_writing(name, project, tmp_path / "hook", *_init_args(project, releases[R1]))
    ok(init(project, releases[R1]))
    assert _temp_files(project) == []
    (tmp_path / "clean").mkdir()
    clean = _repo(tmp_path / "clean")
    ok(init(clean, releases[R1]))
    assert set(outside_transactions(tree_state(project))) == set(outside_transactions(tree_state(clean)))


@pytest.mark.skipif(os.name == "nt", reason="POSIX modes")
def test_commit_keeps_the_mode_of_a_replaced_file(tmp_path: Path, releases: dict[str, Release]) -> None:
    project = _repo(tmp_path)
    (project / INSTRUCTION_REL).chmod(0o640)
    ok(init(project, releases[R1]))
    assert stat.S_IMODE((project / INSTRUCTION_REL).stat().st_mode) == 0o640


@needs_unprivileged
def test_commit_still_refuses_a_read_only_file(tmp_path: Path, releases: dict[str, Release]) -> None:
    """Control: a rename would replace a read-only file without asking; the commit fails and rolls back as before."""
    project = _repo(tmp_path)
    (project / INSTRUCTION_REL).chmod(0o444)
    proc = init(project, releases[R1])
    assert proc.returncode != 0 and "PermissionError" in proc.stdout, proc.stdout
    assert (project / INSTRUCTION_REL).read_bytes() == USER_TEXT
    left = {p.relative_to(project).parts[0] for p in project.rglob("*") if p.is_file()}
    assert left == {INSTRUCTION_REL, ".uxui"} and _temp_files(project) == []


def test_commit_follows_an_instruction_file_symlink_to_its_target(tmp_path: Path, releases: dict[str, Release]) -> None:
    """Control: the link stays a link and its target gets the Managed block."""
    project = _repo(tmp_path)
    (project / INSTRUCTION_REL).rename(project / "AGENTS.md")
    try:
        (project / INSTRUCTION_REL).symlink_to("AGENTS.md")
    except OSError:
        pytest.skip("symlinks not available")
    ok(init(project, releases[R1]))
    assert (project / INSTRUCTION_REL).is_symlink()
    data = (project / "AGENTS.md").read_bytes()
    assert USER_TEXT.strip() in data and b"uxui:managed:start" in data


# --- recovery ---------------------------------------------------------------------------------------------

def test_recovery_killed_while_restoring_a_file_is_finished_by_the_next_run(
        tmp_path: Path, releases: dict[str, Release]) -> None:
    project = _installed(tmp_path, releases)
    before = (project / INSTRUCTION_REL).read_bytes()
    _crash_update(project, releases[R2], "FILES_WRITTEN")
    after = (project / INSTRUCTION_REL).read_bytes()
    # Die past the first version number the two texts differ in, so a write in place shows as mixed content.
    cut = next(i for i, (a, b) in enumerate(zip(before, after)) if a != b) + 1

    run_cli_killed_writing(INSTRUCTION_REL, project, tmp_path / "hook", *_update_args(project, releases[R2]), after=cut)
    assert (project / INSTRUCTION_REL).read_bytes() == after, "recovery cut the file it was restoring"
    env = ok(update(project, releases[R2]))
    assert INSTRUCTION_REL in env["recovery"]["restored"]
    assert _temp_files(project) == [] and (project / NEW_SKILL_REL).is_file()


def test_recovery_keeps_the_preimage_of_a_file_it_does_not_restore(tmp_path: Path, releases: dict[str, Release]) -> None:
    project = _installed(tmp_path, releases)
    _crash_update(project, releases[R2], "RUNTIME_SWAPPED")
    before = _torn(project)

    recovery = ok(init(project, releases[R1]))["recovery"]
    assert recovery["kept"] == [INSTRUCTION_REL]
    saved = recovery["preimagesKept"][INSTRUCTION_REL]
    assert saved.startswith(f"{TX_DIR_REL}/") and (project / saved).read_bytes() == before
    ok(update(project, releases[R2]))  # later commands sweep the Transaction directory
    assert (project / saved).read_bytes() == before


def test_recovery_that_restores_everything_keeps_no_preimage(tmp_path: Path, releases: dict[str, Release]) -> None:
    """Control: nothing is left behind when nothing is `kept`."""
    project = _installed(tmp_path, releases)
    _crash_update(project, releases[R2], "FILES_WRITTEN")
    recovery = ok(update(project, releases[R2]))["recovery"]
    assert recovery["kept"] == [] and "preimagesKept" not in recovery
    assert not list((project / TX_DIR_REL).glob("*-*"))


def test_kept_preimage_is_named_when_the_command_is_refused_after_the_recovery(
        tmp_path: Path, releases: dict[str, Release]) -> None:
    project = _installed(tmp_path, releases)
    _crash_update(project, releases[R2], "RUNTIME_SWAPPED")
    before = (project / INSTRUCTION_REL).read_bytes()
    (project / INSTRUCTION_REL).write_bytes(b"\xff\xfe torn, not UTF-8")
    env = refused(update(project, releases[R2]), "NON_UTF8_FILE")
    assert (project / env["recovery"]["preimagesKept"][INSTRUCTION_REL]).read_bytes() == before


def test_kept_preimage_is_named_on_stderr_without_json(tmp_path: Path, releases: dict[str, Release]) -> None:
    project = _installed(tmp_path, releases)
    _crash_update(project, releases[R2], "RUNTIME_SWAPPED")
    (project / INSTRUCTION_REL).write_bytes(b"\xff\xfe torn, not UTF-8")
    proc = run_cli(*[str(a) for a in _update_args(project, releases[R2]) if a != "--json"])
    saved = next((project / TX_DIR_REL).glob(f"kept-*/{INSTRUCTION_REL}")).relative_to(project).as_posix()
    assert proc.returncode == 4 and saved in proc.stderr, proc.stderr


def test_alpha1_journal_recovery_keeps_the_preimage_too(tmp_path: Path, releases: dict[str, Release]) -> None:
    project = _installed(tmp_path, releases)
    pre = project / TX_DIR_REL / f"pre-{LEGACY_TX_ID}" / INSTRUCTION_REL
    pre.parent.mkdir(parents=True)
    shutil.copyfile(project / INSTRUCTION_REL, pre)
    (project / ACTIVE_TX_REL).write_text(json.dumps({
        "txId": LEGACY_TX_ID, "kind": "update", "state": "FILES_WRITTEN", "startedAt": "2026-12-01T00:00:00Z",
        "touchedFiles": [INSTRUCTION_REL], "hadPriorVendor": True, "vendorTouched": False}), encoding="utf-8")
    before = _torn(project)
    recovery = ok(init(project, releases[R1]))["recovery"]
    assert recovery["kept"] == [INSTRUCTION_REL]
    assert (project / recovery["preimagesKept"][INSTRUCTION_REL]).read_bytes() == before


# --- repair with a damaged Journal ------------------------------------------------------------------------

def _damage_journal(project: Path) -> None:
    journal = project / ACTIVE_TX_REL
    data = journal.read_bytes()
    journal.write_bytes(data[:len(data) // 2])


def test_repair_keeps_the_preimage_of_a_file_it_does_not_restore(tmp_path: Path, releases: dict[str, Release]) -> None:
    project = _installed(tmp_path, releases)
    _crash_update(project, releases[R2], "RUNTIME_SWAPPED")
    before = _torn(project)
    _damage_journal(project)
    planned = envelope(run_cli("repair", "--project", project, "--json"))["repair"]
    done = ok(run_cli("repair", "--project", project, "--apply", "--json"))["repair"]
    assert planned["preimagesKept"] == done["preimagesKept"] and INSTRUCTION_REL in done["kept"]
    assert (project / done["preimagesKept"][INSTRUCTION_REL]).read_bytes() == before


@pytest.mark.parametrize("name", [INSTRUCTION_REL, "SKILL.md"])
def test_repair_removes_the_temporary_file_of_a_killed_process(
        tmp_path: Path, releases: dict[str, Release], name: str) -> None:
    project = _installed(tmp_path, releases)
    run_cli_killed_writing(name, project, tmp_path / "hook", *_update_args(project, releases[R2]))
    _damage_journal(project)
    ok(run_cli("repair", "--project", project, "--apply", "--json"))
    assert _temp_files(project) == []


def test_recovery_leaves_look_alike_files_of_the_user_alone(tmp_path: Path, releases: dict[str, Release]) -> None:
    """Control: only the names the CLI itself makes are temporary files."""
    project = _installed(tmp_path, releases)
    mine = [project / f".{INSTRUCTION_REL}.tmp", project / ".claude/skills/.notes.md.tmp", project / ".uxui/.mine.tmp"]
    for p in mine:
        p.write_bytes(b"mine\n")
    _crash_update(project, releases[R2], "FILES_WRITTEN")
    ok(update(project, releases[R2]))
    assert [p.read_bytes() for p in mine] == [b"mine\n"] * len(mine)
