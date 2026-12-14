"""Story 2.6a (FR-3, FR-5; AD-6): re-snapshot under the lock, `STALE_PLAN`, recovery only under the lock.

CLI only (`tests.ledger.cli`); fake Release artifacts from `tests/lifecycle_guards/consumer.py`. Tests that
must catch the command while it waits on the lock hold `.uxui/transactions/.lock` themselves and watch the
child's open fds (`tests/ledger/lock_wait.py`: Linux `/proc`, macOS `lsof`). Tests with a dead Journal
need no signal and run everywhere.
"""
from __future__ import annotations

import json
import os
import shutil
from pathlib import Path

import pytest

from tests.ledger.cli import run_cli, start_cli
from tests.ledger.lock_wait import can_watch_fds, copy_repo_state, hold_project_lock, wait_until_child_opens
from tests.lifecycle_guards.consumer import (
    FIXTURE_SKILL_REL,
    Release,
    build_release,
    envelope,
    init,
    ok,
    outside_transactions,
    path_stats,
    refused,
    tree_state,
    update,
)

R1, R2, R3 = "4.0.0-alpha.1", "4.0.0-alpha.2", "4.0.0-alpha.3"
LOCK_REL = ".uxui/lock.json"
JOURNAL_REL = ".uxui/transactions/active.json"
TX_ID = "deadbeef2606"
PRE_DIR_REL = f".uxui/transactions/pre-{TX_ID}"
VENDOR_PRE_REL = f".uxui/transactions/vendor-pre-{TX_ID}"
VENDOR_REL = "vendor/rulebook"
needs_fd_watch = pytest.mark.skipif(os.name == "nt" or not can_watch_fds(), reason="needs flock and /proc or lsof")


@pytest.fixture(scope="module")
def releases(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Release]:
    base = tmp_path_factory.mktemp("replan-releases")
    return {v: build_release(base, v, new_skill=False) for v in (R1, R2, R3)}


def _project(tmp_path: Path, releases: dict[str, Release], name: str, *, to: str | None = None) -> Path:
    project = tmp_path / name
    project.mkdir()
    ok(init(project, releases[R1]))
    if to is not None:
        ok(update(project, releases[to]))
    return project


def _version(project: Path) -> str:
    return json.loads((project / LOCK_REL).read_text(encoding="utf-8"))["runtimeVersion"]


def _update_args(project: Path, rel: Release, *flags: str) -> list[str]:
    return ["update", "--project", str(project), "--to", rel.version, "--artifact", str(rel.zip_path),
            "--sha256", rel.sha256, *flags, "--json"]


# --- AC 1 / AC 3: nothing written before the lock; a change between plan and lock is STALE_PLAN -------

@needs_fd_watch
def test_story_2_6a_apply_writes_nothing_before_the_lock_is_held(tmp_path: Path, releases: dict[str, Release]) -> None:
    project = _project(tmp_path, releases, "consumer")
    with hold_project_lock(project) as lock_path:
        before = path_stats(project)
        child = start_cli(*_update_args(project, releases[R2], "--apply"))
        assert wait_until_child_opens(child.pid, lock_path), "fixture: update never reached the lock"
        at_lock = path_stats(project)
    result = child.wait()
    assert at_lock == before, "snapshot and plan wrote to the Consumer repo before the lock was held"
    assert result.returncode == 0 and envelope(result)["transaction"]["state"] == "COMMITTED", result.stdout
    assert _version(project) == R2


@needs_fd_watch
@pytest.mark.parametrize("target", ["lock", "managed-file"])
def test_story_2_6a_change_between_plan_and_lock_is_stale_plan(
    target: str, tmp_path: Path, releases: dict[str, Release]
) -> None:
    project = _project(tmp_path, releases, "consumer")
    changed = LOCK_REL if target == "lock" else FIXTURE_SKILL_REL
    with hold_project_lock(project) as lock_path:
        child = start_cli(*_update_args(project, releases[R2], "--apply"))
        assert wait_until_child_opens(child.pid, lock_path), "fixture: update never reached the lock"
        p = project / changed
        p.write_bytes(p.read_bytes() + b"\n")
        injected = outside_transactions(tree_state(project))
    env = refused(child.wait(), "STALE_PLAN")
    assert env["exitCode"] == 4 and env["paths"] == [changed]
    assert changed in env["error"]
    assert outside_transactions(tree_state(project)) == injected, "a stale plan wrote outside .uxui/transactions/"


# --- AC 2: a live Transaction's Journal is never recovered by another process; dry-run warns -----------

def _open_journal(project: Path) -> None:
    """Journal of a Transaction in flight (PREPARED, preimage of the Lock saved), as process A leaves it."""
    pre = project / PRE_DIR_REL / LOCK_REL
    pre.parent.mkdir(parents=True)
    shutil.copy2(project / LOCK_REL, pre)
    (project / JOURNAL_REL).write_text(json.dumps({
        "txId": TX_ID, "kind": "update", "state": "PREPARED", "startedAt": "2026-12-12T00:00:00Z",
        "touchedFiles": [LOCK_REL], "hadPriorVendor": True, "vendorTouched": False}), encoding="utf-8")


@needs_fd_watch
def test_story_2_6a_apply_never_recovers_a_live_transaction(tmp_path: Path, releases: dict[str, Release]) -> None:
    project = _project(tmp_path, releases, "consumer")
    with hold_project_lock(project):
        _open_journal(project)
        before = tree_state(project)
        env = refused(update(project, releases[R2]), "CONCURRENT_LOCK")
        assert tree_state(project) == before, "B touched A's Runtime, preimage or Journal"
    assert "recovery" not in env


@needs_fd_watch
def test_story_2_6a_dry_run_beside_a_live_transaction_warns_and_writes_nothing(
    tmp_path: Path, releases: dict[str, Release]
) -> None:
    project = _project(tmp_path, releases, "consumer")
    with hold_project_lock(project):
        _open_journal(project)
        before = path_stats(project)
        result = update(project, releases[R2], apply=False)
        assert path_stats(project) == before
    env = envelope(result)
    assert result.returncode == 0 and env["applied"] is False
    assert env["warnings"] == [{"code": "INCOMPLETE_TRANSACTION", "count": 1}]


def test_story_2_6a_dry_run_without_open_journal_has_no_warning(tmp_path: Path, releases: dict[str, Release]) -> None:
    project = _project(tmp_path, releases, "consumer")
    assert "warnings" not in ok(update(project, releases[R2], apply=False))


# --- AC 2: a dead process's Journal is recovered under the lock, then the command plans again ----------

def _dead_downgrade(tmp_path: Path, releases: dict[str, Release]) -> tuple[Path, dict[str, str]]:
    """Repo after a dead `update --to alpha.2 --allow-downgrade` from alpha.3 that wrote the Lock but died
    before `COMMITTED` (alpha.1 Journal: state stays `FILES_WRITTEN` until then). Returns the repo and the
    alpha.3 state recovery must bring back (outside `.uxui/transactions/`)."""
    at_r3 = _project(tmp_path, releases, "at-r3", to=R3)
    project = tmp_path / "consumer"
    shutil.copytree(at_r3, project, symlinks=True)
    r = start_cli(*_update_args(project, releases[R2], "--allow-downgrade", "--apply")).wait()
    assert r.returncode == 0, r.stdout + r.stderr
    old, new = outside_transactions(tree_state(at_r3)), outside_transactions(tree_state(project))
    touched = sorted(rel for rel in old.keys() | new.keys()
                     if old.get(rel) != new.get(rel) and "dir" not in (old.get(rel), new.get(rel))
                     and not rel.startswith(VENDOR_REL + "/"))
    for rel in touched:
        if (at_r3 / rel).is_file():
            (project / PRE_DIR_REL / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(at_r3 / rel, project / PRE_DIR_REL / rel)
    shutil.copytree(at_r3 / VENDOR_REL, project / VENDOR_PRE_REL)
    (project / JOURNAL_REL).write_text(json.dumps({
        "txId": TX_ID, "kind": "update", "state": "FILES_WRITTEN", "startedAt": "2026-12-12T00:00:00Z",
        "touchedFiles": touched, "hadPriorVendor": True, "vendorTouched": True}), encoding="utf-8")
    return project, old


def test_story_2_6a_dead_journal_is_recovered_then_the_new_plan_hits_the_downgrade_guard(
    tmp_path: Path, releases: dict[str, Release]
) -> None:
    project, r3_state = _dead_downgrade(tmp_path, releases)
    assert _version(project) == R2
    dry = ok(update(project, releases[R2], apply=False))  # planned from the alpha.2 Lock: no downgrade seen yet
    assert dry["warnings"] == [{"code": "INCOMPLETE_TRANSACTION", "count": 1}]

    # The alpha.3 Runtime the dead Journal goes back to is trusted (a real release is in the bundled Trust catalog):
    # only then does recovery accept its Managed block in the CLAUDE.md preimage (security review of Epic 2 HIGH 1).
    proc = run_cli(*_update_args(project, releases[R2], "--apply"), trust_zips=(releases[R3].zip_path,))
    env = refused(proc, "DOWNGRADE_REFUSED")
    assert "transaction" not in env
    assert _version(project) == R3 and not (project / JOURNAL_REL).exists()
    assert outside_transactions(tree_state(project)) == r3_state, "recovery did not restore alpha.3, or the plan committed"


def test_story_2_6a_dead_journal_is_recovered_and_the_envelope_says_so(
    tmp_path: Path, releases: dict[str, Release]
) -> None:
    project, _ = _dead_downgrade(tmp_path, releases)
    env = ok(update(project, releases[R3]))
    assert env["recovery"]["recoveredTxId"] == TX_ID and env["recovery"]["previousState"] == "FILES_WRITTEN"
    assert env["fromVersion"] == R3, "the plan was not made again from the recovered state"
    assert env["transaction"]["state"] == "COMMITTED" and _version(project) == R3


@needs_fd_watch
def test_story_2_6a_change_after_plan_on_an_upgrade_path_still_blocks(tmp_path: Path, releases: dict[str, Release]) -> None:
    """The LC-03 scenario through the post-fix code: plan alpha.1 → alpha.2, alpha.3 committed meanwhile."""
    at_r3 = _project(tmp_path, releases, "at-r3", to=R3)
    project = _project(tmp_path, releases, "consumer")
    with hold_project_lock(project) as lock_path:
        child = start_cli(*_update_args(project, releases[R2], "--apply"))
        assert wait_until_child_opens(child.pid, lock_path), "fixture: update never reached the lock"
        copy_repo_state(at_r3, project)
    env = refused(child.wait(), "STALE_PLAN")
    assert LOCK_REL in env["paths"] and _version(project) == R3
