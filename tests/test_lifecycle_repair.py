"""Story 2.8 (FR-5, FR-8; AD-6, AD-7, AD-8; LC-05, LC-09): `uxui repair`, legacy Journals, Transaction ignore file.

Consumer repos come from the fake Release artifacts of `tests/lifecycle_guards/consumer.py`; commands run through the
CLI child (`tests.ledger.cli.run_cli`). An interrupted `update` is made in-process (`update_project` with the
`inject_crash_stage` test hook), then its Journal is cut in half, as an alpha.1 CLI (non-atomic writes) left it.
"""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from tests.ledger.cli import run_cli
from tests.lifecycle_guards.consumer import (
    Release,
    build_release,
    envelope,
    init,
    ok,
    outside_transactions,
    tree_state,
    update,
)
from uxui_cli.lifecycle import update_project
from tests.frameworkdata.trust import trusting

R1, R2 = "4.0.0-alpha.1", "4.0.0-alpha.2"
JOURNAL_REL = ".uxui/transactions/active.json"
TX_DIR_REL = ".uxui/transactions"
TX_IGNORE_REL = ".uxui/transactions/.gitignore"
VENDOR_REL = "vendor/rulebook"
LEGACY_TX_ID = "deadbeef0208"
REPAIR_HINT = "uxui repair --apply"


@pytest.fixture(scope="module")
def releases(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Release]:
    base = tmp_path_factory.mktemp("repair-releases")
    return {v: build_release(base, v, new_skill=False) for v in (R1, R2)}


def _project(tmp_path: Path, releases: dict[str, Release]) -> Path:
    project = tmp_path / "consumer"
    (project / "src").mkdir(parents=True)
    (project / "src/app.ts").write_bytes(b"export const app = 1;\n")
    ok(init(project, releases[R1]))
    return project


def _repair(project: Path, *, apply: bool) -> subprocess.CompletedProcess[str]:
    return run_cli("repair", "--project", project, *(["--apply"] if apply else []), "--json")


def _status(project: Path) -> dict:
    return ok(run_cli("status", "--project", project, "--json"))


def _assert_consistent(project: Path, version: str) -> None:
    st = _status(project)
    observed = (st["installedVersion"], st["pinMatch"], st["incompleteTransaction"], st["managedDrift"])
    assert observed == (version, True, False, {"modified": [], "missing": []}), st


def _crash_update(project: Path, rel: Release, stage: str) -> None:
    with pytest.raises(RuntimeError, match="Injected crash"):
        update_project(project, artifact_zip=rel.zip_path, trust_catalog=trusting(rel.zip_path), artifact_sha256=rel.sha256, target_version=rel.version,
                       apply=True, inject_crash_stage=stage)


def _truncate_journal(project: Path) -> None:
    journal = project / JOURNAL_REL
    data = journal.read_bytes()
    journal.write_bytes(data[: len(data) // 2])


# --- AC 1: a valid alpha.1 Journal (no schemaVersion, VENDOR_SWAPPED) --------------------------------

def _alpha1_interrupted_update(project: Path, new_vendor: Path) -> list[str]:
    """What alpha.1 `update` left when killed at VENDOR_SWAPPED: preimages, Runtime moved away, new Runtime in."""
    manifest = json.loads((project / ".uxui/managed-files.json").read_text(encoding="utf-8"))
    touched = sorted({*manifest["files"], *manifest.get("managedBlocks", {}), ".uxui/lock.json",
                      ".uxui/managed-files.json"})
    pre = project / TX_DIR_REL / f"pre-{LEGACY_TX_ID}"
    for rel in touched:
        if (project / rel).is_file():
            (pre / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(project / rel, pre / rel)
    shutil.move(str(project / VENDOR_REL), str(project / TX_DIR_REL / f"vendor-pre-{LEGACY_TX_ID}"))
    shutil.copytree(new_vendor, project / VENDOR_REL)
    (project / JOURNAL_REL).write_text(json.dumps({
        "txId": LEGACY_TX_ID, "kind": "update", "state": "VENDOR_SWAPPED", "startedAt": "2026-12-01T00:00:00Z",
        "touchedFiles": touched, "hadPriorVendor": True, "vendorTouched": True}), encoding="utf-8")
    return touched


def test_story_2_8_alpha1_vendor_swapped_journal_recovers_to_the_previous_version(
        tmp_path: Path, releases: dict[str, Release]) -> None:
    other = _project(tmp_path / "r2", releases)
    ok(update(other, releases[R2]))
    project = _project(tmp_path / "p", releases)
    before = outside_transactions(tree_state(project))
    touched = _alpha1_interrupted_update(project, other / VENDOR_REL)

    env = ok(init(project, releases[R1]))  # the next write command recovers first, under the lock
    recovery = env["recovery"]
    assert (recovery["recoveredTxId"], recovery["journalSchemaVersion"], recovery["direction"]) == (
        LEGACY_TX_ID, 1, "backward")
    assert VENDOR_REL in recovery["restored"] and set(recovery["restored"]) <= {*touched, VENDOR_REL}
    _assert_consistent(project, R1)
    assert outside_transactions(tree_state(project)) == before
    assert not (project / TX_DIR_REL / f"vendor-pre-{LEGACY_TX_ID}").exists()


# --- AC 2: a truncated Journal: doctor, status, repair dry-run ---------------------------------------

def test_story_2_8_truncated_journal_doctor_points_to_repair_and_status_stays_alpha1(
        tmp_path: Path, releases: dict[str, Release]) -> None:
    project = _project(tmp_path, releases)
    _crash_update(project, releases[R2], "FILES_WRITTEN")
    _truncate_journal(project)
    before = tree_state(project)

    doctor = run_cli("doctor", "--project", project, "--json")
    findings = [f for f in envelope(doctor)["findings"] if f["code"] == "INCOMPLETE_TRANSACTION"]
    assert len(findings) == 1 and "damaged" in findings[0]["message"] and REPAIR_HINT in findings[0]["message"]
    assert findings[0]["command"] == REPAIR_HINT

    status = run_cli("status", "--project", project, "--json")
    assert status.returncode == 0 and envelope(status)["incompleteTransaction"] is True, status.stdout

    plan = _repair(project, apply=False)
    env = envelope(plan)
    assert plan.returncode == 0 and env["applied"] is False and env["repair"]["mode"] == "rebuild", env
    assert env["journal"]["usable"] is False and env["repair"]["runtime"]["restoreFrom"], env
    assert tree_state(project) == before, "status, doctor and repair without --apply write 0 bytes"


# --- AC 3: repair --apply rebuilds from the Lock and the preimages -----------------------------------

@pytest.mark.parametrize("stage,expected", [("PREIMAGES_SAVED", R1), ("RUNTIME_SWAPPED", R1), ("FILES_WRITTEN", R1),
                                            ("LOCK_WRITTEN", R2)])
def test_story_2_8_repair_apply_restores_a_consistent_state_and_unblocks_write_commands(
        stage: str, expected: str, tmp_path: Path, releases: dict[str, Release]) -> None:
    project = _project(tmp_path, releases)
    before = outside_transactions(tree_state(project))
    _crash_update(project, releases[R2], stage)
    _truncate_journal(project)
    blocked = update(project, releases[R2])
    assert blocked.returncode != 0, "fixture: a damaged Journal must stop write commands"

    env = ok(_repair(project, apply=True))
    assert env["applied"] is True and env["repair"]["mode"] == "rebuild", env
    assert not (project / JOURNAL_REL).exists()
    assert [p.name for p in (project / TX_DIR_REL).iterdir() if p.name.startswith(("pre-", "runtime-"))] == []
    _assert_consistent(project, expected)
    if expected == R1:
        assert outside_transactions(tree_state(project)) == before
    assert (project / "src/app.ts").read_bytes() == b"export const app = 1;\n"
    ok(update(project, releases[R2]))  # the next write command runs
    _assert_consistent(project, R2)


def test_story_2_8_repair_restores_only_framework_zone_preimages(tmp_path: Path, releases: dict[str, Release]) -> None:
    project = _project(tmp_path, releases)
    _crash_update(project, releases[R2], "FILES_WRITTEN")
    _truncate_journal(project)
    pre = next((project / TX_DIR_REL).glob("pre-*"))
    (pre / "src").mkdir()
    (pre / "src/app.ts").write_bytes(b"planted\n")

    env = ok(_repair(project, apply=True))
    assert "src/app.ts" in env["repair"]["ignored"] and "src/app.ts" not in env["repair"]["restored"], env
    assert (project / "src/app.ts").read_bytes() == b"export const app = 1;\n"
    _assert_consistent(project, R1)


# --- AC 4: no Lock ----------------------------------------------------------------------------------

@pytest.mark.parametrize("apply", [False, True])
def test_story_2_8_repair_without_lock_is_uninitialized_and_creates_nothing(apply: bool, tmp_path: Path) -> None:
    project = tmp_path / "empty"
    project.mkdir()
    (project / ".git").mkdir()  # project root boundary: repair never climbs to a parent directory
    proc = _repair(project, apply=apply)
    env = envelope(proc)
    assert (proc.returncode, env["status"], env["reasonCode"]) == (2, "ERROR", "UNINITIALIZED"), env
    assert sorted(p.name for p in project.iterdir()) == [".git"]


# --- AC 5: ignore file in the Transaction directory ---------------------------------------------------

def _git(project: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(project), *args], check=True, capture_output=True, text=True).stdout


@pytest.mark.skipif(shutil.which("git") is None, reason="needs git")
def test_story_2_8_init_leaves_no_transaction_path_in_git_status(tmp_path: Path, releases: dict[str, Release]) -> None:
    project = tmp_path / "repo"
    project.mkdir()
    _git(project, "init", "-q")
    ok(init(project, releases[R1]))
    porcelain = _git(project, "status", "--porcelain", "--untracked-files=all")
    assert [line for line in porcelain.splitlines() if TX_DIR_REL in line] == [], porcelain
    assert not (project / ".gitignore").exists()
    assert (project / TX_IGNORE_REL).is_file()


def test_story_2_8_update_of_an_alpha1_repo_adds_the_ignore_file(tmp_path: Path, releases: dict[str, Release]) -> None:
    project = _project(tmp_path, releases)
    (project / TX_IGNORE_REL).unlink()  # alpha.1 never wrote it
    ok(update(project, releases[R2]))
    assert (project / TX_IGNORE_REL).is_file() and not (project / ".gitignore").exists()
