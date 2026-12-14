"""Story 2.1a: Lock, Pin digest and Runtime tree check live in `frameworkdata`; behavior is unchanged.

Covers FR-3, FR-4, FR-7; AD-1, AD-20, AD-22.
"""
from __future__ import annotations

import ast
from pathlib import Path

import pytest

from tests.generated.workspace import git, is_git_checkout
from tests.lifecycle_parity import (
    imported_from_barrel,
    lifecycle_module,
    releases_from_fixture,
    run_script,
    script,
)
from uxui_cli import frameworkdata as fd

ROOT = Path(__file__).resolve().parents[1]
FRAMEWORKDATA = ROOT / "uxui_cli/frameworkdata"
# Functions and constants Story 2.1a moved out of lifecycle.py (alpha.1 names, leading `_` dropped).
MOVED_DEFS = frozenset({"_verify_package_manifest", "verify_installed_runtime_integrity", "_current_commit_sha"})
MOVED_CONSTANTS = frozenset({"LOCK_REL", "_UNKNOWN_COMMIT_SHA", "_MIN_SHA_LEN"})
# What lifecycle must take from the frameworkdata barrel instead (Story 2.1c: every file of the package).
BARREL_NAMES = frozenset({
    "LOCK_REL", "build_init_lock", "build_update_lock", "delete_lock", "lock_file", "manifest_sha256",
    "read_lock", "verify_package_manifest", "write_lock",
    # Story 2.3: `status` checks the Runtime against either Lock format through `verify_locked_runtime`,
    # which wraps the moved `verify_installed_runtime_integrity`.
    "verify_locked_runtime",
})
MAX_LINES = 300
MAX_CLAUDE_MD_LINES = 150

needs_git = pytest.mark.skipif(not is_git_checkout(), reason="needs a git checkout of the Framework")


def _tree() -> ast.Module:
    return lifecycle_module()


def test_story_2_1a_lifecycle_defines_no_moved_function_or_lock_constant() -> None:
    tree = _tree()
    defs = {n.name for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    assigned = {t.id for n in tree.body if isinstance(n, ast.Assign) for t in n.targets if isinstance(t, ast.Name)}
    assert not defs & MOVED_DEFS
    assert not assigned & MOVED_CONSTANTS
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            names = {a.name for a in node.names}
            assert "git_head_sha" not in names, "the Lock commit id is read by frameworkdata"
            assert not (names & BARREL_NAMES) or node.module == "frameworkdata", node.module


def test_story_2_1a_lifecycle_calls_moved_code_through_the_barrel() -> None:
    imported = imported_from_barrel(_tree(), "frameworkdata")
    assert BARREL_NAMES <= imported
    assert BARREL_NAMES <= set(fd.__all__)


def test_story_2_1a_lifecycle_writes_and_hashes_no_lock_or_manifest_itself() -> None:
    # Every Lock write and every Pin digest goes through frameworkdata (AD-20, AD-22).
    for node in ast.walk(_tree()):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            src = ast.unparse(node)
            if node.func.id in {"write_json", "load_json"}:
                assert "lock" not in src.lower(), src
            if node.func.id == "sha256_file":
                assert "MANIFEST.json" not in src, src


def test_story_2_1a_frameworkdata_files_within_limits() -> None:
    for p in sorted(FRAMEWORKDATA.glob("*.py")):
        assert len(p.read_text(encoding="utf-8").splitlines()) <= MAX_LINES, p.name
    assert len((FRAMEWORKDATA / "CLAUDE.md").read_text(encoding="utf-8").splitlines()) <= MAX_CLAUDE_MD_LINES


def test_story_2_1a_lock_builders_keep_alpha1_field_order() -> None:
    # Story 2.3 added `runtimeDigest` (the AD-20 Pin) after `manifestSha256`; alpha.1 fields keep their order.
    lock = fd.build_init_lock("4.0.0-alpha.1", hosts=["codex", "claude", "codex"], asset_name="a.zip", asset_sha256="s",
                              manifest_sha256="m", runtime_digest="d")
    assert list(lock) == [
        "schemaVersion", "runtimeVersion", "runtimeApiVersion", "originRepo", "releaseTag", "commitSha",
        "channel", "assetName", "assetSha256", "manifestSha256", "runtimeDigest", "configSchemaVersion", "adapters",
    ]
    assert list(lock["adapters"]) == ["claude", "codex"]
    new = fd.build_update_lock(lock, "4.0.0-alpha.2", channel="preview", hosts=["gemini"], asset_name="b.zip", asset_sha256="t",
                               manifest_sha256="n", runtime_digest="e")
    assert list(new) == list(lock)
    assert new["commitSha"] == lock["commitSha"] and new["adapters"] == {"gemini": {"version": "4.0.0-alpha.2", "mode": "project"}}


@needs_git
def test_story_2_1a_lock_commit_sha_is_the_given_commit_and_head_is_still_readable() -> None:
    # The parity run normalizes `commitSha` (the two sides run from different commits); check it here. Story 2.10a
    # (LC-13): the Lock records the commit it is given (the Artifact manifest's, or null), never the CLI checkout's HEAD.
    head = git(ROOT, "rev-parse", "HEAD").stdout.strip()
    lock = fd.build_init_lock("4.0.0-alpha.1", hosts=["claude"], asset_name="a.zip", asset_sha256="s", manifest_sha256="m",
                              runtime_digest="d", commit_sha=head)
    assert lock["commitSha"] == head
    assert fd.build_init_lock("4.0.0-alpha.1", hosts=["claude"], asset_name="a.zip", asset_sha256="s",
                              manifest_sha256="m", runtime_digest="d")["commitSha"] is None
    assert fd.current_commit_sha(ROOT) == head
    assert fd.current_commit_sha(ROOT.parent / "no-such-dir-uxui") == fd.UNKNOWN_COMMIT_SHA


def test_story_2_1a_command_script_reaches_the_moved_paths(tmp_path: Path, two_releases: dict) -> None:
    """init, install, update, rollback, uninstall, status, doctor (and context) on this checkout.

    The comparison with `PRE_MOVE_COMMIT` is retired (rule of `tests/lifecycle_parity/CLAUDE.md`): Story 2.12
    changed lifecycle behavior on purpose (config never written after init, no ROLLBACK_CONFIG_CONFLICT, Hosts
    and Channel from the config), which no later commit of the pre-move code shares."""
    releases = releases_from_fixture(two_releases)
    steps = script(releases)
    trusted = tuple(z for z, _ in releases.zips.values())  # Story 3.3: `context` reads only trusted Runtimes
    after = run_script(tmp_path / "after", steps, code_root=ROOT, trust_zips=trusted)
    assert [r["step"] for r in after] == [s[0] for s in steps]
    # The script reaches the paths the move touched: Lock written, Pin checked and failed, Lock deleted.
    by_step = {r["step"]: r for r in after}
    assert ".uxui/lock.json" in by_step["init apply"]["files"]
    assert by_step["status tampered"]["envelope"]["pinMatch"] is False
    assert by_step["context tampered"]["envelope"]["reasonCode"] == "PIN_MISMATCH"
    assert ".uxui/lock.json" not in by_step["uninstall apply"]["files"]
    # Story 2.3: Lock and Ownership manifest are compared in their alpha.1 form (`alpha1_format`); the
    # `schemaVersion` 2 form is tested in tests/test_lifecycle_formats.py and tests/test_lifecycle_format_upgrade.py.
