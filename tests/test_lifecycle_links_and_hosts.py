"""Stories 2.12 + 2.13 together (FR-8; AD-8, AD-9; LC-11, LC-18): a Host instruction file that is an accepted
symlink (`CLAUDE.md -> AGENTS.md`) keeps its Managed block when the config's Hosts are read by `update`/`rollback`.

Story 2.12 drops the block of every manifest instruction file no configured Host reads; Story 2.13 keys that block by
the link's target. The target is read through the link, so it is kept, written once, and stays in the manifest.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import pytest

from tests.ledger.cli import run_cli
from tests.ledger.fake_release import build_fake_consumer_zip

R1_VERSION = "4.0.0-alpha.1"
R2_VERSION = "4.0.0-alpha.2"
MARKER_START = '<!-- uxui:managed:start id="uxui-core" -->'


def _ok(*argv: object) -> dict[str, Any]:
    proc = run_cli(*argv, "--json")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    return json.loads(proc.stdout)


def _blocks(project: Path) -> dict[str, Any]:
    return json.loads((project / ".uxui/managed-files.json").read_text(encoding="utf-8"))["managedBlocks"]


@pytest.mark.parametrize("agents", ["claude", "claude,codex"])
def test_story_2_12_2_13_update_and_rollback_keep_the_block_read_through_a_link(tmp_path: Path, agents: str) -> None:
    project = tmp_path / "consumer"
    project.mkdir()
    (project / "AGENTS.md").write_bytes(b"# Team\n")
    (project / "CLAUDE.md").symlink_to("AGENTS.md")
    r1_zip, r1_sha = build_fake_consumer_zip(tmp_path / "r1", R1_VERSION)
    r2_zip, r2_sha = build_fake_consumer_zip(tmp_path / "r2", R2_VERSION)
    _ok("init", "--project", project, "--agents", agents, "--artifact", r1_zip, "--sha256", r1_sha, "--apply")
    if agents != "claude":  # the user drops codex: `AGENTS.md` is still read through `CLAUDE.md`
        cfg_path = project / "design.config.json"
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        cfg["agentIntegration"]["hosts"] = ["claude"]
        cfg_path.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
    _ok("update", "--project", project, "--to", R2_VERSION, "--artifact", r2_zip, "--sha256", r2_sha, "--apply")
    assert (project / "AGENTS.md").read_text(encoding="utf-8").count(MARKER_START) == 1
    assert set(_blocks(project)) == {"AGENTS.md"}
    _ok("rollback", "--project", project, "--to", R1_VERSION, "--apply")
    assert (project / "AGENTS.md").read_text(encoding="utf-8").count(MARKER_START) == 1
    assert set(_blocks(project)) == {"AGENTS.md"}
    assert (project / "CLAUDE.md").is_symlink() and os.readlink(project / "CLAUDE.md") == "AGENTS.md"


def _link_after_init(tmp_path: Path, agents: str) -> tuple[Path, tuple[Path, str]]:
    """An Ownership manifest written while `CLAUDE.md` was a file, then the user made it a link to `AGENTS.md`."""
    project = tmp_path / "consumer"
    project.mkdir()
    (project / "AGENTS.md").write_bytes(b"# Team\n")
    r1_zip, r1_sha = build_fake_consumer_zip(tmp_path / "r1", R1_VERSION)
    r2 = build_fake_consumer_zip(tmp_path / "r2", R2_VERSION)
    _ok("init", "--project", project, "--agents", agents, "--artifact", r1_zip, "--sha256", r1_sha, "--apply")
    assert "CLAUDE.md" in _blocks(project)
    (project / "CLAUDE.md").unlink()
    (project / "CLAUDE.md").symlink_to("AGENTS.md")
    return project, r2


@pytest.mark.parametrize("agents", ["claude,codex", "claude"])
def test_story_2_13_manifest_block_keyed_by_a_path_now_a_link_maps_to_its_target(tmp_path: Path, agents: str) -> None:
    """Was `LookupError` → exit 5 `INTERNAL_ERROR` in `update`, `rollback` and `uninstall`. The entry of `CLAUDE.md`
    is read as `AGENTS.md`'s (whose own entry, if any, decides); the link is never written and leaves the manifest."""
    project, (r2_zip, r2_sha) = _link_after_init(tmp_path, agents)
    for cmd in (["update", "--project", project, "--to", R2_VERSION, "--artifact", r2_zip, "--sha256", r2_sha],
                ["uninstall", "--project", project]):
        _ok(*cmd)  # dry-run plans without error
    _ok("update", "--project", project, "--to", R2_VERSION, "--artifact", r2_zip, "--sha256", r2_sha, "--apply")
    assert (project / "AGENTS.md").read_text(encoding="utf-8").count(MARKER_START) == 1
    assert set(_blocks(project)) == {"AGENTS.md"}
    _ok("rollback", "--project", project, "--to", R1_VERSION, "--apply")
    assert set(_blocks(project)) == {"AGENTS.md"}
    _ok("uninstall", "--project", project, "--apply")
    assert MARKER_START not in (project / "AGENTS.md").read_text(encoding="utf-8")
    assert (project / "CLAUDE.md").is_symlink() and os.readlink(project / "CLAUDE.md") == "AGENTS.md"
