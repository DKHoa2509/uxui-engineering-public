"""LC-10, LC-17, LC-18 regressions (Story 2.13; FR-8; AD-6, AD-8): uninstall cleans up, write commands stay on the
installed root, and `CLAUDE.md -> AGENTS.md` is accepted.

`baseline-cli` proof: only `tests.ledger` helpers and alpha.1 commands and flags (`init`, `update`, `rollback`,
`uninstall` with `--project`, `--agents`, `--artifact`, `--sha256`, `--to`, `--dry-run`, `--apply`, `--json`);
Release artifacts are fake alpha.1-format ZIPs. No `uxui_cli` import. On a1e18fb: `uninstall --apply` leaves the
empty `.claude/skills/uxui-fixture/` and `vendor/` (LC-10); a write command on an uninstalled subdirectory climbs to
the installed parent, and `uninstall` on a directory never installed exits 0 and creates `.uxui/` (LC-17); `init`
stops with `SYMLINK_FORBIDDEN` on `CLAUDE.md -> AGENTS.md` (LC-18). Each marked assertion fails there.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
from pathlib import Path
from typing import Any

import pytest

from tests.ledger.cli import run_cli
from tests.ledger.constants import finding_marker
from tests.ledger.fake_release import build_fake_consumer_zip

R1_VERSION = "4.0.0-alpha.1"
R2_VERSION = "4.0.0-alpha.2"
CUSTOMER_SETTINGS_REL = ".claude/settings.json"
MARKER_START = '<!-- uxui:managed:start id="uxui-core" -->'
UNINITIALIZED = (2, "ERROR", "UNINITIALIZED")


def _envelope(proc: subprocess.CompletedProcess[str]) -> dict[str, Any]:
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError:
        return {"stdout": proc.stdout, "stderr": proc.stderr}


def _tree(root: Path) -> dict[str, str]:
    """Every path under `root` (directories as `<dir>`, files by SHA-256)."""
    out: dict[str, str] = {}
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root).as_posix()
        out[rel] = "<dir>" if p.is_dir() and not p.is_symlink() else hashlib.sha256(p.read_bytes()).hexdigest()
    return out


def _installed(tmp_path: Path, project: Path) -> tuple[Path, str]:
    """`project` installed from the fake R1 release with Host `claude`; returns the R2 release for `update`."""
    r1_zip, r1_sha = build_fake_consumer_zip(tmp_path / "r1", R1_VERSION)
    init = run_cli("init", "--project", project, "--agents", "claude", "--artifact", r1_zip, "--sha256", r1_sha,
                   "--apply", "--json")
    assert init.returncode == 0, init.stdout + init.stderr
    return build_fake_consumer_zip(tmp_path / "r2", R2_VERSION)


def test_LC_10_uninstall_removes_the_empty_directories_the_framework_created(tmp_path: Path) -> None:
    marker = finding_marker("LC-10")
    project = tmp_path / "consumer"
    (project / ".claude").mkdir(parents=True)
    (project / CUSTOMER_SETTINGS_REL).write_bytes(b"{}\n")
    _installed(tmp_path, project)
    assert (project / ".claude/skills/uxui-fixture/SKILL.md").is_file()

    un = run_cli("uninstall", "--project", project, "--apply", "--json")
    assert un.returncode == 0, un.stdout + un.stderr
    left = {rel for rel in (".claude/skills/uxui-fixture", ".claude/skills", "vendor/rulebook", "vendor")
            if (project / rel).exists()}
    observed = (left, (project / CUSTOMER_SETTINGS_REL).read_bytes())
    assert observed == (set(), b"{}\n"), f"{marker} {observed}"


@pytest.mark.parametrize("apply", [True, False], ids=["apply", "dry-run"])
@pytest.mark.parametrize("command", ["uninstall", "update"])
def test_LC_17_write_command_on_an_uninstalled_subdirectory_never_climbs_to_the_installed_parent(
        tmp_path: Path, command: str, apply: bool) -> None:
    marker = finding_marker("LC-17")
    repo = tmp_path / "repo"
    sub = repo / "packages" / "web"
    sub.mkdir(parents=True)
    r2_zip, r2_sha = _installed(tmp_path, repo)
    before = _tree(repo)

    extra = ["--to", R2_VERSION, "--artifact", r2_zip, "--sha256", r2_sha] if command == "update" else []
    proc = run_cli(command, "--project", sub, *extra, "--apply" if apply else "--dry-run", "--json")
    env = _envelope(proc)
    observed = ((proc.returncode, env.get("status"), env.get("reasonCode")), _tree(repo) == before)
    assert observed == (UNINITIALIZED, True), f"{marker} {observed} {env}"


@pytest.mark.parametrize("apply", [True, False], ids=["apply", "dry-run"])
@pytest.mark.parametrize("command", ["uninstall", "update", "rollback"])
def test_LC_17_write_command_on_a_directory_never_installed_creates_nothing(
        tmp_path: Path, command: str, apply: bool) -> None:
    marker = finding_marker("LC-17")
    project = tmp_path / "never-installed"
    project.mkdir()
    r1_zip, r1_sha = build_fake_consumer_zip(tmp_path / "r1", R1_VERSION)
    extra = {"uninstall": [], "rollback": ["--to", R1_VERSION],
             "update": ["--to", R1_VERSION, "--artifact", r1_zip, "--sha256", r1_sha]}[command]
    proc = run_cli(command, "--project", project, *extra, "--apply" if apply else "--dry-run", "--json")
    env = _envelope(proc)
    observed = ((proc.returncode, env.get("status"), env.get("reasonCode")), sorted(os.listdir(project)))
    assert observed == (UNINITIALIZED, []), f"{marker} {observed} {env}"


def test_LC_18_init_writes_the_managed_block_once_through_a_claude_md_symlink(tmp_path: Path) -> None:
    marker = finding_marker("LC-18")
    project = tmp_path / "consumer"
    project.mkdir()
    (project / "AGENTS.md").write_bytes(b"# Team rules\n")
    (project / "CLAUDE.md").symlink_to("AGENTS.md")
    r1_zip, r1_sha = build_fake_consumer_zip(tmp_path / "r1", R1_VERSION)

    init = run_cli("init", "--project", project, "--agents", "claude,codex", "--artifact", r1_zip, "--sha256", r1_sha,
                   "--apply", "--json")
    env = _envelope(init)
    agents = (project / "AGENTS.md").read_text(encoding="utf-8")
    observed = (init.returncode, env.get("reasonCode"), env.get("instructionLinks"), agents.count(MARKER_START),
                (project / "CLAUDE.md").is_symlink() and os.readlink(project / "CLAUDE.md") == "AGENTS.md")
    assert observed == (0, None, [{"path": "CLAUDE.md", "target": "AGENTS.md"}], 1, True), f"{marker} {observed} {env}"
