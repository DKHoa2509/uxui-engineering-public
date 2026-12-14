"""Story 2.13 post-fix tests (FR-8; AD-6, AD-8; LC-10, LC-17, LC-18 `fixTests`): uninstall cleanup, Backup slot
purge, alpha.1 manifests, `repair` on an uninstalled directory, and every refused instruction-file symlink.

They use flags alpha.1 lacks (`--purge-backups`, `repair`) or pass on alpha.1 too (refused symlinks), so the proof
job never runs them; the gate requires them to pass on the PR.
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

R1_VERSION = "4.0.0-alpha.1"
R2_VERSION = "4.0.0-alpha.2"
SKILL_DIR = ".claude/skills/uxui-fixture"
BACKUPS = ".uxui/transactions/backups"
MARKER_START = '<!-- uxui:managed:start id="uxui-core" -->'


def _envelope(proc: subprocess.CompletedProcess[str]) -> dict[str, Any]:
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError:
        return {"stdout": proc.stdout, "stderr": proc.stderr}


def _ok(*argv: object) -> dict[str, Any]:
    proc = run_cli(*argv, "--json")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    return _envelope(proc)


def _installed_and_updated(tmp_path: Path) -> Path:
    """A repo installed at R1 then updated to R2, so one Backup slot (of R1) exists."""
    project = tmp_path / "consumer"
    project.mkdir()
    r1_zip, r1_sha = build_fake_consumer_zip(tmp_path / "r1", R1_VERSION)
    r2_zip, r2_sha = build_fake_consumer_zip(tmp_path / "r2", R2_VERSION)
    _ok("init", "--project", project, "--agents", "claude", "--artifact", r1_zip, "--sha256", r1_sha, "--apply")
    _ok("update", "--project", project, "--to", R2_VERSION, "--artifact", r2_zip, "--sha256", r2_sha, "--apply")
    assert len(os.listdir(project / BACKUPS)) == 1
    return project


def test_LC_10_backup_slots_are_kept_by_default(tmp_path: Path) -> None:
    project = _installed_and_updated(tmp_path)
    dry = _ok("uninstall", "--project", project)
    assert dry["backupSlotsToRemove"] == [] and SKILL_DIR in dry["directoriesToRemove"]
    assert not any(p.startswith(BACKUPS) for p in dry["planOperations"]["delete"])
    env = _ok("uninstall", "--project", project, "--apply")
    assert env["backupSlotsRemoved"] == []
    assert SKILL_DIR in env["directoriesRemoved"]
    assert len(os.listdir(project / BACKUPS)) == 1 and not (project / SKILL_DIR).exists()


def test_LC_10_purge_backups_deletes_every_backup_slot(tmp_path: Path) -> None:
    project = _installed_and_updated(tmp_path)
    slot = os.listdir(project / BACKUPS)[0]
    before = sorted(str(p) for p in project.rglob("*"))
    dry = _ok("uninstall", "--project", project, "--purge-backups")
    assert sorted(str(p) for p in project.rglob("*")) == before  # dry-run writes nothing
    assert dry["backupSlotsToRemove"] == [slot]
    assert any(p.startswith(f"{BACKUPS}/{slot}/") for p in dry["planOperations"]["delete"])
    env = _ok("uninstall", "--project", project, "--apply", "--purge-backups")
    assert env["backupSlotsRemoved"] == [slot]
    assert not (project / BACKUPS).exists()
    assert not [c.name for c in (project / ".uxui/transactions").iterdir() if c.is_dir()]


def test_LC_10_directory_holding_a_customer_file_is_kept(tmp_path: Path) -> None:
    project = tmp_path / "consumer"
    project.mkdir()
    r1_zip, r1_sha = build_fake_consumer_zip(tmp_path / "r1", R1_VERSION)
    _ok("init", "--project", project, "--agents", "claude", "--artifact", r1_zip, "--sha256", r1_sha, "--apply")
    (project / SKILL_DIR / "notes.md").write_bytes(b"mine\n")
    env = _ok("uninstall", "--project", project, "--apply")
    assert (project / SKILL_DIR / "notes.md").read_bytes() == b"mine\n"
    assert not (project / SKILL_DIR / "SKILL.md").exists()
    assert not {SKILL_DIR, ".claude/skills", ".claude"} & set(env["directoriesRemoved"])
    assert "vendor" in env["directoriesRemoved"] and not (project / "vendor").exists()


def test_LC_10_alpha1_manifest_counts_projection_parents_as_framework_directories(tmp_path: Path) -> None:
    project = tmp_path / "consumer"
    project.mkdir()
    r1_zip, r1_sha = build_fake_consumer_zip(tmp_path / "r1", R1_VERSION)
    _ok("init", "--project", project, "--agents", "claude", "--artifact", r1_zip, "--sha256", r1_sha, "--apply")
    manifest_path = project / ".uxui/managed-files.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    legacy = {"adapterMode": "project", "managedBlocks": manifest["managedBlocks"],
              "files": {rel: {"sha256": meta["sha256"], "owner": "framework"} for rel, meta in manifest["files"].items()}}
    manifest_path.write_text(json.dumps(legacy, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (project / "keep").mkdir()  # empty, but not above a Projection: not the Framework's
    env = _ok("uninstall", "--project", project, "--apply")
    removed = set(env["directoriesRemoved"])
    assert {SKILL_DIR, ".claude/skills", ".claude", "vendor"} <= removed
    assert (project / "keep").is_dir() and "keep" not in removed


@pytest.mark.parametrize("apply", [True, False], ids=["apply", "plan"])
def test_LC_17_repair_on_a_subdirectory_or_uninstalled_directory_is_uninitialized(tmp_path: Path, apply: bool) -> None:
    repo = tmp_path / "repo"
    (repo / "packages" / "web").mkdir(parents=True)
    r1_zip, r1_sha = build_fake_consumer_zip(tmp_path / "r1", R1_VERSION)
    _ok("init", "--project", repo, "--agents", "claude", "--artifact", r1_zip, "--sha256", r1_sha, "--apply")
    empty = tmp_path / "empty"
    empty.mkdir()
    for target in (repo / "packages" / "web", empty):
        proc = run_cli("repair", "--project", target, *(["--apply"] if apply else []), "--json")
        env = _envelope(proc)
        assert (proc.returncode, env.get("status"), env.get("reasonCode")) == (2, "ERROR", "UNINITIALIZED"), env
        assert os.listdir(target) == []


def _link_layout(project: Path, case: str, outside: Path) -> None:
    (project / "AGENTS.md").write_bytes(b"# Team\n")
    links = {
        "outside": lambda: (project / "CLAUDE.md").symlink_to(os.path.relpath(outside, project)),
        "absolute": lambda: (project / "CLAUDE.md").symlink_to(project / "AGENTS.md"),
        "not-instruction": lambda: ((project / "README.md").write_bytes(b"x\n"),
                                    (project / "CLAUDE.md").symlink_to("README.md")),
        "chain": lambda: ((project / "GEMINI.md").symlink_to("AGENTS.md"), (project / "CLAUDE.md").symlink_to("GEMINI.md")),
        "dangling": lambda: (project / "CLAUDE.md").symlink_to("GEMINI.md"),
        "self": lambda: (project / "CLAUDE.md").symlink_to("CLAUDE.md"),
    }
    links[case]()


@pytest.mark.parametrize("case", ["outside", "absolute", "not-instruction", "chain", "dangling", "self"])
def test_LC_18_other_instruction_file_symlinks_stay_forbidden(tmp_path: Path, case: str) -> None:
    project = tmp_path / "consumer"
    project.mkdir()
    outside = tmp_path / "outside.md"
    outside.write_bytes(b"# elsewhere\n")
    _link_layout(project, case, outside)
    before = sorted(p.name for p in project.iterdir())
    r1_zip, r1_sha = build_fake_consumer_zip(tmp_path / "r1", R1_VERSION)
    proc = run_cli("init", "--project", project, "--agents", "claude,codex", "--artifact", r1_zip, "--sha256", r1_sha,
                   "--apply", "--json")
    env = _envelope(proc)
    assert (proc.returncode, env.get("reasonCode")) == (4, "SYMLINK_FORBIDDEN"), env
    assert sorted(p.name for p in project.iterdir()) == before
    assert outside.read_bytes() == b"# elsewhere\n" and (project / "AGENTS.md").read_bytes() == b"# Team\n"


def test_LC_18_update_and_uninstall_keep_the_symlink_and_one_block(tmp_path: Path) -> None:
    project = tmp_path / "consumer"
    project.mkdir()
    (project / "AGENTS.md").write_bytes(b"# Team\n")
    (project / "CLAUDE.md").symlink_to("AGENTS.md")
    r1_zip, r1_sha = build_fake_consumer_zip(tmp_path / "r1", R1_VERSION)
    r2_zip, r2_sha = build_fake_consumer_zip(tmp_path / "r2", R2_VERSION)
    dry = _ok("init", "--project", project, "--agents", "claude,codex", "--artifact", r1_zip, "--sha256", r1_sha)
    assert "CLAUDE.md" not in dry["plannedFiles"] and "AGENTS.md" in dry["plannedFiles"]
    _ok("init", "--project", project, "--agents", "claude,codex", "--artifact", r1_zip, "--sha256", r1_sha, "--apply")
    upd = _ok("update", "--project", project, "--to", R2_VERSION, "--artifact", r2_zip, "--sha256", r2_sha, "--apply")
    assert upd["instructionLinks"] == [{"path": "CLAUDE.md", "target": "AGENTS.md"}]
    assert (project / "AGENTS.md").read_text(encoding="utf-8").count(MARKER_START) == 1
    _ok("uninstall", "--project", project, "--apply")
    assert (project / "CLAUDE.md").is_symlink() and os.readlink(project / "CLAUDE.md") == "AGENTS.md"
    assert (project / "AGENTS.md").read_bytes() == b"# Team\n"


def _installed(tmp_path: Path) -> Path:
    project = tmp_path / "consumer"
    project.mkdir()
    r1_zip, r1_sha = build_fake_consumer_zip(tmp_path / "r1", R1_VERSION)
    _ok("init", "--project", project, "--agents", "claude", "--artifact", r1_zip, "--sha256", r1_sha, "--apply")
    return project


def _edit_manifest(project: Path, key: str, value: Any) -> None:
    path = project / ".uxui/managed-files.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    manifest[key] = value
    path.write_text(json.dumps(manifest), encoding="utf-8")


@pytest.mark.parametrize("kind", ["dotdot", "absolute"])
@pytest.mark.parametrize("mode", ["--apply", "--dry-run"])
def test_LC_10_manifest_directory_outside_the_project_is_refused(tmp_path: Path, kind: str, mode: str) -> None:
    project = _installed(tmp_path)
    outside = tmp_path / "outside-empty-dir"
    outside.mkdir()
    _edit_manifest(project, "directories", ["../outside-empty-dir" if kind == "dotdot" else str(outside)])
    before = sorted(p.relative_to(project).as_posix() for p in project.rglob("*"))
    proc = run_cli("uninstall", "--project", project, mode, "--json")
    assert proc.returncode == 4, proc.stdout + proc.stderr
    assert _envelope(proc)["reasonCode"] == "MALFORMED_MANIFEST"
    assert outside.is_dir() and (project / ".uxui/lock.json").is_file()
    assert sorted(p.relative_to(project).as_posix() for p in project.rglob("*")) == before


def test_LC_10_alpha1_manifest_with_a_path_outside_the_project_is_refused(tmp_path: Path) -> None:
    project = _installed(tmp_path)
    outside = tmp_path / "outside-empty-dir"
    outside.mkdir()
    _edit_manifest(project, "schemaVersion", 1)
    _edit_manifest(project, "files", {"../outside-empty-dir/x.md": {"sha256": "0" * 64}})
    proc = run_cli("uninstall", "--project", project, "--apply", "--json")
    assert proc.returncode == 4 and _envelope(proc)["reasonCode"] == "MALFORMED_MANIFEST", proc.stdout
    assert outside.is_dir()


@pytest.mark.parametrize("rel", ["../outside-empty-dir", "ABSOLUTE", "a//b", "./a", "a\\b", "C:/x", ""],
                         ids=["dotdot", "absolute", "empty-part", "dot-part", "backslash", "drive", "empty"])
def test_LC_10_cleanup_never_walks_an_unsafe_path(tmp_path: Path, rel: str) -> None:
    from uxui_cli.lifecycle import is_safe_rel, remove_empty_dirs

    project = tmp_path / "consumer"
    (project / "a" / "b").mkdir(parents=True)
    outside = tmp_path / "outside-empty-dir"
    outside.mkdir()
    rel = str(outside) if rel == "ABSOLUTE" else rel
    assert remove_empty_dirs(project, (rel,)) == []
    assert not is_safe_rel(rel)  # the same check `with_dir_entries` and `uninstall_dir_candidates` apply
    assert outside.is_dir() and (project / "a" / "b").is_dir()
