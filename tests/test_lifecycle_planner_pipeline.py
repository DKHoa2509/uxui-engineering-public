"""Story 2.2: every write command runs snapshot -> pure plan -> committer; dry-run stops after the plan (AD-6).

Observed through the `lifecycle` barrel and the CLI only (AD-1: tests do not reach package internals).
The committer recovers an open Journal only while holding the lock (alpha.1 order): with the lock held
elsewhere, apply fails with `CONCURRENT_LOCK` and the Journal and repo stay byte-identical. Dry-run takes
no lock (no `.uxui/transactions/.lock`), recovers nothing and writes 0 bytes, also beside an open Journal.
The pure plan itself is covered by `tests/test_lifecycle_planner_pure.py`.

Covers FR-1, FR-2, FR-8; AD-6, AD-8.
"""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path
from typing import Any

import pytest

from tests.conftest import _make_sample_web_repo
from tests.ledger.cli import run_cli
from uxui_cli.kernel import write_json
from uxui_cli.kernel import ConflictError
from uxui_cli.lifecycle import init_project, project_lock, rollback_project, uninstall_project, update_project
from tests.frameworkdata.trust import trusting
from tests.fixtures.init_inputs import stack_inputs

COMMANDS = ("init", "install", "update", "rollback", "uninstall")
# Shorter than alpha.1's 5 s default so the held-lock case fails fast; the command itself keeps 5 s.
HOLDER_TIMEOUT_SEC = 1.0
# Envelope keys that list the paths a command creates, replaces or deletes.
LISTED_KEYS = {"init": ("plannedFiles",), "install": ("plannedFiles",), "update": ("filesWritten", "filesDeleted"),
               "rollback": ("filesWritten", "filesDeleted"), "uninstall": ("managedFilesToRemove", "managedBlocksToStrip")}
# Owned by the Transaction itself (Runtime, Lock, Ownership manifest, Journal, Backup slots), not listed per path.
TX_OWNED_PREFIXES = (".uxui/", "vendor/rulebook/")
OPEN_TX_ID = "deadbeef0001"
JOURNAL_REL = ".uxui/transactions/active.json"
PREIMAGE_DIR_REL = f".uxui/transactions/pre-{OPEN_TX_ID}"
PREIMAGE_REL = f"{PREIMAGE_DIR_REL}/design.config.json"
# The Transaction lock file: while the lock is held its byte is locked on Windows (mandatory `msvcrt.locking`),
# so `_stats` records its mtime, size and inode but not its content.
TX_LOCK_REL = ".uxui/transactions/.lock"


def _zip(rel: dict, key: str) -> tuple[Path, str, str]:
    r = rel[key]
    return Path(r["consumerZip"]), r["consumerZipSha256"], r["version"]


@pytest.fixture(scope="module")
def templates(tmp_path_factory: pytest.TempPathFactory, two_releases: dict) -> dict[str, Path]:
    """`fresh`: sample repo; `r1`: initialized at r1; `r2`: r1 updated to r2 (Backup slot of r1)."""
    base = tmp_path_factory.mktemp("planner-templates")
    fresh = _make_sample_web_repo(base / "fresh")
    r1 = _make_sample_web_repo(base / "r1")
    z1, s1, _ = _zip(two_releases, "r1")
    init_project(r1, hosts=["claude", "codex"], **stack_inputs(r1), profile="saas-erp-crm",
                 artifact_zip=z1, trust_catalog=trusting(z1), artifact_sha256=s1, apply=True)
    r2 = base / "r2" / "web-app"
    shutil.copytree(r1, r2, symlinks=True)
    z2, s2, v2 = _zip(two_releases, "r2")
    update_project(r2, artifact_zip=z2, trust_catalog=trusting(z2), artifact_sha256=s2, target_version=v2, apply=True)
    return {"fresh": fresh, "r1": r1, "r2": r2}


TEMPLATE_OF = {"init": "fresh", "install": "fresh", "update": "r1", "rollback": "r2", "uninstall": "r1"}


def _repo(tmp_path: Path, templates: dict[str, Path], command: str, *, open_journal: bool) -> Path:
    repo = tmp_path / "web-app"
    shutil.copytree(templates[TEMPLATE_OF[command]], repo, symlinks=True)
    if open_journal:
        cfg = repo / "design.config.json"
        pre = repo / PREIMAGE_REL
        pre.parent.mkdir(parents=True)
        # Story 2.6a: apply re-plans from the recovered state, so the preimage holds the config's real bytes;
        # a fresh repo has no config: the dead Transaction would have created it, so there is no preimage.
        if cfg.is_file():
            pre.write_bytes(cfg.read_bytes())
        write_json(repo / JOURNAL_REL, {"txId": OPEN_TX_ID, "kind": "update", "state": "PREPARED",
                                        "startedAt": "2026-12-12T00:00:00Z", "touchedFiles": ["design.config.json"],
                                        "hadPriorVendor": True, "vendorTouched": False})
    return repo


def _call(command: str, repo: Path, rel: dict, *, apply: bool) -> dict[str, Any]:
    z1, s1, v1 = _zip(rel, "r1")
    z2, s2, v2 = _zip(rel, "r2")
    if command == "init":
        return init_project(repo, hosts=["claude"], **stack_inputs(repo), artifact_zip=z1, trust_catalog=trusting(z1),
                            artifact_sha256=s1, apply=apply)
    if command == "install":
        return init_project(repo, hosts=["gemini"], **stack_inputs(repo), target_version=v1,
                            artifact_zip=z1, trust_catalog=trusting(z1), artifact_sha256=s1, apply=apply)
    if command == "update":
        return update_project(repo, artifact_zip=z2, trust_catalog=trusting(z2), artifact_sha256=s2, target_version=v2, apply=apply)
    if command == "rollback":
        return rollback_project(repo, to_version=v1, apply=apply)
    return uninstall_project(repo, apply=apply)


def _cli_args(command: str, repo: Path, rel: dict) -> list[str]:
    z1, s1, v1 = _zip(rel, "r1")
    z2, s2, v2 = _zip(rel, "r2")
    p = str(repo)
    return {
        "init": ["init", "--project", p, "--agents", "claude", "--artifact", str(z1), "--sha256", s1],
        "install": ["install", "--project", p, "--version", v1, "--artifact", str(z1), "--sha256", s1, "--agents", "gemini"],
        "update": ["update", "--project", p, "--to", v2, "--artifact", str(z2), "--sha256", s2],
        "rollback": ["rollback", "--project", p, "--to", v1],
        "uninstall": ["uninstall", "--project", p],
    }[command] + ["--json"]


def _hashes(repo: Path) -> dict[str, str]:
    return {p.relative_to(repo).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(repo.rglob("*")) if p.is_file()}


def _stats(repo: Path) -> dict[str, tuple[int, int, int, str]]:
    """mtime, size, inode and content hash of every path (directories too) under `repo`."""
    out: dict[str, tuple[int, int, int, str]] = {}
    for p in [repo, *sorted(repo.rglob("*"))]:
        st = p.lstat()
        rel = p.relative_to(repo).as_posix()
        digest = hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() and rel != TX_LOCK_REL else ""
        out[rel] = (st.st_mtime_ns, st.st_size, st.st_ino, digest)
    return out


# --- AC 1: lock before recovery; dry-run lists the paths and reaches no committer ----------------

@pytest.mark.parametrize("command", COMMANDS)
def test_story_2_2_apply_recovers_an_open_journal_only_inside_the_lock(
    command: str, tmp_path: Path, templates: dict[str, Path], two_releases: dict
) -> None:
    repo = _repo(tmp_path, templates, command, open_journal=True)
    with project_lock(repo, timeout_sec=HOLDER_TIMEOUT_SEC):
        before = _stats(repo)  # the holder's `.lock` file now exists
        with pytest.raises(ConflictError) as exc:
            _call(command, repo, two_releases, apply=True)
    assert exc.value.reason_code == "CONCURRENT_LOCK"
    assert _stats(repo) == before, "nothing (no recovery, no write) may happen before the lock is held"

    res = _call(command, repo, two_releases, apply=True)
    assert res["transaction"]["state"] == "COMMITTED"
    assert not (repo / JOURNAL_REL).exists() and not (repo / PREIMAGE_DIR_REL).exists()
    assert res["recovery"]["recoveredTxId"] == OPEN_TX_ID  # Story 2.6a: every command reports a recovery it ran


@pytest.mark.parametrize("command", COMMANDS)
def test_story_2_2_dry_run_envelope_lists_every_path_apply_changes(
    command: str, tmp_path: Path, templates: dict[str, Path], two_releases: dict
) -> None:
    repo = _repo(tmp_path, templates, command, open_journal=False)
    dry = _call(command, repo, two_releases, apply=False)
    assert dry["applied"] is False and "transaction" not in dry and "recovery" not in dry
    before = _hashes(repo)
    _call(command, repo, two_releases, apply=True)
    after = _hashes(repo)
    changed = {rel for rel in before.keys() | after.keys() if before.get(rel) != after.get(rel)}
    listed = {rel for key in LISTED_KEYS[command] for rel in dry[key]}
    assert {rel for rel in changed if not rel.startswith(TX_OWNED_PREFIXES)} <= listed


def test_story_2_2_dry_run_on_a_fresh_repo_creates_no_transaction_directory(
    tmp_path: Path, templates: dict[str, Path], two_releases: dict
) -> None:
    repo = _repo(tmp_path, templates, "init", open_journal=False)
    _call("init", repo, two_releases, apply=False)
    assert not (repo / ".uxui").exists()


# --- AC 4: dry-run writes 0 bytes, also beside an open Journal --------------------------------------

@pytest.mark.parametrize("open_journal", [False, True], ids=["clean", "open-journal"])
@pytest.mark.parametrize("command", COMMANDS)
def test_story_2_2_cli_dry_run_writes_zero_bytes(
    command: str, open_journal: bool, tmp_path: Path, templates: dict[str, Path], two_releases: dict
) -> None:
    repo = _repo(tmp_path, templates, command, open_journal=open_journal)
    before = _stats(repo)
    r = run_cli(*_cli_args(command, repo, two_releases), cwd=tmp_path)
    assert r.returncode == 0, r.stdout + r.stderr
    assert json.loads(r.stdout)["applied"] is False
    assert _stats(repo) == before
    if open_journal:
        assert (repo / JOURNAL_REL).is_file() and (repo / PREIMAGE_DIR_REL).is_dir()
