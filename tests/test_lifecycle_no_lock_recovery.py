"""An interrupted Transaction without a Lock (an `uninstall` killed after it deleted the Lock, a first `init` killed
before it wrote one): `repair` and `uninstall` finish it, `doctor` and the errors name commands that work, and no user
content is lost."""
from __future__ import annotations

import importlib
import json
from pathlib import Path
from typing import Any

import pytest

from tests.fixtures.init_inputs import stack_inputs
from tests.frameworkdata.trust import trusting
from tests.ledger.cli import run_cli
from tests.lifecycle_guards.consumer import (Release, build_release, envelope, init, ok, tree_state, uninstall, update)
from uxui_cli.kernel import UxuiError
from uxui_cli.lifecycle import init_project, repair_project, uninstall_project

# Package internals under test, loaded by name as the other lifecycle tests do.
JOURNAL_MODULE = "uxui_cli.lifecycle.journal"
RUNNER_MODULE = "uxui_cli.lifecycle.planner.repair_runner"
VERSION, LATER = "4.0.0-alpha.1", "4.0.0-alpha.2"
JOURNAL_REL, LOCK_REL, TX_DIR_REL = ".uxui/transactions/active.json", ".uxui/lock.json", ".uxui/transactions"
VENDOR_REL, INSTRUCTION_REL = "vendor/rulebook", "CLAUDE.md"
USER_TEXT = b"# Mine\n\nkeep this\n"
USER_SKILL_REL, USER_SKILL = ".claude/skills/mine/SKILL.md", b"my own skill\n"
INIT_STAGES = ("PREPARED", "PREIMAGES_SAVED", "RUNTIME_SWAPPED", "FILES_WRITTEN")


@pytest.fixture(scope="module")
def releases(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Release]:
    base = tmp_path_factory.mktemp("rel")
    return {v: build_release(base, v, new_skill=False) for v in (VERSION, LATER)}


def _project(tmp_path: Path) -> Path:
    project = tmp_path / "repo"
    (project / USER_SKILL_REL).parent.mkdir(parents=True)
    (project / USER_SKILL_REL).write_bytes(USER_SKILL)
    (project / INSTRUCTION_REL).write_bytes(USER_TEXT)
    return project


def _killed_uninstall(tmp_path: Path, rel: Release, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Killed between deleting the Lock and recording it in the Journal (state `FILES_WRITTEN`)."""
    journal = importlib.import_module(JOURNAL_MODULE)
    project = _project(tmp_path)
    ok(init(project, rel))
    real = journal.delete_lock

    def delete_then_die(path: Path) -> None:
        real(path)
        raise RuntimeError("Injected crash")

    monkeypatch.setattr(journal, "delete_lock", delete_then_die)
    with pytest.raises(RuntimeError, match="Injected crash"):
        uninstall_project(project, apply=True, trust_catalog=trusting(rel.zip_path), inject_crash_stage="none")
    monkeypatch.undo()
    assert not (project / LOCK_REL).exists() and (project / JOURNAL_REL).is_file()
    return project


def _killed_init(tmp_path: Path, rel: Release, stage: str) -> Path:
    project = _project(tmp_path)
    with pytest.raises(RuntimeError, match="Injected crash"):
        init_project(project, **stack_inputs(project), hosts=["claude"], artifact_zip=rel.zip_path, artifact_sha256=rel.sha256, apply=True,
                     trust_catalog=trusting(rel.zip_path), inject_crash_stage=stage)
    assert not (project / LOCK_REL).exists() and (project / JOURNAL_REL).is_file()
    return project


def _damage_journal(project: Path) -> None:
    path = project / JOURNAL_REL
    data = path.read_bytes()
    path.write_bytes(data[: len(data) // 2])


def _cli(command: str, project: Path, *args: str) -> Any:
    return run_cli(command, "--project", project, *args, "--json")


def _assert_user_files(project: Path) -> None:
    assert (project / USER_SKILL_REL).read_bytes() == USER_SKILL
    assert (project / INSTRUCTION_REL).read_bytes().startswith(USER_TEXT.rstrip())


def _assert_clean(project: Path) -> None:
    _assert_user_files(project)
    assert not (project / LOCK_REL).exists() and not (project / JOURNAL_REL).exists()
    assert not (project / VENDOR_REL).exists()
    assert b"uxui:managed" not in (project / INSTRUCTION_REL).read_bytes()
    assert not (project / ".claude/skills/uxui-fixture/SKILL.md").exists()


def test_uninstall_finishes_an_uninstall_killed_after_the_lock(tmp_path: Path, releases: dict[str, Release],
                                                               monkeypatch: pytest.MonkeyPatch) -> None:
    project = _killed_uninstall(tmp_path, releases[VERSION], monkeypatch)
    before = tree_state(project)
    plan = ok(uninstall(project, apply=False))
    assert plan["warnings"][0]["code"] == "INCOMPLETE_TRANSACTION" and tree_state(project) == before
    env = uninstall_project(project, apply=True, trust_catalog=trusting(releases[VERSION].zip_path))
    assert env["recovery"] is not None and env["transaction"] is not None
    _assert_clean(project)


def test_repair_brings_the_installation_back(tmp_path: Path, releases: dict[str, Release],
                                             monkeypatch: pytest.MonkeyPatch) -> None:
    project = _killed_uninstall(tmp_path, releases[VERSION], monkeypatch)
    repair_project(project, apply=True, trust_catalog=trusting(releases[VERSION].zip_path))
    status = ok(_cli("status", project))
    assert status["initialized"] and status["pinMatch"] and not status["incompleteTransaction"], status
    _assert_user_files(project)
    ok(uninstall(project))
    _assert_clean(project)


@pytest.mark.parametrize("stage", INIT_STAGES)
@pytest.mark.parametrize("command", ["repair", "uninstall"])
def test_first_init_killed_before_the_lock_is_undone(tmp_path: Path, releases: dict[str, Release], stage: str,
                                                     command: str) -> None:
    project = _killed_init(tmp_path, releases[VERSION], stage)
    run = {"repair": repair_project, "uninstall": uninstall_project}[command]
    env = run(project, apply=True, trust_catalog=trusting(releases[VERSION].zip_path))
    assert env["recovery"] is not None, env
    _assert_clean(project)
    again = _cli(command, project, "--apply")
    assert (again.returncode, envelope(again)["reasonCode"]) == (2, "UNINITIALIZED")
    ok(init(project, releases[VERSION]))


@pytest.mark.parametrize("stage", INIT_STAGES)
def test_damaged_journal_of_a_first_init_is_no_dead_end(tmp_path: Path, releases: dict[str, Release], stage: str) -> None:
    project = _killed_init(tmp_path, releases[VERSION], stage)
    _damage_journal(project)
    for proc in (init(project, releases[VERSION]), uninstall(project)):
        env = envelope(proc)
        assert proc.returncode != 0 and "uxui repair --apply" in env["error"], env
    findings = {f["code"]: f for f in envelope(_cli("doctor", project))["findings"]}
    assert findings["INCOMPLETE_TRANSACTION"]["command"] == "uxui repair --apply"
    assert "uxui repair --apply" in findings["UNINITIALIZED"]["message"]

    before = {rel: v for rel, v in tree_state(project).items() if not rel.startswith(TX_DIR_REL)}
    ok(_cli("repair", project))
    ok(_cli("repair", project, "--apply"))
    after = {rel: v for rel, v in tree_state(project).items() if not rel.startswith(TX_DIR_REL)}
    assert after == before  # without a Lock nothing proves what is the Framework's
    assert not (project / JOURNAL_REL).exists()
    ok(init(project, releases[VERSION]))
    _assert_user_files(project)
    ok(uninstall(project))
    _assert_clean(project)


def test_damaged_journal_after_the_lock_was_deleted(tmp_path: Path, releases: dict[str, Release],
                                                    monkeypatch: pytest.MonkeyPatch) -> None:
    project = _killed_uninstall(tmp_path, releases[VERSION], monkeypatch)
    _damage_journal(project)
    ok(_cli("repair", project, "--apply"))
    _assert_clean(project)
    leftovers = [p.name for p in (project / TX_DIR_REL).iterdir() if p.name.startswith(("pre-", "runtime-"))]
    assert leftovers == []


def test_repair_saves_user_content_only_a_preimage_holds(tmp_path: Path, releases: dict[str, Release]) -> None:
    project = _killed_init(tmp_path, releases[VERSION], "FILES_WRITTEN")
    _damage_journal(project)
    (pre,) = [p for p in (project / TX_DIR_REL).iterdir() if p.name.startswith("pre-")]
    other = b"text that is only in the preimage\n"
    (pre / INSTRUCTION_REL).write_bytes(other)
    (pre / USER_SKILL_REL).parent.mkdir(parents=True)
    (pre / USER_SKILL_REL).write_bytes(other)
    before = {rel: (project / rel).read_bytes() for rel in (INSTRUCTION_REL, USER_SKILL_REL)}
    env = ok(_cli("repair", project, "--apply"))
    kept = env["repair"]["preimagesKept"]
    assert set(kept) == {INSTRUCTION_REL, USER_SKILL_REL}
    assert all((project / saved).read_bytes() == other for saved in kept.values())
    assert {rel: (project / rel).read_bytes() for rel in before} == before


def test_repair_killed_midway_is_finished_by_the_next_one(tmp_path: Path, releases: dict[str, Release],
                                                          monkeypatch: pytest.MonkeyPatch) -> None:
    repair_runner = importlib.import_module(RUNNER_MODULE)
    project = _killed_init(tmp_path, releases[VERSION], "FILES_WRITTEN")
    _damage_journal(project)
    monkeypatch.setattr(repair_runner, "sweep_orphans", lambda root: (_ for _ in ()).throw(KeyboardInterrupt()))
    with pytest.raises(KeyboardInterrupt):
        repair_project(project, apply=True)
    monkeypatch.undo()
    ok(init(project, releases[VERSION]))  # the Journal is gone; the leftovers are swept by the next write command
    assert [p.name for p in (project / TX_DIR_REL).iterdir() if p.name.startswith("pre-")] == []
    _assert_user_files(project)


def test_update_without_a_lock_points_to_repair(tmp_path: Path, releases: dict[str, Release]) -> None:
    project = _killed_init(tmp_path, releases[VERSION], "FILES_WRITTEN")
    proc = update(project, releases[LATER])
    env = envelope(proc)
    assert (proc.returncode, env["reasonCode"]) == (2, "UNINITIALIZED") and "uxui repair --apply" in env["error"]


@pytest.mark.parametrize("command", [repair_project, uninstall_project])
def test_root_without_lock_and_journal_stays_uninitialized(tmp_path: Path, command: Any) -> None:  # control
    (tmp_path / TX_DIR_REL).mkdir(parents=True)
    before = tree_state(tmp_path)
    with pytest.raises(UxuiError) as caught:
        command(tmp_path, apply=True)
    assert caught.value.reason_code == "UNINITIALIZED" and tree_state(tmp_path) == before
    assert json.dumps(caught.value.paths)
