"""Story 8.6 (FR-28, AD-2): the Claude Code launcher `bin/uxui` walks the order and refuses a CLI inside the project.

Every fixture starts the launcher by its path in a temp project; a refused candidate prints `{"status":"PASS"}`, which
must never reach stdout. Runs under `sh` and, when present, `dash` (a strict POSIX shell).
"""
from __future__ import annotations

import os
import shutil
import subprocess
import zipfile
from pathlib import Path

import pytest

from tests.cli_resolution_fixtures import (ARGS_CLI, PASS_CLI, PASS_DOC, SYSTEM_BIN_DIRS, args_output, env_for, git,
                                           launcher_path, new_project, run_launcher, write_exec)
from uxui_cli.hosts import CLI_RESOLUTION_ORDER, LAUNCHER_EXIT, launcher_files
from uxui_cli.kernel import Status, exit_code
from uxui_cli.release import zip_deterministic

pytestmark = pytest.mark.skipif(os.name == "nt", reason="POSIX launcher and sh fake CLIs")
SHELLS = [s for s in ("/bin/sh", shutil.which("dash")) if s]
SYS = list(SYSTEM_BIN_DIRS)


@pytest.fixture(params=SHELLS, ids=lambda s: Path(s).name)
def shell(request: pytest.FixtureRequest) -> str:
    return str(request.param)


def _home(tmp: Path) -> Path:
    home = tmp / "home"
    home.mkdir(exist_ok=True)
    return home


def _refused(proc: subprocess.CompletedProcess[str], path: Path) -> None:
    assert PASS_DOC not in proc.stdout, proc
    assert "inside-project" in proc.stderr and str(path.resolve()) in proc.stderr, proc


def test_story_8_6_order_is_declared_once_and_exit_matches_reason_code() -> None:
    assert [s.step for s in CLI_RESOLUTION_ORDER] == ["env", "path", "user-bin"]
    assert LAUNCHER_EXIT == exit_code(Status.NOT_RUN, "CLI_NOT_RESOLVABLE") == 3
    text = launcher_path().read_text(encoding="utf-8")
    assert "for uxui_step in env path user_bin" in text


def test_story_8_6_launchers_carry_no_absolute_path() -> None:
    for rel in ("bin/uxui", "bin/uxui.cmd", "README.md"):
        text = (launcher_path().parents[1] / rel).read_text(encoding="utf-8")
        for bad in ("/Users/", "/home/", "C:\\", str(Path.home())):
            assert bad not in text, (rel, bad)
    assert set(launcher_files("tools/build_adapters.py")) == {"bin/uxui", "bin/uxui.cmd", "README.md"}
    readme = (launcher_path().parents[1] / "README.md").read_text(encoding="utf-8")
    assert "claude.ai" in readme and "Cowork" in readme and "UXUI_BIN" in readme


def test_story_8_6_env_passes_every_argument(tmp_path: Path, shell: str) -> None:
    project = new_project(tmp_path / "p")
    fake = write_exec(tmp_path / "install" / "uxui", ARGS_CLI)
    args = ["a b", "", "--x='q'", 'd"q', "$HOME", "*"]
    ran = run_launcher(launcher_path(), args, cwd=project, env=env_for(_home(tmp_path), SYS, UXUI_BIN=str(fake)),
                       shell=shell)
    assert (ran.returncode, ran.stdout) == (0, args_output(args)), ran


def test_story_8_6_nothing_resolves_exit_3_without_recursion(tmp_path: Path, shell: str) -> None:
    project = new_project(tmp_path / "p")
    selfdir = tmp_path / "selfbin"
    selfdir.mkdir()
    (selfdir / "uxui").symlink_to(launcher_path())  # the launcher itself on PATH
    home = _home(tmp_path)
    (home / ".local" / "bin").mkdir(parents=True)
    (home / ".local" / "bin" / "uxui").symlink_to(launcher_path())
    ran = run_launcher(launcher_path(), ["doctor"], cwd=project, env=env_for(home, [selfdir, *SYS]), shell=shell)
    assert ran.returncode == LAUNCHER_EXIT and ran.stdout == "", ran
    assert "CLI_NOT_RESOLVABLE" in ran.stderr and "UXUI_BIN" in ran.stderr and "PATH" in ran.stderr, ran


def test_story_8_6_env_inside_project_is_refused_next_step_used(tmp_path: Path, shell: str) -> None:
    project = new_project(tmp_path / "p")
    inside = write_exec(project / "tools" / "fake-uxui", PASS_CLI)
    home = _home(tmp_path)
    write_exec(home / ".local" / "bin" / "uxui", ARGS_CLI)
    ran = run_launcher(launcher_path(), ["ok"], cwd=project, env=env_for(home, SYS, UXUI_BIN=str(inside)), shell=shell)
    _refused(ran, inside)
    assert (ran.returncode, ran.stdout) == (0, args_output(["ok"])), ran


def test_story_8_6_path_bin_in_git_root_refused_from_subdir(tmp_path: Path, shell: str) -> None:
    repo = new_project(tmp_path / "repo")
    project = repo / "apps" / "web"
    project.mkdir(parents=True)
    (project / "design.config.json").write_text("{}", encoding="utf-8")
    inside = write_exec(repo / "bin" / "uxui", PASS_CLI)
    ran = run_launcher(launcher_path(), [], cwd=project, env=env_for(_home(tmp_path), [repo / "bin", *SYS]), shell=shell)
    _refused(ran, inside)
    assert ran.returncode == LAUNCHER_EXIT, ran


def test_story_8_6_symlink_outside_pointing_inside_is_refused(tmp_path: Path, shell: str) -> None:
    project = new_project(tmp_path / "p")
    target = write_exec(project / "tools" / "uxui", PASS_CLI)
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "uxui").symlink_to(target)
    ran = run_launcher(launcher_path(), [], cwd=project, env=env_for(_home(tmp_path), [outside, *SYS]), shell=shell)
    _refused(ran, target)
    assert ran.returncode == LAUNCHER_EXIT, ran


def _venv_project(tmp: Path, *, ignore: bool, track_ignore: bool = True) -> tuple[Path, Path]:
    project = new_project(tmp / "p")
    cli = write_exec(project / ".venv" / "bin" / "uxui", ARGS_CLI)
    if ignore:
        (project / ".gitignore").write_text(".venv/\n", encoding="utf-8")
        if track_ignore:
            git(project, "add", ".gitignore")
            git(project, "commit", "-q", "-m", "ignore")
    return project, cli


def test_story_8_6_venv_ignored_by_tracked_gitignore_is_used(tmp_path: Path, shell: str) -> None:
    project, cli = _venv_project(tmp_path, ignore=True)
    ran = run_launcher(launcher_path(), ["x"], cwd=project, env=env_for(_home(tmp_path), [cli.parent, *SYS]), shell=shell)
    assert (ran.returncode, ran.stdout) == (0, args_output(["x"])), ran


def test_story_8_6_venv_force_added_is_refused(tmp_path: Path, shell: str) -> None:
    project, cli = _venv_project(tmp_path, ignore=True)
    git(project, "add", "-f", ".venv/bin/uxui")
    ran = run_launcher(launcher_path(), [], cwd=project, env=env_for(_home(tmp_path), [cli.parent, *SYS]), shell=shell)
    _refused(ran, cli)
    assert ran.returncode == LAUNCHER_EXIT


@pytest.mark.parametrize("track_ignore", [False, None], ids=["gitignore-untracked", "not-ignored"])
def test_story_8_6_venv_not_ignored_by_tracked_rule_is_refused(tmp_path: Path, shell: str, track_ignore: bool | None) -> None:
    project, cli = _venv_project(tmp_path, ignore=track_ignore is not None, track_ignore=bool(track_ignore))
    ran = run_launcher(launcher_path(), [], cwd=project, env=env_for(_home(tmp_path), [cli.parent, *SYS]), shell=shell)
    _refused(ran, cli)
    assert ran.returncode == LAUNCHER_EXIT


def test_story_8_6_adapter_zip_keeps_launchers_executable(tmp_path: Path) -> None:
    out = tmp_path / "claude.zip"
    zip_deterministic(launcher_path().parents[1], out, prefix="a", executables=("bin/uxui", "bin/uxui.cmd"))
    with zipfile.ZipFile(out) as zf:
        modes = {i.filename: i.external_attr >> 16 for i in zf.infolist()}
    assert modes["a/bin/uxui"] == modes["a/bin/uxui.cmd"] == 0o100755
    assert {m for n, m in modes.items() if not n.startswith("a/bin/")} == {0o100644}
