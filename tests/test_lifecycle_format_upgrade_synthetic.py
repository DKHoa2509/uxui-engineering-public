"""Story 2.3 without git history: the public counterpart of `tests/test_lifecycle_format_upgrade.py`.

That module installs the alpha.1 repo with the CLI at `PRE_MOVE_COMMIT` (`history_parity`). Here the repo is installed
by the current CLI, then its Lock and Ownership manifest are rewritten in their alpha.1 form
(`tests.lifecycle_parity.scenario.alpha1_format`: Story 2.3 fields dropped, `schemaVersion` 1). The assertions are the
same: `status` only reads the old format, `update` lists and applies the format upgrade in one Transaction, and the old
Pin must equal the installed `MANIFEST.json`.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from tests.conftest import _make_sample_web_repo
from tests.ledger.cli import run_cli
from tests.lifecycle_parity.scenario import alpha1_format
from tests.test_lifecycle_format_upgrade import (
    CLAUDE_AFTER,
    CLAUDE_BEFORE,
    EXIT_CONFLICT,
    LOCK_REL,
    MANIFEST_REL,
    SKILL_REL,
    _cli,
    _copy,
    _customer_view,
    _stats,
    _update,
    _zip,
)
from uxui_cli.frameworkdata import installed_runtime_digest, lock_errors
from uxui_cli.lifecycle import SOURCE_RUNTIME, managed_manifest_errors

ALPHA1_SEEDED = ["design.config.json", "governance/exceptions.json", "testing/performance-budget.json",
                 "testing/support-matrix.json"]


def _write_json(path: Path, value: dict) -> None:
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")


@pytest.fixture(scope="module")
def synthetic_alpha1_repo(tmp_path_factory: pytest.TempPathFactory, two_releases: dict) -> Path:
    """Repo installed by the current CLI from r1, then its Lock and Ownership manifest put in their alpha.1 form."""
    base = tmp_path_factory.mktemp("synthetic-alpha1")
    repo = _make_sample_web_repo(base / "fixture")
    (repo / "src/customer.ts").write_text("export const customer = 1;\n", encoding="utf-8", newline="\n")
    (repo / "CLAUDE.md").write_text(CLAUDE_BEFORE + CLAUDE_AFTER, encoding="utf-8", newline="\n")
    z1, s1, _ = _zip(two_releases, "r1")
    r = run_cli("init", "--project", str(repo), "--agents", "claude", "--profile", "saas-erp-crm", "--artifact", z1,
                "--sha256", s1, "--apply", "--json", cwd=base)
    assert r.returncode == 0, r.stdout + r.stderr
    for rel in (LOCK_REL, MANIFEST_REL):
        _write_json(repo / rel, alpha1_format(json.loads((repo / rel).read_text(encoding="utf-8"))))
    lock = json.loads((repo / LOCK_REL).read_text(encoding="utf-8"))
    manifest = json.loads((repo / MANIFEST_REL).read_text(encoding="utf-8"))
    assert lock["schemaVersion"] == 1 and "runtimeDigest" not in lock
    assert manifest["schemaVersion"] == 1 and "seeded" not in manifest and SKILL_REL in manifest["files"]
    return repo


def test_story_2_3_synthetic_status_reads_alpha1_lock_in_memory_and_writes_nothing(
    tmp_path: Path, synthetic_alpha1_repo: Path
) -> None:
    repo = _copy(tmp_path, synthetic_alpha1_repo)
    before = _stats(repo)
    code, env = _cli(tmp_path, "status", "--project", str(repo))
    assert code == 0 and env["pinMatch"] is True and env["runtimeIntegrityError"] is None
    assert _stats(repo) == before


def test_story_2_3_synthetic_update_dry_run_lists_the_format_upgrade(
    tmp_path: Path, synthetic_alpha1_repo: Path, two_releases: dict
) -> None:
    repo = _copy(tmp_path, synthetic_alpha1_repo)
    before = _stats(repo)
    code, env = _update(tmp_path, repo, two_releases, apply=False)
    assert code == 0, env
    assert env["formatUpgrades"] == [
        {"path": LOCK_REL, "fromSchemaVersion": 1, "toSchemaVersion": 2},
        {"path": MANIFEST_REL, "fromSchemaVersion": 1, "toSchemaVersion": 2},
    ]
    assert {LOCK_REL, MANIFEST_REL} <= set(env["planOperations"]["replace"])
    assert env["newLock"]["schemaVersion"] == 2
    assert _stats(repo) == before


def test_story_2_3_synthetic_update_apply_writes_new_formats_in_one_transaction(
    tmp_path: Path, synthetic_alpha1_repo: Path, two_releases: dict
) -> None:
    repo = _copy(tmp_path, synthetic_alpha1_repo)
    customer = _customer_view(repo)
    code, env = _update(tmp_path, repo, two_releases, apply=True)
    assert code == 0, env
    assert env["transaction"]["state"] == "COMMITTED"
    assert {LOCK_REL, MANIFEST_REL} <= set(env["planOperations"]["replace"]) and env["formatUpgrades"]
    lock = json.loads((repo / LOCK_REL).read_text(encoding="utf-8"))
    manifest = json.loads((repo / MANIFEST_REL).read_text(encoding="utf-8"))
    assert lock_errors(lock) == [] and lock["schemaVersion"] == 2
    assert lock["runtimeDigest"] == installed_runtime_digest(repo / "vendor/rulebook")
    assert managed_manifest_errors(manifest) == [] and manifest["schemaVersion"] == 2
    assert manifest["files"][SKILL_REL]["source"] == SOURCE_RUNTIME
    assert manifest["seeded"] == ALPHA1_SEEDED  # no `seeded` in the alpha.1 manifest: the alpha.1 list is carried over
    assert _customer_view(repo) == customer
    code, st = _cli(tmp_path, "status", "--project", str(repo))
    assert code == 0 and st["pinMatch"] is True and st["incompleteTransaction"] is False
    assert st["managedDrift"] == {"modified": [], "missing": []} and st["initialized"] is True
    assert not (repo / ".uxui/transactions/active.json").exists()


@pytest.mark.parametrize("apply", [False, True], ids=["dry-run", "apply"])
@pytest.mark.parametrize("tamper", ["lock-pin", "vendor-manifest"])
def test_story_2_3_synthetic_old_pin_must_equal_the_installed_manifest_json(
    apply: bool, tamper: str, tmp_path: Path, synthetic_alpha1_repo: Path, two_releases: dict
) -> None:
    repo = _copy(tmp_path, synthetic_alpha1_repo)
    if tamper == "lock-pin":
        lock = json.loads((repo / LOCK_REL).read_text(encoding="utf-8"))
        lock["manifestSha256"] = "0" * 64
        _write_json(repo / LOCK_REL, lock)
    else:
        m = repo / "vendor/rulebook/MANIFEST.json"
        m.write_bytes(m.read_bytes() + b"\n")
    before = _stats(repo)
    code, env = _update(tmp_path, repo, two_releases, apply=apply)
    assert code == EXIT_CONFLICT and env["reasonCode"] == "PIN_MISMATCH", env
    assert _stats(repo) == before
