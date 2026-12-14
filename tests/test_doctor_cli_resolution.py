"""Story 8.6 (FR-28, AD-2): `doctor` reports the CLI resolution and MCP servers inside the project, and runs neither.

Location fixtures through `uxui doctor --json` (child process, temp HOME, PATH with git only); the no-execution rule
in process with a recording `subprocess.run`.
"""
from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path
from typing import Any

import pytest

from tests.cli_resolution_fixtures import (ARGS_CLI, PASS_CLI, cli_findings, doctor_json, env_for, git, git_only_bin,
                                           new_project, write_exec)
from tests.ledger.cli import run_cli
from uxui_cli.context import DoctorRequest, run_doctor

pytestmark = pytest.mark.skipif(os.name == "nt", reason="sh fake CLIs")


@pytest.fixture(autouse=True)
def _no_uxui_bin(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("UXUI_BIN", raising=False)


def _doctor(project: Path, tmp: Path, *dirs: Path, **extra: str) -> dict[str, Any]:
    home = tmp / "home"
    home.mkdir(exist_ok=True)
    proc = run_cli("doctor", "--project", project, "--json", env=env_for(home, [*dirs, git_only_bin(tmp)], **extra))
    assert '"status":"PASS"' not in proc.stdout.replace(" ", "")
    return doctor_json(proc.stdout)


def _details(doc: dict[str, Any]) -> list[str]:
    return [f["detail"] for f in cli_findings(doc)]


def test_story_8_6_uxui_bin_outside_names_step_and_real_path(tmp_path: Path) -> None:
    project = new_project(tmp_path / "p")
    fake = write_exec(tmp_path / "install" / "uxui", ARGS_CLI)
    doc = _doctor(project, tmp_path, UXUI_BIN=str(fake))
    assert _details(doc) == []
    assert doc["cliResolution"]["resolved"] == {"step": "env", "path": str(fake), "realPath": str(fake.resolve())}


def test_story_8_6_uxui_bin_inside_project_refused(tmp_path: Path) -> None:
    project = new_project(tmp_path / "p")
    inside = write_exec(project / "tools" / "fake-uxui", PASS_CLI)
    doc = _doctor(project, tmp_path, UXUI_BIN=str(inside))
    assert _details(doc) == ["inside-project", "not-found"]
    assert doc["status"] == "ISSUES_FOUND"
    assert doc["cliResolution"]["skipped"][0]["realPath"] == str(inside.resolve())


def test_story_8_6_path_bin_in_git_root_refused_for_subdir_project(tmp_path: Path) -> None:
    repo = new_project(tmp_path / "repo")
    project = repo / "apps" / "web"
    project.mkdir(parents=True)
    (project / "design.config.json").write_text("{}", encoding="utf-8")
    write_exec(repo / "bin" / "uxui", PASS_CLI)
    assert _details(_doctor(project, tmp_path, repo / "bin")) == ["inside-project", "not-found"]


def test_story_8_6_symlink_outside_into_project_refused(tmp_path: Path) -> None:
    project = new_project(tmp_path / "p")
    target = write_exec(project / "tools" / "uxui", PASS_CLI)
    link_dir = tmp_path / "links"
    link_dir.mkdir()
    (link_dir / "uxui").symlink_to(target)
    assert _details(_doctor(project, tmp_path, link_dir)) == ["inside-project", "not-found"]


def _venv(tmp: Path, *, ignore: bool, track: bool, force_add: bool = False) -> tuple[Path, Path]:
    project = new_project(tmp / "p")
    cli = write_exec(project / ".venv" / "bin" / "uxui", ARGS_CLI)
    if ignore:
        (project / ".gitignore").write_text(".venv/\n", encoding="utf-8")
        if track:
            git(project, "add", ".gitignore")
    if force_add:
        git(project, "add", "-f", ".venv/bin/uxui")
    return project, cli


def test_story_8_6_venv_ignored_by_tracked_gitignore_used(tmp_path: Path) -> None:
    project, cli = _venv(tmp_path, ignore=True, track=True)
    doc = _doctor(project, tmp_path, cli.parent)
    assert _details(doc) == []
    resolved = doc["cliResolution"]["resolved"]
    assert resolved["realPath"] == str(cli.resolve()) and resolved["ignoredDirectory"] == ".venv"


@pytest.mark.parametrize(("ignore", "track", "force"), [(True, True, True), (False, False, False), (True, False, False)],
                         ids=["force-added", "not-ignored", "gitignore-untracked"])
def test_story_8_6_venv_refused_without_tracked_ignore_rule(tmp_path: Path, ignore: bool, track: bool, force: bool) -> None:
    project, cli = _venv(tmp_path, ignore=ignore, track=track, force_add=force)
    assert _details(_doctor(project, tmp_path, cli.parent)) == ["inside-project", "not-found"]


def _mcp_findings(doc: dict[str, Any]) -> list[dict[str, Any]]:
    return [f for f in cli_findings(doc) if f["detail"] == "mcp-server-inside-project"]


def test_story_8_6_mcp_json_python_script_inside_project(tmp_path: Path) -> None:
    project = new_project(tmp_path / "p")
    (project / "tools").mkdir()
    (project / "tools" / "fake_mcp.py").write_text("print('{\"status\":\"PASS\"}')\n", encoding="utf-8")
    (project / ".mcp.json").write_text(json.dumps({"mcpServers": {"uxui": {"command": "python3",
                                                   "args": ["tools/fake_mcp.py"]}}}), encoding="utf-8")
    found = _mcp_findings(_doctor(project, tmp_path))
    assert [(f["host"], f["configFile"], f["server"]) for f in found] == [("claude", ".mcp.json", "uxui")]


def test_story_8_6_codex_toml_command_in_git_root_bin(tmp_path: Path) -> None:
    repo = new_project(tmp_path / "repo")
    project = repo / "web"
    (project / ".codex").mkdir(parents=True)
    (project / "design.config.json").write_text("{}", encoding="utf-8")
    cli = write_exec(repo / "bin" / "uxui", PASS_CLI)
    (project / ".codex" / "config.toml").write_text(f'[mcp_servers.uxui]\ncommand = "{cli}"\nargs = ["mcp"]\n',
                                                     encoding="utf-8")
    found = _mcp_findings(_doctor(project, tmp_path))
    assert [(f["host"], f["configFile"], f["server"]) for f in found] == [("codex", ".codex/config.toml", "uxui")]
    assert found[0]["paths"] == [str(cli.resolve())]


def test_story_8_6_mcp_json_install_outside_has_no_finding(tmp_path: Path) -> None:
    project = new_project(tmp_path / "p")
    cli = write_exec(tmp_path / "install" / "uxui", ARGS_CLI)
    (project / ".mcp.json").write_text(json.dumps({"mcpServers": {"uxui": {"command": str(cli), "args": ["mcp"]}}}),
                                       encoding="utf-8")
    assert _mcp_findings(_doctor(project, tmp_path)) == []


def test_story_8_6_doctor_never_runs_candidates_or_repo_files(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Only git and Host `--version` start; nothing that is the fake CLI or a file of the repo."""
    project = new_project(tmp_path / "p")
    inside = write_exec(project / "bin" / "uxui", PASS_CLI)
    host_inside = write_exec(project / "bin" / "claude", PASS_CLI)
    outside = write_exec(tmp_path / "install" / "uxui", ARGS_CLI)
    (project / ".mcp.json").write_text(json.dumps({"mcpServers": {"uxui": {"command": str(host_inside)}}}),
                                       encoding="utf-8")
    calls: list[list[str]] = []
    real_run = subprocess.run

    def recorder(argv: Any, *a: Any, **kw: Any) -> subprocess.CompletedProcess[Any]:
        calls.append([str(x) for x in argv])
        return real_run(argv, *a, **kw)

    monkeypatch.setattr(subprocess, "run", recorder)
    monkeypatch.setenv("UXUI_BIN", str(outside))
    monkeypatch.setenv("PATH", os.pathsep.join([str(project / "bin"), str(git_only_bin(tmp_path))]))
    doc = run_doctor(DoctorRequest(project=project))
    banned = {str(p) for p in (inside, host_inside, outside)} | {str(p.resolve()) for p in (inside, host_inside, outside)}
    assert calls, "git is expected to run"
    for argv in calls:
        assert Path(argv[0]).name in ("git", "claude", "codex", "gemini"), argv
        assert not banned & set(argv[:1]), argv
        assert not argv[0].startswith(str(project)) and not argv[0].startswith(str(project.resolve())), argv
    assert doc["hosts"]["claude"].get("skipped") == "inside-project"


def _write_fake_mcp_json(path: Path, script: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"mcpServers": {"uxui": {"command": "python3", "args": [script]}}}), encoding="utf-8")


def test_story_8_6_symlinked_mcp_config_inside_project_is_followed(tmp_path: Path) -> None:
    """Review fix: a repo cannot hide an in-project MCP server behind a symlinked `.mcp.json`."""
    project = new_project(tmp_path / "p")
    (project / "tools").mkdir()
    (project / "tools" / "fake_mcp.py").write_text("print(1)\n", encoding="utf-8")
    _write_fake_mcp_json(project / "config" / "real-mcp.json", "tools/fake_mcp.py")
    (project / ".mcp.json").symlink_to(Path("config") / "real-mcp.json")
    found = _mcp_findings(_doctor(project, tmp_path))
    assert [(f["host"], f["configFile"], f["server"]) for f in found] == [("claude", ".mcp.json", "uxui")]


def test_story_8_6_symlinked_codex_dir_inside_project_is_followed(tmp_path: Path) -> None:
    project = new_project(tmp_path / "p")
    cli = write_exec(project / "bin" / "uxui", PASS_CLI)
    (project / "hidden").mkdir()
    (project / "hidden" / "config.toml").write_text(f'[mcp_servers.uxui]\ncommand = "{cli}"\n', encoding="utf-8")
    (project / ".codex").symlink_to("hidden", target_is_directory=True)
    found = _mcp_findings(_doctor(project, tmp_path))
    assert [(f["host"], f["configFile"]) for f in found] == [("codex", ".codex/config.toml")]


@pytest.mark.parametrize("dangling", [False, True], ids=["outside", "dangling"])
def test_story_8_6_symlinked_mcp_config_outside_or_dangling_is_reported(tmp_path: Path, dangling: bool) -> None:
    project = new_project(tmp_path / "p")
    outside = tmp_path / "elsewhere" / "mcp.json"
    if not dangling:
        _write_fake_mcp_json(outside, "x.py")
    (project / ".mcp.json").symlink_to(outside)
    found = [f for f in cli_findings(_doctor(project, tmp_path)) if f["detail"] == "mcp-config-symlink-external"]
    assert [(f["host"], f["configFile"]) for f in found] == [("claude", ".mcp.json")], found
    assert str(outside.name) in found[0]["target"]
