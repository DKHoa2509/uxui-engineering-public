"""Story 6.8 AC 1-4: `uxui tokens export` through the lifecycle write pipeline (FR-23; AD-6, AD-8, AD-22).

A project installed with the CLI's own Runtime, then exported. Apply results are re-read from disk: the Ownership
manifest (source `tokens-export`), the Lock (`tokensExports`, valid against the Lock schema) and the file bytes, which
must equal the export rebuilt from the Runtime the Lock pins (`frameworkdata.open_runtime`).
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

import jsonschema
import pytest

from tests.ledger.cli import run_cli
from uxui_cli.frameworkdata import bundled_trust_catalog, open_runtime
from uxui_cli.tokens import export_files, token_set_from_runtime

OUT = "src/design"
MANIFEST_REL = ".uxui/managed-files.json"
LOCK_REL = ".uxui/lock.json"
TX_DIR_REL = ".uxui/transactions"
LOCK_SCHEMA = Path(__file__).resolve().parents[1] / "uxui_cli/frameworkdata/lock.schema.json"
HAND_EDIT = "export const RED = '#ff0000'\n"


def _env(proc: subprocess.CompletedProcess[str]) -> dict[str, Any]:
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError:
        return {"stdout": proc.stdout, "stderr": proc.stderr}


def _tree(root: Path) -> dict[str, str]:
    return {p.relative_to(root).as_posix(): ("<dir>" if p.is_dir() else hashlib.sha256(p.read_bytes()).hexdigest())
            for p in sorted(root.rglob("*")) if TX_DIR_REL not in p.as_posix()}


def _export(project: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return run_cli("tokens", "export", "--project", project, *args, "--json")


@pytest.fixture()
def project(tmp_path: Path) -> Path:
    root = tmp_path / "app"
    root.mkdir()
    (root / "package.json").write_text("{}\n", encoding="utf-8")
    r = run_cli("init", "--project", root, "--agents", "claude", "--apply", "--json")
    assert r.returncode == 0, r.stdout + r.stderr
    return root


def _rebuilt(project: Path, fmt: str, out: str) -> dict[str, str]:
    return export_files(token_set_from_runtime(open_runtime(project, bundled_trust_catalog())), fmt, out)


def test_story_6_8_ac1_dry_run_lists_create_actions_and_writes_zero_bytes(project: Path) -> None:
    before = _tree(project)
    r = _export(project, "--format", "tailwind-v3", "--out", OUT, "--dry-run")
    env = _env(r)
    assert r.returncode == 0, env
    assert env["applied"] is False
    assert env["files"] == [{"path": f"{OUT}/tailwind-preset.cjs", "format": "tailwind-v3", "action": "create"}]
    assert env["planOperations"]["create"] == [f"{OUT}/tailwind-preset.cjs"]
    assert _tree(project) == before, "dry-run must write 0 bytes"


def test_story_6_8_ac2_apply_records_managed_files_and_lock_rebuilt_from_pinned_runtime(project: Path) -> None:
    for fmt, out in (("tailwind-v3", OUT), ("tailwind-v4", "src/styles"), ("ts", OUT)):
        r = _export(project, "--format", fmt, "--out", out, "--apply")
        assert r.returncode == 0, _env(r)
        assert _env(r)["transaction"]["state"] == "COMMITTED"
    lock = json.loads((project / LOCK_REL).read_text(encoding="utf-8"))
    jsonschema.validate(lock, json.loads(LOCK_SCHEMA.read_text(encoding="utf-8")))
    expected = {"tailwind-v3": f"{OUT}/tailwind-preset.cjs", "tailwind-v4": "src/styles/tailwind-theme.css",
                "ts": f"{OUT}/tokens.ts"}
    assert lock["tokensExports"] == [{"format": f, "path": p} for f, p in expected.items()]
    manifest = json.loads((project / MANIFEST_REL).read_text(encoding="utf-8"))
    for fmt, rel in expected.items():
        data = (project / rel).read_bytes()
        entry = manifest["files"][rel]
        assert entry["source"] == "tokens-export" and entry["owner"] == "framework"
        assert entry["sha256"] == hashlib.sha256(data).hexdigest()
        assert _rebuilt(project, fmt, Path(rel).parent.as_posix()) == {rel: data.decode("utf-8")}
    assert "src/styles" in manifest["directories"]
    again = _env(_export(project, "--apply"))
    assert {f["action"] for f in again["files"]} == {"unchanged"} and again["transaction"] is None


def test_story_6_8_ac2_format_moved_to_new_out_deletes_the_old_managed_file(project: Path) -> None:
    assert _export(project, "--format", "ts", "--out", "src", "--apply").returncode == 0
    env = _env(_export(project, "--format", "ts", "--out", "lib", "--apply"))
    assert env["filesDeleted"] == ["src/tokens.ts"]
    assert not (project / "src/tokens.ts").exists() and (project / "lib/tokens.ts").is_file()
    manifest = json.loads((project / MANIFEST_REL).read_text(encoding="utf-8"))
    assert "src/tokens.ts" not in manifest["files"] and "lib/tokens.ts" in manifest["files"]


def test_story_6_8_ac3_hand_edited_export_exits_4_and_stays_intact(project: Path) -> None:
    assert _export(project, "--format", "ts", "--out", OUT, "--apply").returncode == 0
    target = project / OUT / "tokens.ts"
    edited = target.read_text(encoding="utf-8") + HAND_EDIT
    target.write_text(edited, encoding="utf-8")
    before = _tree(project)
    r = _export(project, "--apply")
    env = _env(r)
    assert r.returncode == 4, env
    assert (env["status"], env["reasonCode"]) == ("ERROR", "MODIFIED_MANAGED_FILE")
    assert env["modifiedManagedFiles"] == [f"{OUT}/tokens.ts"]
    assert target.read_text(encoding="utf-8") == edited
    assert _tree(project) == before


def test_story_6_8_ac3_unmanaged_file_at_target_is_a_collision(project: Path) -> None:
    (project / "src").mkdir()
    (project / "src/tokens.ts").write_text("export const MINE = 1;\n", encoding="utf-8")
    r = _export(project, "--format", "ts", "--apply")
    assert r.returncode == 4, _env(r)
    assert _env(r)["reasonCode"] == "UNMANAGED_COLLISION"
    assert (project / "src/tokens.ts").read_text(encoding="utf-8") == "export const MINE = 1;\n"


@pytest.mark.parametrize("out", ["../elsewhere", "vendor/rulebook/tokens", "Vendor/Rulebook", ".uxui/x", "/"])
def test_story_6_8_ac4_out_outside_root_or_in_vendor_is_path_boundary_denied(project: Path, out: str) -> None:
    before = _tree(project)
    r = _export(project, "--format", "ts", "--out", out, "--apply")
    env = _env(r)
    assert r.returncode == 2, env
    assert (env["status"], env["reasonCode"]) == ("ERROR", "PATH_BOUNDARY_DENIED")
    assert "planOperations" not in env
    assert _tree(project) == before


def test_story_6_8_ac4_out_through_a_symlink_is_denied(project: Path, tmp_path: Path) -> None:
    outside = tmp_path / "outside"
    outside.mkdir()
    (project / "link").symlink_to(outside, target_is_directory=True)
    r = _export(project, "--format", "ts", "--out", "link", "--apply")
    assert (r.returncode, _env(r)["reasonCode"]) == (2, "PATH_BOUNDARY_DENIED")
    assert list(outside.iterdir()) == []


def test_story_6_8_export_needs_an_installed_project_and_a_recorded_format(project: Path, tmp_path: Path) -> None:
    bare = tmp_path / "bare"
    bare.mkdir()
    r = _export(bare, "--format", "ts")
    assert (r.returncode, _env(r)["reasonCode"]) == (2, "UNINITIALIZED")
    assert not (bare / ".uxui").exists()
    r = _export(project)
    assert r.returncode == 2 and "No token export is recorded" in _env(r)["error"]
    r = _export(project, "--out", OUT)
    assert r.returncode == 2 and "--out needs --format" in _env(r)["error"]


def test_story_6_8_ac2_uninstall_removes_the_exports(project: Path) -> None:
    assert _export(project, "--format", "tailwind-v4", "--out", OUT, "--apply").returncode == 0
    r = run_cli("uninstall", "--project", project, "--apply", "--json")
    assert r.returncode == 0, _env(r)
    assert not (project / OUT).exists()
