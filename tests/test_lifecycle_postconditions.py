"""Story 2.6b (FR-3; AD-5, AD-6; LC-03): postconditions before the Lock, Backup slot integrity before rollback.

The fault-injection tests run the CLI in-process (`uxui_cli.main.main`) so they can patch the write step: after the
Transaction has written the Runtime (or the Ownership manifest), the patch changes the bytes on disk, which the
postcondition check must catch before the Lock is written. Setup steps and the Backup slot tests use the CLI child
(`tests.ledger.cli`) and the fake Release artifacts of `tests/lifecycle_guards/consumer.py`.
"""
from __future__ import annotations

import json
import os
import shutil
from pathlib import Path
from typing import Any

import pytest

from tests.ledger.cli import run_cli
from tests.lifecycle_guards.consumer import (
    FIXTURE_SKILL_REL,
    Release,
    build_release,
    init,
    ok,
    outside_transactions,
    refused,
    rollback,
    tree_state,
    update,
)
from uxui_cli.kernel import ReasonCode, sha256_bytes
from uxui_cli.lifecycle import postcondition_problems
from uxui_cli.main import main

from tests.frameworkdata.trust import trusting

R1, R2 = "4.0.0-alpha.1", "4.0.0-alpha.2"
LOCK_REL = ".uxui/lock.json"
VENDOR_REL = "vendor/rulebook"
SLOT_VENDOR = "vendor_rulebook"
BACKUPS_REL = ".uxui/transactions/backups"
ACTIVE_TX_REL = ".uxui/transactions/active.json"


@pytest.fixture(scope="module")
def releases(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Release]:
    base = tmp_path_factory.mktemp("postcondition-releases")
    return {v: build_release(base, v, new_skill=False) for v in (R1, R2)}


def _project(tmp_path: Path, releases: dict[str, Release], *, to: str | None = None) -> Path:
    project = tmp_path / "consumer"
    project.mkdir()
    ok(init(project, releases[R1]))
    if to is not None:
        ok(update(project, releases[to]))
    return project


def _main_json(capsys: pytest.CaptureFixture[str], *argv: str) -> tuple[int, dict[str, Any]]:
    capsys.readouterr()
    # Story 2.10b: the fake release ZIP is trusted the way the CLI runner trusts `--artifact` ZIPs.
    artifact = [Path(argv[i + 1]) for i, a in enumerate(argv) if a == "--artifact"]
    code = main([*argv, "--json"], trust_catalog=trusting(*artifact))
    return code, json.loads(capsys.readouterr().out)


def _update_argv(project: Path, rel: Release) -> list[str]:
    return ["update", "--project", str(project), "--to", rel.version, "--artifact", str(rel.zip_path),
            "--sha256", rel.sha256, "--apply"]


def _tamper_runtime(vendor: Path, how: str) -> None:
    if how == "descriptor":  # MANIFEST.json of another tree: the AD-20 digest no longer equals the Pin
        desc = vendor / "MANIFEST.json"
        data = json.loads(desc.read_text(encoding="utf-8"))
        data["files"]["injected.txt"] = sha256_bytes(b"x")
        desc.write_text(json.dumps(data), encoding="utf-8")
    else:  # a Runtime file whose bytes no longer match the tree the Pin was computed from
        skill = vendor / "skills" / "uxui-fixture" / "SKILL.md"
        skill.write_bytes(skill.read_bytes() + b"tampered\n")


def _assert_previous_state(project: Path, before: dict[str, str]) -> None:
    assert outside_transactions(tree_state(project)) == outside_transactions(before)
    assert not (project / ACTIVE_TX_REL).exists()
    status = ok(run_cli("status", "--project", project, "--json"))
    assert (status["installedVersion"], status["pinMatch"], status["incompleteTransaction"]) == (R1, True, False), status


# --- AC 2: the Runtime on disk differs from the Pin after the files are written ------------------

@pytest.mark.parametrize("how", ["descriptor", "runtime_file"])
def test_LC_03_runtime_differing_from_pin_after_write_rolls_back_with_postcondition_failed(
        tmp_path: Path, releases: dict[str, Release], capsys: pytest.CaptureFixture[str],
        monkeypatch: pytest.MonkeyPatch, how: str) -> None:
    project = _project(tmp_path, releases)
    before = tree_state(project)
    vendor = project / VENDOR_REL
    real_copytree = shutil.copytree
    seen: list[bool] = []

    def copytree_then_tamper(src: Any, dst: Any, *args: Any, **kwargs: Any) -> Any:
        out = real_copytree(src, dst, *args, **kwargs)
        # The commit's Runtime copy (Story 2.7: into `runtime-new-<txId>/`, then renamed to vendor/rulebook): tamper
        # only after the write.
        if Path(dst) == vendor or Path(dst).name.startswith("runtime-new-"):
            _tamper_runtime(Path(dst), how)
            seen.append(True)
        return out

    monkeypatch.setattr(shutil, "copytree", copytree_then_tamper)
    code, env = _main_json(capsys, *_update_argv(project, releases[R2]))
    monkeypatch.undo()

    assert seen, "fixture: the commit never swapped the Runtime"
    assert (code, env["status"], env["reasonCode"], env["exitCode"]) == (5, "ERROR", "POSTCONDITION_FAILED", 5), env
    assert VENDOR_REL in env["paths"]
    _assert_previous_state(project, before)


def test_LC_03_managed_file_differing_after_write_rolls_back_with_postcondition_failed(
        tmp_path: Path, releases: dict[str, Release], capsys: pytest.CaptureFixture[str],
        monkeypatch: pytest.MonkeyPatch) -> None:
    project = _project(tmp_path, releases)
    before = tree_state(project)
    target = project / FIXTURE_SKILL_REL
    real_replace = os.replace
    torn: list[Path] = []

    def replace_with_other_bytes(src: Any, dst: Any, *args: Any, **kwargs: Any) -> None:
        # The Transaction writes the projected Skill, but other bytes land on disk than the manifest records
        # (once: the rollback writes the file through the same function).
        if Path(dst) == target and not torn:
            torn.append(target)
            Path(src).write_bytes(Path(src).read_bytes() + b"torn write\n")
        real_replace(src, dst, *args, **kwargs)

    monkeypatch.setattr(os, "replace", replace_with_other_bytes)
    code, env = _main_json(capsys, *_update_argv(project, releases[R2]))
    monkeypatch.undo()

    assert (code, env["status"], env["reasonCode"]) == (5, "ERROR", "POSTCONDITION_FAILED"), env
    assert env["paths"] == [FIXTURE_SKILL_REL]
    _assert_previous_state(project, before)


# --- AC 1: what the postcondition checks ------------------------------------------------------------

def test_LC_03_postcondition_holds_after_a_normal_update_and_checks_only_entries_the_transaction_answers_for(
        tmp_path: Path, releases: dict[str, Release]) -> None:
    project = _project(tmp_path, releases, to=R2)
    lock = json.loads((project / LOCK_REL).read_text(encoding="utf-8"))
    manifest = json.loads((project / ".uxui/managed-files.json").read_text(encoding="utf-8"))
    written = [FIXTURE_SKILL_REL]
    assert postcondition_problems(project, new_lock=lock, new_managed=manifest, written=written) == []

    # A drifted entry of another source the Transaction did not write is not its postcondition (Story 2.5) ...
    other = "tokens/out.css"
    (project / "tokens").mkdir()
    (project / other).write_bytes(b"user edit\n")
    with_other = {**manifest, "files": {**manifest["files"],
                                        other: {"sha256": sha256_bytes(b"old\n"), "owner": "framework", "source": "tokens-export"}}}
    (project / ".uxui/managed-files.json").write_text(json.dumps(with_other), encoding="utf-8")
    assert postcondition_problems(project, new_lock=lock, new_managed=with_other, written=written) == []
    # ... but it is when the Transaction wrote that file.
    assert postcondition_problems(project, new_lock=lock, new_managed=with_other, written=[*written, other]) == [
        f"{other}: modified after write"]

    # A Lock pinning another Runtime fails the Runtime postcondition.
    wrong_pin = {**lock, "runtimeDigest": "0" * 64}
    problems = postcondition_problems(project, new_lock=wrong_pin, new_managed=None, written=[])
    assert len(problems) == 1 and problems[0].startswith(f"{VENDOR_REL}: Runtime digest mismatch"), problems


# --- AC 3: a Backup slot whose Runtime is not its own Lock's Pin is never used ----------------------

def _slot(project: Path, version: str) -> Path:
    (slot,) = [d for d in (project / BACKUPS_REL).iterdir() if d.name.endswith(f"-{version}")]
    return slot


@pytest.mark.parametrize("how", ["descriptor", "runtime_file", "lock_pin", "lock_version"])
@pytest.mark.parametrize("apply", [True, False])
def test_LC_03_rollback_refuses_backup_slot_failing_integrity(
        tmp_path: Path, releases: dict[str, Release], how: str, apply: bool) -> None:
    project = _project(tmp_path, releases, to=R2)
    slot = _slot(project, R1)
    if how in ("descriptor", "runtime_file"):
        _tamper_runtime(slot / SLOT_VENDOR, how)
    else:
        slot_lock = json.loads((slot / "lock.json").read_text(encoding="utf-8"))
        if how == "lock_pin":
            slot_lock["runtimeDigest"] = "0" * 64
        else:
            slot_lock["runtimeVersion"] = R2
        (slot / "lock.json").write_text(json.dumps(slot_lock), encoding="utf-8")
    before = tree_state(project)

    env = refused(rollback(project, R1, apply=apply), "BACKUP_INTEGRITY_FAILED")

    assert "Backup slot" in env["error"]
    assert tree_state(project) == before


def test_LC_03_rollback_uses_an_intact_backup_slot(tmp_path: Path, releases: dict[str, Release]) -> None:
    project = _project(tmp_path, releases, to=R2)
    env = ok(rollback(project, R1))
    assert env["transaction"]["state"] == "COMMITTED"
    status = ok(run_cli("status", "--project", project, "--json"))
    assert (status["installedVersion"], status["pinMatch"]) == (R1, True)


# --- AC 3 (enum) -----------------------------------------------------------------------------------

def test_story_2_6b_kernel_enum_has_postcondition_and_backup_integrity_codes() -> None:
    post, backup = ReasonCode.POSTCONDITION_FAILED, ReasonCode.BACKUP_INTEGRITY_FAILED
    assert (post.level.value, post.status.value, post.exit_code) == ("run", "ERROR", 5)
    assert (backup.level.value, backup.status.value, backup.exit_code) == ("run", "BLOCKED", 4)
