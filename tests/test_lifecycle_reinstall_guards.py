"""Story 2.10a (FR-4; AD-6, AD-20; LC-04, LC-13): `init`/`install` on an installed repo, and their provenance.

Post-fix tests (`fixTests` of `LC-04`): they use flags and Reason codes alpha.1 lacks or read `uxui_cli`. The CLI is
run through `tests.ledger.cli.run_cli`; Release artifacts are fake consumer ZIPs (`tests/ledger/fake_release.py`).
"""
from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path
from typing import Any

import pytest

from tests.ledger.cli import run_cli
from tests.ledger.fake_release import build_fake_consumer_zip
from tests.test_lifecycle_reinstall_baseline import lower_version, repo_state
from uxui_cli.frameworkdata import PAYLOAD_ASSET_NAME, lock_commit_sha, validate_lock
from uxui_cli.kernel import VERSION, ReasonCode, parse_semver

LOCK_REL = ".uxui/lock.json"
CONFIG_REL = "design.config.json"
BACKUPS_REL = ".uxui/transactions/backups"


def _env(proc: subprocess.CompletedProcess[str]) -> dict[str, Any]:
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError:
        return {"stdout": proc.stdout, "stderr": proc.stderr}


def _ok(proc: subprocess.CompletedProcess[str]) -> dict[str, Any]:
    assert proc.returncode == 0, proc.stdout + proc.stderr
    return _env(proc)


def _project(tmp_path: Path) -> Path:
    project = tmp_path / "consumer"
    project.mkdir()
    return project


def _init(project: Path, *extra: object) -> subprocess.CompletedProcess[str]:
    # Story 2.12: `--agents` only seeds a fresh config; on an installed repo it is `CONFIG_IS_SOURCE`.
    agents = [] if (project / CONFIG_REL).exists() else ["--agents", "claude"]
    return run_cli("init", "--project", project, *agents, *extra, "--apply", "--json")


def _lock(project: Path) -> dict[str, Any]:
    return json.loads((project / LOCK_REL).read_text(encoding="utf-8"))


def _higher_patch(version: str) -> str:
    major, minor, patch, _ = parse_semver(version)
    return f"{major}.{minor}.{patch + 1}"


def _tree_with_times(root: Path) -> dict[str, tuple[bytes, int]]:
    return {p.relative_to(root).as_posix(): (p.read_bytes(), p.stat().st_mtime_ns)
            for p in sorted(root.rglob("*")) if p.is_file()}


def _refused(proc: subprocess.CompletedProcess[str], exit_code: int, reason: str) -> None:
    env = _env(proc)
    assert (proc.returncode, env.get("reasonCode"), env.get("exitCode")) == (exit_code, reason, exit_code), env


def test_lc_04_cli_older_than_runtime_is_a_kernel_run_code() -> None:
    rc = ReasonCode.CLI_OLDER_THAN_RUNTIME
    assert (rc.level.value, rc.status.value, rc.exit_code) == ("run", "BLOCKED", 4)


def test_lc_04_cli_older_than_the_installed_runtime_wins_over_downgrade(tmp_path: Path) -> None:
    project = _project(tmp_path)
    high_zip, high_sha = build_fake_consumer_zip(tmp_path / "high", _higher_patch(VERSION))
    _ok(_init(project, "--artifact", high_zip, "--sha256", high_sha))
    before = repo_state(project)
    # From the payload (CLI version, lower than the installed Runtime): the CLI check runs before the downgrade one.
    _refused(_init(project), 4, "CLI_OLDER_THAN_RUNTIME")
    low_zip, low_sha = build_fake_consumer_zip(tmp_path / "low", lower_version(VERSION))
    _refused(_init(project, "--artifact", low_zip, "--sha256", low_sha), 4, "CLI_OLDER_THAN_RUNTIME")
    assert repo_state(project) == before


def test_lc_04_install_refuses_a_lower_runtime_on_an_installed_repo(tmp_path: Path) -> None:
    project = _project(tmp_path)
    _ok(_init(project))
    low = lower_version(VERSION)
    low_zip, low_sha = build_fake_consumer_zip(tmp_path / "low", low)
    before = repo_state(project)
    proc = run_cli("install", "--project", project, "--version", low, "--artifact", low_zip, "--sha256", low_sha,
                   "--apply", "--json")
    _refused(proc, 4, "DOWNGRADE_REFUSED")
    assert repo_state(project) == before


def test_lc_04_init_rerun_refuses_a_major_upgrade(tmp_path: Path) -> None:
    project = _project(tmp_path)
    _ok(_init(project))
    major_zip, major_sha = build_fake_consumer_zip(tmp_path / "major", f"{parse_semver(VERSION)[0] + 1}.0.0")
    before = repo_state(project)
    _refused(_init(project, "--artifact", major_zip, "--sha256", major_sha), 4, "MAJOR_UPGRADE_REFUSED")
    assert repo_state(project) == before


def test_lc_04_init_rerun_applies_the_channel_check(tmp_path: Path) -> None:
    project = _project(tmp_path)
    _ok(_init(project))
    # The payload Runtime is a local build (Channel `dev`), which the `stable` Channel excludes. Story 2.12: the
    # Channel comes from the config, not `--channel`.
    cfg_path = project / CONFIG_REL
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    cfg["agentIntegration"]["channel"] = "stable"
    cfg_path.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
    before = repo_state(project)
    _refused(_init(project), 4, "CHANNEL_EXCLUDED")
    assert repo_state(project) == before


def test_lc_04_init_rerun_replacing_the_runtime_keeps_a_backup_slot_of_the_old_version(tmp_path: Path) -> None:
    project = _project(tmp_path)
    low = lower_version(VERSION)
    low_zip, low_sha = build_fake_consumer_zip(tmp_path / "low", low)
    _ok(_init(project, "--artifact", low_zip, "--sha256", low_sha))
    assert not (project / BACKUPS_REL).exists()
    env = _ok(_init(project))
    slots = sorted((project / BACKUPS_REL).iterdir())
    assert [s.name.endswith(f"-{low}") for s in slots] == [True], slots
    assert json.loads((slots[0] / "lock.json").read_text(encoding="utf-8"))["runtimeVersion"] == low
    assert _lock(project)["runtimeVersion"] == VERSION and env["transaction"] is not None
    assert any(p.startswith(f"{BACKUPS_REL}/{slots[0].name}/") for p in env["planOperations"]["create"])


def test_lc_04_init_rerun_with_the_installed_version_and_pin_writes_nothing(tmp_path: Path) -> None:
    project = _project(tmp_path)
    _ok(_init(project))
    before = _tree_with_times(project)
    dirs_before = sorted(p.relative_to(project).as_posix() for p in project.rglob("*") if p.is_dir())
    env = _ok(_init(project))
    assert _tree_with_times(project) == before
    assert sorted(p.relative_to(project).as_posix() for p in project.rglob("*") if p.is_dir()) == dirs_before
    assert env["transaction"] is None and env["planOperations"] == {"create": [], "replace": [], "delete": []}


def test_lc_04_install_version_must_match_the_artifact_manifest(tmp_path: Path) -> None:
    project = _project(tmp_path)
    zip_path, sha = build_fake_consumer_zip(tmp_path / "r1", "4.0.0-alpha.1")
    before = repo_state(project)
    proc = run_cli("install", "--project", project, "--version", "9.9.9", "--artifact", zip_path, "--sha256", sha,
                   "--agents", "claude", "--apply", "--json")
    _refused(proc, 4, "VERSION_MISMATCH")
    assert "4.0.0-alpha.1" in _env(proc)["error"] and repo_state(project) == before


def test_lc_04_init_from_the_payload_refuses_another_version(tmp_path: Path) -> None:
    project = _project(tmp_path)
    proc = _init(project, "--version", "7.0.0")
    env = _env(proc)
    assert (proc.returncode, env.get("status"), env.get("reasonCode")) == (2, "ERROR", "INVALID_INPUT"), env
    assert repo_state(project) == {}


def test_lc_04_payload_lock_records_a_dev_channel_and_no_made_up_provenance(tmp_path: Path) -> None:
    project = _project(tmp_path)
    _ok(_init(project))
    lock = _lock(project)
    assert validate_lock(lock)
    assert (lock["runtimeVersion"], lock["channel"]) == (VERSION, "dev")
    assert (lock["assetName"], lock["assetSha256"]) == (PAYLOAD_ASSET_NAME, None)
    assert lock["assetSha256"] != lock["manifestSha256"]
    assert lock["commitSha"] is None  # the bundled payload's Artifact manifest names no commit
    assert _ok(run_cli("status", "--project", project, "--json"))["installedVersion"] == VERSION


def test_lc_04_zip_lock_keeps_the_release_channel_and_asset_digest(tmp_path: Path) -> None:
    project = _project(tmp_path)
    low = lower_version(VERSION)
    zip_path, sha = build_fake_consumer_zip(tmp_path / "low", low)
    _ok(_init(project, "--artifact", zip_path, "--sha256", sha))
    lock = _lock(project)
    assert (lock["channel"], lock["assetName"], lock["assetSha256"], lock["commitSha"]) == ("preview", zip_path.name, sha, None)


@pytest.mark.parametrize(("manifest", "expected"), [
    ({"version": "1.0.0", "commitSha": "a" * 40}, "a" * 40),
    ({"version": "1.0.0", "commitSha": "a" * 40 + "+dirty"}, None),
    ({"version": "1.0.0"}, None),
])
def test_lc_04_lock_commit_sha_comes_from_the_artifact_manifest(manifest: dict[str, Any], expected: str | None) -> None:
    assert lock_commit_sha(manifest) == expected


def test_lc_04_init_runs_no_git_on_the_cli_checkout(tmp_path: Path) -> None:
    project = _project(tmp_path)
    # A PATH without git: init must not need it (alpha.1 read the CLI checkout's HEAD for `commitSha`).
    empty_bin = tmp_path / "no-git-bin"
    empty_bin.mkdir()
    proc = run_cli("init", "--project", project, "--agents", "claude", "--apply", "--json",
                   env={"PATH": str(empty_bin), "GIT_DIR": os.devnull})
    _ok(proc)
    assert _lock(project)["commitSha"] is None
