"""An apply that may not write a project path ends with `WRITE_FAILED` (exit 4), the path and what to do; the project
is as before. It is no `INTERNAL_ERROR`."""
from __future__ import annotations

import errno
import importlib
import json
import os
from pathlib import Path
from typing import Any

import pytest

from tests.lifecycle_guards.consumer import (Release, build_release, envelope, init, ok, outside_transactions, tree_state,
                                             uninstall)
from uxui_cli.kernel import UxuiError

WRITE_ERRORS_MODULE = "uxui_cli.lifecycle.write_errors"  # a package internal, loaded by name
READ_ONLY_FILE, READ_ONLY_DIR = 0o444, 0o555
needs_permissions = pytest.mark.skipif(os.name == "nt" or not hasattr(os, "geteuid") or os.geteuid() == 0,
                                       reason="needs POSIX permissions and an ordinary user")


@pytest.fixture(scope="module")
def release(tmp_path_factory: pytest.TempPathFactory) -> Release:
    return build_release(tmp_path_factory.mktemp("rel"), "4.0.0-alpha.1", new_skill=False)


def _coded_write_errors(root: Path) -> Any:
    return importlib.import_module(WRITE_ERRORS_MODULE).coded_write_errors(root)


def _refused(env: dict[str, Any], code: int, path: str) -> None:
    assert (code, env["reasonCode"], env["errnoName"]) == (4, "WRITE_FAILED", "EACCES"), env
    assert any(p == path or p.startswith(path + "/") for p in env["paths"]), env
    assert "permissions" in env["error"]


@needs_permissions
@pytest.mark.parametrize("locked", ["CLAUDE.md", ".claude/skills"])
def test_init_into_a_read_only_path(tmp_path: Path, release: Release, locked: str) -> None:
    project = tmp_path / "repo"
    (project / ".claude/skills").mkdir(parents=True)
    (project / "CLAUDE.md").write_bytes(b"# Mine\n")
    before = outside_transactions(tree_state(project))
    target = project / locked
    mode = target.stat().st_mode
    target.chmod(READ_ONLY_DIR if target.is_dir() else READ_ONLY_FILE)
    try:
        proc = init(project, release)
        _refused(envelope(proc), proc.returncode, locked)
    finally:
        target.chmod(mode)
    left = {rel: v for rel, v in outside_transactions(tree_state(project)).items() if rel not in (".uxui", "src")}
    assert left == before
    ok(init(project, release))  # control: the same command works once the path is writable


@needs_permissions
def test_read_only_project_directory(tmp_path: Path, release: Release) -> None:
    project = tmp_path / "repo"
    project.mkdir()
    project.chmod(READ_ONLY_DIR)
    try:
        proc = init(project, release)
        env = envelope(proc)
        assert (proc.returncode, env["reasonCode"]) == (4, "WRITE_FAILED"), env
    finally:
        project.chmod(0o755)
    assert list(project.iterdir()) == []


@needs_permissions
def test_uninstall_with_a_read_only_directory_keeps_the_installation(tmp_path: Path, release: Release) -> None:
    project = tmp_path / "repo"
    project.mkdir()
    ok(init(project, release))
    skill = project / ".claude/skills/uxui-fixture"
    skill.chmod(READ_ONLY_DIR)
    try:
        proc = uninstall(project)
        _refused(envelope(proc), proc.returncode, ".claude/skills/uxui-fixture")
    finally:
        skill.chmod(0o755)
    assert (project / ".uxui/lock.json").is_file() and (skill / "SKILL.md").is_file()
    ok(uninstall(project))


def test_error_names_only_project_paths(tmp_path: Path) -> None:
    for name, paths in ((str(tmp_path / "a.txt"), ["a.txt"]), (str(tmp_path.parent / "b.txt"), []), (None, [])):
        with pytest.raises(UxuiError) as caught, _coded_write_errors(tmp_path):
            raise OSError(errno.ENOSPC, "No space left on device", name)
        assert (caught.value.reason_code, caught.value.paths) == ("WRITE_FAILED", paths)
        assert json.dumps(caught.value.fields)


def test_coded_errors_pass_through(tmp_path: Path) -> None:
    with pytest.raises(UxuiError) as caught, _coded_write_errors(tmp_path):
        raise UxuiError("x", reason_code="STALE_PLAN")
    assert caught.value.reason_code == "STALE_PLAN"
