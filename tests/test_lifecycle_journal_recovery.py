"""Story 2.7 (FR-5; AD-6, AD-7): directional recovery after a crash at each Journal state and mid Runtime copy.

The crash is the `inject_crash_stage` hook (the Journal is left as a killed process leaves it). Before `LOCK_WRITTEN`
recovery goes back to the preimages: the repo outside `.uxui/` equals the state before the Transaction, byte for
byte. From `LOCK_WRITTEN` on it goes forward and only cleans up. Either way no `pre-*` or `runtime-*` directory is
left under `.uxui/transactions/`. Read-only files: errors are collected, the Runtime and the other files are
restored, permissions on disk are kept.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import stat
from pathlib import Path
from typing import Any

import pytest

from tests.conftest import _make_sample_web_repo
from tests.ledger.cli import run_cli
from uxui_cli.frameworkdata import OPEN_JOURNAL_REL, has_open_journal
from uxui_cli.kernel import load_json
from uxui_cli.lifecycle import (
    CRASH_MID_RUNTIME_COPY,
    JOURNAL_STATES,
    SEEDED_ALLOWLIST,
    init_project,
    recover_incomplete_transaction,
    uninstall_project,
    update_project,
)
from uxui_cli.context import project_status
from tests.frameworkdata.trust import trusting
from tests.fixtures.init_inputs import stack_inputs

R1, R2 = "4.0.0-alpha.1", "4.0.0-alpha.2"
TX_DIR_REL = ".uxui/transactions"
CUSTOMER_FILES = ("src/index.html", "src/app.css", "README.md")
FORWARD_STATES = ("LOCK_WRITTEN", "COMMITTED")
CRASH_POINTS = (*JOURNAL_STATES, CRASH_MID_RUNTIME_COPY)
needs_unprivileged = pytest.mark.skipif(hasattr(os, "geteuid") and os.geteuid() == 0, reason="root ignores 0444")


def _init(base: Path, rel: dict, *, apply: bool = True, **kw: Any) -> Path:
    repo = base if (base / "src").is_dir() else _make_sample_web_repo(base)
    (repo / "README.md").write_bytes(b"# customer\n")
    init_project(repo, **stack_inputs(repo), hosts=["claude"], artifact_zip=Path(rel["r1"]["consumerZip"]), trust_catalog=trusting(Path(rel["r1"]["consumerZip"])),
                 artifact_sha256=rel["r1"]["consumerZipSha256"], apply=apply, **kw)
    return repo


def _update(repo: Path, rel: dict, **kw: Any) -> dict[str, Any]:
    return update_project(repo, artifact_zip=Path(rel["r2"]["consumerZip"]), trust_catalog=trusting(Path(rel["r2"]["consumerZip"])), artifact_sha256=rel["r2"]["consumerZipSha256"],
                          target_version=R2, apply=True, **kw)


def _state(repo: Path) -> dict[str, str]:
    """Every file and directory outside `.uxui/transactions/` (directories as `dir`)."""
    out = {}
    for p in sorted(repo.rglob("*")):
        rel = p.relative_to(repo).as_posix()
        if rel == TX_DIR_REL or rel.startswith(TX_DIR_REL + "/"):
            continue
        out[rel] = "dir" if p.is_dir() else hashlib.sha256(p.read_bytes()).hexdigest()
    return out


def _work_dirs(repo: Path) -> list[str]:
    tx = repo / TX_DIR_REL
    return sorted(p.name for p in tx.iterdir() if p.name.startswith(("pre-", "runtime-", "vendor-pre-"))) if tx.is_dir() else []


def _customer(repo: Path) -> dict[str, bytes]:
    return {rel: (repo / rel).read_bytes() for rel in CUSTOMER_FILES}


def _runtime_version(repo: Path) -> str | None:
    manifest = repo / "vendor/rulebook/MANIFEST.json"
    return load_json(manifest)["version"] if manifest.is_file() else None


@pytest.mark.parametrize("stage", CRASH_POINTS)
def test_story_2_7_update_crash_recovers_in_the_right_direction(stage: str, tmp_path: Path, two_releases: dict) -> None:
    repo = _init(tmp_path / "a", two_releases)
    before, customer = _state(repo), _customer(repo)
    with pytest.raises(RuntimeError, match="Injected crash"):
        _update(repo, two_releases, inject_crash_stage=stage)
    assert has_open_journal(repo)
    next_cmd = tmp_path / "b"
    shutil.copytree(repo, next_cmd, symlinks=True)

    # The Trust catalog a write command running this recovery is given (AD-4): since Epic 8 changed the Skills, r2's
    # (built from the R1 release commit, Story 9.1) differ from r1's, and only a trusted r2 tree proves its bytes.
    report = recover_incomplete_transaction(repo, digests=trusting(Path(two_releases["r2"]["consumerZip"])).digests)
    assert report is not None and report["previousState"] == (stage if stage in JOURNAL_STATES else "PREIMAGES_SAVED")
    forward = stage in FORWARD_STATES
    assert report["direction"] == ("forward" if forward else "backward")
    if forward:
        st = project_status(repo)
        assert (st["installedVersion"], st["pinMatch"], _runtime_version(repo)) == (R2, True, R2)
    else:
        assert _state(repo) == before, "backward recovery did not bring back the repo as it was"
    assert _customer(repo) == customer
    assert not has_open_journal(repo) and _work_dirs(repo) == []

    env = _update(next_cmd, two_releases)  # the next write command recovers under the lock, then commits
    assert env["recovery"]["direction"] == report["direction"] and env["transaction"]["state"] == "COMMITTED"
    assert _customer(next_cmd) == customer and _work_dirs(next_cmd) == [] and not has_open_journal(next_cmd)


@pytest.mark.parametrize("stage", ["PREIMAGES_SAVED", CRASH_MID_RUNTIME_COPY, "RUNTIME_SWAPPED", "FILES_WRITTEN"])
def test_story_2_7_fresh_init_crash_goes_back_to_the_bare_repo(stage: str, tmp_path: Path, two_releases: dict) -> None:
    repo = _make_sample_web_repo(tmp_path)
    (repo / "README.md").write_bytes(b"# customer\n")
    before = _state(repo)
    with pytest.raises(RuntimeError, match="Injected crash"):
        _init(repo, two_releases, inject_crash_stage=stage)
    # The catalog `init` was given (it trusts r1) is the one the console entry point passes to recovery (AD-4);
    # before the Lock is written, only a trusted Runtime tree proves which created files the Framework wrote.
    report = recover_incomplete_transaction(repo, digests=trusting(Path(two_releases["r1"]["consumerZip"])).digests)
    assert report is not None and report["direction"] == "backward"
    after = {k: v for k, v in _state(repo).items() if k != ".uxui"}
    # Epic 2 review HIGH 1: the config and the `seeded` drafts are user files once written and no record proves the
    # Framework wrote these bytes (no Ownership manifest yet), so they are kept and reported; nothing else is left.
    left = {k for k, v in after.items() if k not in before and v != "dir"}
    assert left == set(report["kept"]) and left <= {"design.config.json", *SEEDED_ALLOWLIST}, report
    assert {k: after[k] for k in before} == before and _work_dirs(repo) == [] and not has_open_journal(repo)


@pytest.mark.parametrize("stage", ["RUNTIME_SWAPPED", "FILES_WRITTEN", "LOCK_WRITTEN"])
def test_story_2_7_uninstall_crash_recovers_the_removed_runtime(stage: str, tmp_path: Path, two_releases: dict) -> None:
    repo = _init(tmp_path, two_releases)
    before, customer = _state(repo), _customer(repo)
    with pytest.raises(RuntimeError, match="Injected crash"):
        uninstall_project(repo, apply=True, inject_crash_stage=stage)
    report = recover_incomplete_transaction(repo)
    assert report is not None
    if stage == "LOCK_WRITTEN":
        assert report["direction"] == "forward" and not (repo / "vendor/rulebook").exists()
    else:
        assert report["direction"] == "backward" and _state(repo) == before
    assert _customer(repo) == customer and _work_dirs(repo) == []


@needs_unprivileged
def test_story_2_7_read_only_file_does_not_stop_recovery_and_errors_are_collected(
    tmp_path: Path, two_releases: dict
) -> None:
    repo = _init(tmp_path, two_releases)
    before = _state(repo)
    claude_md = repo / "CLAUDE.md"
    original = claude_md.read_bytes()
    with pytest.raises(RuntimeError, match="Injected crash"):
        _update(repo, two_releases, inject_crash_stage="RUNTIME_SWAPPED")
    journal = load_json(repo / OPEN_JOURNAL_REL)
    assert journal["state"] == "RUNTIME_SWAPPED" and "CLAUDE.md" in journal["replacedFiles"]
    assert _runtime_version(repo) == R2
    # The dead process had already rewritten CLAUDE.md's Managed block; then the user made it read-only.
    end = b'<!-- uxui:managed:end id="uxui-core" -->'
    claude_md.write_bytes(original.replace(end, b"half-written\n" + end))
    claude_md.chmod(0o444)
    try:
        r2 = two_releases["r2"]
        proc = run_cli("update", "--project", repo, "--to", R2, "--artifact", r2["consumerZip"],
                       "--sha256", r2["consumerZipSha256"], "--apply", "--json")
        env = json.loads(proc.stdout)
        assert (proc.returncode, env["reasonCode"]) == (4, "INCOMPLETE_TRANSACTION"), env
        assert [e["path"] for e in env["recoveryErrors"]] == ["CLAUDE.md"] and env["paths"] == ["CLAUDE.md"]
        assert _runtime_version(repo) == R1, "the Runtime must be restored first, whatever fails later"
        other = {k: v for k, v in _state(repo).items() if k != "CLAUDE.md"}
        assert other == {k: v for k, v in before.items() if k != "CLAUDE.md"}, "the other files were not restored"
        assert has_open_journal(repo), "the Journal stays until every file is restored"
    finally:
        claude_md.chmod(0o640)
    report = recover_incomplete_transaction(repo)
    assert report is not None and report["direction"] == "backward"
    assert claude_md.read_bytes() == original
    if os.name != "nt":  # Windows has only the read-only flag
        assert stat.S_IMODE(claude_md.stat().st_mode) == 0o640, "the restored file took the preimage's permissions"
    assert _state(repo) == before and _work_dirs(repo) == []


def test_story_2_7_restored_file_keeps_permissions_on_disk(tmp_path: Path, two_releases: dict) -> None:
    repo = _init(tmp_path, two_releases)
    cfg = repo / "CLAUDE.md"  # Story 2.12: `update` no longer writes design.config.json; its Managed block it does
    original = cfg.read_bytes()
    with pytest.raises(RuntimeError, match="Injected crash"):
        _update(repo, two_releases, inject_crash_stage="FILES_WRITTEN")
    assert cfg.read_bytes() != original
    cfg.chmod(0o600)
    recover_incomplete_transaction(repo)
    assert cfg.read_bytes() == original
    if os.name != "nt":
        assert stat.S_IMODE(cfg.stat().st_mode) == 0o600

