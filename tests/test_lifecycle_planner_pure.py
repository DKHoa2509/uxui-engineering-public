"""Story 2.2: the write-command planner is pure, and `classify` is the one ownership classifier (AD-6, AD-8).

Covers FR-1, FR-2, FR-8; AD-6, AD-8.
"""
from __future__ import annotations

import ast
import builtins
import io
import os
import pathlib
import subprocess
from collections import defaultdict
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

import pytest

from uxui_cli.config import build_default_config, load_schemas
from uxui_cli.context import seed_config
from uxui_cli.frameworkdata import TrustCatalog, TrustEntry, build_artifact_manifest, runtime_digest
from uxui_cli.kernel import dump_json, sha256_bytes
from uxui_cli.lifecycle import (
    ALPHA1_SEEDED_PATHS,
    MANAGED,
    MODIFIED_MANAGED,
    SEEDED,
    UNMANAGED,
    BackupSlot,
    InitOptions,
    Snapshot,
    StagedRuntime,
    TrustPolicy,
    UpdateOptions,
    classify,
    file_state_of,
    plan_init,
    plan_init_config,
    plan_rollback,
    plan_uninstall,
    plan_update,
)

ROOT = Path(__file__).resolve().parents[1]
CONFIG_REL = "design.config.json"
FAKE_ROOT = Path("/nonexistent-uxui-snapshot/web-app")  # never touched: the plan must not do IO
SKILL_REL = ".claude/skills/uxui-a/SKILL.md"
OS_FUNCS = ("open", "stat", "lstat", "listdir", "scandir", "walk", "mkdir", "makedirs", "remove", "unlink",
            "rename", "replace", "rmdir", "chmod", "utime")
OS_PATH_FUNCS = ("exists", "isfile", "isdir", "islink", "realpath", "getsize", "getmtime")
PATH_METHODS = ("open", "read_bytes", "read_text", "write_bytes", "write_text", "exists", "is_file", "is_dir",
                "is_symlink", "stat", "lstat", "iterdir", "glob", "rglob", "mkdir", "unlink", "rmdir", "resolve",
                "touch", "rename", "replace", "walk", "samefile", "readlink")
# The four alpha.1 `seeded` files plus the two other rows of the AC table.
# Story 2.2 follow-up: every snapshot captures the Lock, Ownership manifest and Transaction lock file.
# Story 2.3: no directory exists in the in-memory repo (every directory a plan creates is new).
NO_DIRS: defaultdict[str, bool] = defaultdict(bool)
# Story 2.8 added the Transaction directory ignore file.
TX_FILES = (".uxui/lock.json", ".uxui/managed-files.json", ".uxui/transactions/.lock", ".uxui/transactions/.gitignore")
SEEDED_ROWS = ("design.config.json", "governance/exceptions.json", "testing/performance-budget.json",
               "testing/support-matrix.json")


@contextmanager
def no_disk(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Patch `open`, `os`, `os.path`, `pathlib.Path` and `subprocess` to raise on any use."""
    def deny(name: str) -> Any:
        def _raise(*_a: Any, **_k: Any) -> Any:
            raise AssertionError(f"planner touched the disk: {name}")
        return _raise

    with monkeypatch.context() as m:
        m.setattr(builtins, "open", deny("open"))
        m.setattr(io, "open", deny("io.open"))
        for name in OS_FUNCS:
            m.setattr(os, name, deny(f"os.{name}"))
        for name in OS_PATH_FUNCS:
            m.setattr(os.path, name, deny(f"os.path.{name}"))
        for name in PATH_METHODS:
            if hasattr(pathlib.Path, name):  # `Path.walk` exists from Python 3.12; CI also runs 3.11
                m.setattr(pathlib.Path, name, deny(f"Path.{name}"))
        m.setattr(subprocess, "run", deny("subprocess.run"))
        m.setattr(subprocess, "Popen", deny("subprocess.Popen"))
        yield


def _states(files: dict[str, bytes | None]) -> dict[str, Any]:
    return {rel: file_state_of(rel, data) for rel, data in files.items()}


def _digest(version: str) -> str:
    """AD-20 digest of a staged tree holding only its descriptor (`_runtime` stages no other file)."""
    return runtime_digest(build_artifact_manifest(version, {}))


# Story 2.10b: both staged trees are in the catalog, so the plans are trusted.
TRUSTED = TrustPolicy(TrustCatalog(tuple(TrustEntry(v, _digest(v)) for v in ("4.0.0-alpha.1", "4.0.0-alpha.2"))), "f" * 64)


def _runtime(version: str) -> StagedRuntime:
    return StagedRuntime(version=version, manifest_sha256="a" * 64, runtime_digest=_digest(version), asset_name=f"r-{version}.zip",
                         asset_sha256="b" * 64, vendor_dir=FAKE_ROOT / "staged", projected={SKILL_REL: b"skill\n"})


def _installed_config(schemas: dict[int, dict[str, Any]]) -> dict[str, Any]:
    return build_default_config(product="web-app", owner="Owner", hosts=["claude"], channel="preview",
                                schemas=schemas)


# --- AC 2: the plan does no IO -------------------------------------------------------------------

def test_story_2_2_init_plan_on_in_memory_snapshot_does_no_io(monkeypatch: pytest.MonkeyPatch) -> None:
    schemas = load_schemas()
    stack = {"hasUi": True, "suggestedProfile": "saas-erp-crm"}
    opts = InitOptions(hosts=["claude"], detected_stack=stack, config_seed=seed_config(stack),
                       profile=None, tier="standard", owner=None, product=None, target_version="4.0.0-alpha.1",
                       channel="preview", mcp_enabled=False, apply=False, trust=TRUSTED)
    runtime = _runtime("4.0.0-alpha.1")
    absent = dict.fromkeys([SKILL_REL, "CLAUDE.md", *SEEDED_ROWS[1:], ".uxui/project-context.md", *TX_FILES])
    snap = Snapshot(root=FAKE_ROOT, files=_states(absent), dirs=NO_DIRS)
    with no_disk(monkeypatch):
        cfg_plan = plan_init_config(snap, opts, schemas)
        cfg = cfg_plan.config
        plan = plan_init(snap, opts, cfg_plan, cfg, runtime, seeded=ALPHA1_SEEDED_PATHS, commit_sha="c" * 40)
    assert plan.envelope["action"] == "init" and plan.envelope["lock"]["commitSha"] == "c" * 40
    assert {SKILL_REL, "CLAUDE.md", CONFIG_REL, *SEEDED_ROWS[1:]} <= set(plan.envelope["plannedFiles"])
    assert plan.ensure_dirs == ("src",) and plan.report_recovery


def test_story_2_2_update_rollback_uninstall_plans_do_no_io(monkeypatch: pytest.MonkeyPatch) -> None:
    schemas = load_schemas()
    cfg = _installed_config(schemas)
    lock = {"schemaVersion": 2, "runtimeVersion": "4.0.0-alpha.1", "adapters": {"claude": {}}}
    old_skill = ".claude/skills/old/SKILL.md"
    manifest = {"schemaVersion": 1, "adapterMode": "project",
                "files": {old_skill: {"sha256": sha256_bytes(b"old\n"), "owner": "framework"}}, "managedBlocks": {}}
    snap = Snapshot(root=FAKE_ROOT, config_state=file_state_of(CONFIG_REL, dump_json(cfg).encode()), config=cfg,
                    lock=lock, manifest=manifest, runtime_present=True, dirs=NO_DIRS,
                    runtime_files={"MANIFEST.json": "e" * 64},
                    files=_states({old_skill: b"old\n", "CLAUDE.md": None, ".uxui/project-context.md": None,
                                   SKILL_REL: None, **dict.fromkeys(TX_FILES),
                                   **dict.fromkeys(SEEDED_ROWS, b"{}\n")}))
    slot = BackupSlot(lock=lock, config=cfg, vendor_dir=FAKE_ROOT / "slot")
    opts = UpdateOptions(target_version=None, allow_major=False, allow_downgrade=False, channel=None, apply=False,
                         backup_slot="1-abcdef-4.0.0-alpha.1", trust=TRUSTED)
    with no_disk(monkeypatch):
        upd = plan_update(snap, _runtime("4.0.0-alpha.2"), opts, schemas)
        rb = plan_rollback(snap, slot, {SKILL_REL: b"skill\n"}, apply=False, schemas=schemas)
        un = plan_uninstall(snap, seeded=ALPHA1_SEEDED_PATHS, apply=False)
    assert upd.envelope["filesDeleted"] == [old_skill] and upd.backup is not None
    assert rb.envelope["filesDeleted"] == [old_skill]
    assert un.envelope["managedFilesToRemove"] == [old_skill] and un.envelope["vendorRemoved"] is True


def test_story_2_2_no_disk_guard_really_blocks_io(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    with no_disk(monkeypatch), pytest.raises(AssertionError, match="touched the disk"):
        (tmp_path / "x").read_bytes()


# --- AC 3: classify -------------------------------------------------------------------------------

def test_story_2_2_classify_table_managed_modified_seeded_unmanaged() -> None:
    manifest = {"files": {"a.md": {"sha256": sha256_bytes(b"A")}, "b.md": {"sha256": sha256_bytes(b"B-original")}}}
    rows = [("a.md", b"A"), ("b.md", b"B-edited"), *((rel, b"{}") for rel in SEEDED_ROWS), ("c.md", b"C")]
    got = [classify(rel, sha256_bytes(data), manifest, ALPHA1_SEEDED_PATHS) for rel, data in rows]
    assert got == [MANAGED, MODIFIED_MANAGED, SEEDED, SEEDED, SEEDED, SEEDED, UNMANAGED]


def test_story_2_2_classify_takes_seeded_from_its_parameter_not_a_hardcoded_list() -> None:
    assert classify("design.config.json", sha256_bytes(b"{}"), {"files": {}}, ()) == UNMANAGED
    assert classify("design.config.json", sha256_bytes(b"{}"), {"files": {}}, ALPHA1_SEEDED_PATHS) == SEEDED
    text = (ROOT / "uxui_cli/lifecycle/ownership_class.py").read_text(encoding="utf-8")
    assert not any(rel in text for rel in SEEDED_ROWS)


def _code_files() -> list[Path]:
    return [p for p in sorted((ROOT / "uxui_cli").rglob("*.py")) if "_data" not in p.parts]


def test_story_2_2_classify_is_the_only_code_comparing_with_the_ownership_manifest_hash() -> None:
    # `release/bundle.py` reads `sha256` of release artifacts for SHA256SUMS, not of the Ownership manifest.
    allowed = {"uxui_cli/lifecycle/ownership_class.py", "uxui_cli/release/bundle.py"}
    hits: list[str] = []
    classify_defs: list[str] = []
    for p in _code_files():
        rel = p.relative_to(ROOT).as_posix()
        for node in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
            key = None
            if isinstance(node, ast.Subscript) and isinstance(node.slice, ast.Constant):
                key = node.slice.value
            elif (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "get"
                  and node.args and isinstance(node.args[0], ast.Constant)):
                key = node.args[0].value
            if key == "sha256" and rel not in allowed:
                hits.append(f"{rel}:{node.lineno}")
            if isinstance(node, ast.FunctionDef) and node.name == "classify":
                classify_defs.append(rel)
    assert hits == []
    assert classify_defs == ["uxui_cli/lifecycle/ownership_class.py"]


def test_story_2_2_write_commands_and_planner_hash_no_file_themselves() -> None:
    for sub in ("commands", "planner"):
        for p in sorted((ROOT / "uxui_cli/lifecycle" / sub).glob("*.py")):
            assert "sha256_file" not in p.read_text(encoding="utf-8"), p.name
