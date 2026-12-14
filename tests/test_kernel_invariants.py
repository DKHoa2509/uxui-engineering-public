"""Story 1.2a: `kernel` owns git subprocesses, exit codes and Reason codes; the package layout holds."""
from __future__ import annotations

from pathlib import Path

import pytest

from tests.architecture import (
    MODULE_ALIASES,
    git_subprocess_calls,
    reason_code_literals,
    self_exit_codes,
    shell_true_calls,
)
from uxui_cli.frameworkdata import is_built_payload_path
from uxui_cli.kernel import git_head_sha, is_reason_code

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "uxui_cli"
KERNEL = PKG / "kernel"
KERNEL_GIT = KERNEL / "git.py"
# CLAUDE.md size limit of a domain package (Consistency Conventions).
CLAUDE_MD_MAX_LINES = 150
# Hard size limit of a new code file (Consistency Conventions).
CODE_FILE_MAX_LINES = 300


def _package_files() -> list[Path]:
    # Built payload under uxui_cli/_data (Story 1.6a) is consumer data, not CLI code.
    return sorted(
        p for p in PKG.rglob("*.py")
        if "__pycache__" not in p.parts and not is_built_payload_path(p.relative_to(ROOT).as_posix())
    )


def _is_kernel_node(path: Path) -> bool:
    rel = path.relative_to(ROOT).as_posix()
    return path.is_relative_to(KERNEL) or MODULE_ALIASES.get(rel, ("", False))[0] == "kernel"


def test_kernel_package_layout() -> None:
    assert (KERNEL / "__init__.py").is_file()
    md = KERNEL / "CLAUDE.md"
    assert md.is_file()
    assert len(md.read_text(encoding="utf-8").splitlines()) <= CLAUDE_MD_MAX_LINES
    for p in KERNEL.glob("*.py"):
        assert len(p.read_text(encoding="utf-8").splitlines()) <= CODE_FILE_MAX_LINES, p.name


def test_kernel_barrel_exports_story_surface() -> None:
    import uxui_cli.kernel as k

    for name in ("VERSION", "UxuiError", "InvalidError", "ConflictError", "UnavailableError", "write_json",
                 "write_text", "find_repo_root", "safe_inside", "git_status_porcelain", "git_head_sha",
                 "ReasonCode", "exit_code"):
        assert name in k.__all__ and hasattr(k, name), name


def test_context_takes_find_repo_root_from_kernel() -> None:
    # Story 4.1a: the `context` package replaced `context.py`; it uses `kernel.find_repo_root` and no longer
    # re-exports it (AD-1: the repo root finder belongs to `kernel`; Story 4.1b has `mcp` take it from there).
    from uxui_cli import context

    assert not hasattr(context, "find_repo_root")
    for p in sorted((PKG / "context").glob("*.py")):
        assert "def find_repo_root" not in p.read_text(encoding="utf-8"), p.name


def test_verifier_lifecycle_main_take_find_repo_root_from_kernel() -> None:
    import ast

    from tests.lifecycle_parity import lifecycle_module

    # Story 2.1c: `lifecycle` is a package; its files are read together.
    # Story 3.1: `verifier.py` moved to `verify/run.py`.
    # Story 4.1b: `mcp_server.py` became the `mcp` package (the server resolves project roots); `main.py`
    # no longer resolves a root itself (the services do), so it may not import the finder at all.
    # The `cli` split moved `main.py` into the `cli` package: every file of both is checked under "main.py".
    cli_files = [PKG / "main.py", *sorted((PKG / "cli").rglob("*.py"))]
    for name in ("verify/run.py", "lifecycle", "main.py", "mcp/server.py"):
        if name == "lifecycle":
            tree = lifecycle_module()
        elif name == "main.py":
            tree = ast.Module(body=[s for p in cli_files for s in ast.parse(p.read_text(encoding="utf-8")).body], type_ignores=[])
        else:
            tree = ast.parse((PKG / name).read_text(encoding="utf-8"))
        sources = {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)
                   for a in n.names if a.name == "find_repo_root"}
        if name in ("main.py", "lifecycle"):
            # Story 2.13 (LC-17): the write commands act on `--project` exactly (`require_installed_root`), so
            # `lifecycle` no longer climbs to a parent and may not import the finder at all.
            assert sources <= {"kernel"}, (name, sources)
        else:
            assert sources == {"kernel"}, (name, sources)


def test_git_subprocess_only_in_kernel_git() -> None:
    offenders = {
        p.relative_to(ROOT).as_posix(): lines
        for p in _package_files()
        if p != KERNEL_GIT and (lines := git_subprocess_calls(p.read_text(encoding="utf-8")))
    }
    assert offenders == {}
    assert git_subprocess_calls(KERNEL_GIT.read_text(encoding="utf-8")) != []


def test_git_subprocess_scan_detects_violations() -> None:
    assert git_subprocess_calls('import subprocess\nsubprocess.run(["git", "status"])\n') == [2]
    assert git_subprocess_calls('from subprocess import check_output as co\nco(("/usr/bin/git", "log"))\n') == [2]
    assert git_subprocess_calls('import subprocess\nsubprocess.run(["node", "--version"])\n') == []


def test_git_subprocess_scan_closes_review_holes() -> None:
    # Epic 1 review M3: argv in a variable, module aliases, os.* process calls, shell strings.
    assert git_subprocess_calls('import subprocess\ncmd = ["git", "status"]\nsubprocess.run(cmd)\n') == [2]
    assert git_subprocess_calls('import subprocess as sp\nsp.run(("git", "log"))\n') == [2]
    assert git_subprocess_calls('from subprocess import run\nrun(["git", "log"])\n') == [2]
    assert git_subprocess_calls('import os\nos.system("git status --porcelain")\n') == [2]
    assert git_subprocess_calls('import os as o\no.popen("/usr/bin/git log")\n') == [2]
    assert git_subprocess_calls('import os\nos.execvp("git", ARGS)\n') == [2]
    assert git_subprocess_calls('from os import spawnlp\nspawnlp(0, "git", "git", "log")\n') == [2]
    assert git_subprocess_calls('import subprocess as sp\nsp.check_output("git rev-parse HEAD".split())\n') == [2]
    assert git_subprocess_calls('import os\nos.system("node x.js")\n') == []
    assert git_subprocess_calls('import shutil\nshutil.which("git")\n') == []


def test_kernel_git_uses_fixed_argv_without_shell() -> None:
    src = KERNEL_GIT.read_text(encoding="utf-8")
    assert shell_true_calls(src) == []
    assert "shell=False" in src
    assert shell_true_calls('import subprocess\nsubprocess.run("git status", shell=True)\n') == [2]


def test_kernel_git_clears_git_environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    # A GIT_DIR pointing elsewhere would make `git rev-parse` fail unless kernel.git drops it.
    monkeypatch.setenv("GIT_DIR", str(tmp_path / "elsewhere"))
    assert git_head_sha(ROOT) is not None


def test_exit_codes_only_decided_in_kernel() -> None:
    offenders = {
        p.relative_to(ROOT).as_posix(): found
        for p in _package_files()
        if not _is_kernel_node(p) and (found := self_exit_codes(p.read_text(encoding="utf-8")))
    }
    assert offenders == {}


def test_exit_code_scan_detects_violations() -> None:
    assert self_exit_codes("from x import EXIT_OK\n") != []
    assert self_exit_codes("def main():\n    return 1\n") != []
    assert self_exit_codes("def main(ok):\n    return 0 if ok else 1\n") != []
    assert self_exit_codes("class E:\n    exit_code = 4\n") != []
    assert self_exit_codes("raise E('m', exit_code=3)\n") != []
    assert self_exit_codes("d = {'exitCode': 2}\n") != []
    assert self_exit_codes("import sys\nsys.exit(2)\n") != []


def test_exit_code_scan_closes_review_holes() -> None:
    # Epic 1 review M3: SystemExit raised directly and aliases of sys.exit / os._exit.
    assert self_exit_codes("raise SystemExit(2)\n") != []
    assert self_exit_codes("raise SystemExit\n") != []
    assert self_exit_codes("from sys import exit as stop\nstop(3)\n") != []
    assert self_exit_codes("import os\nos._exit(1)\n") != []
    assert self_exit_codes("exit(4)\n") != []
    assert self_exit_codes("import sys\nsys.exit(main(sys.argv[1:]))\n") == []


def test_every_emitted_reason_code_is_in_enum() -> None:
    unknown = {
        p.relative_to(ROOT).as_posix(): [(line, c) for line, c in reason_code_literals(p.read_text(encoding="utf-8"))
                                         if not is_reason_code(c)]
        for p in _package_files()
    }
    assert {k: v for k, v in unknown.items() if v} == {}
