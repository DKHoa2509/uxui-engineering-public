"""Story 8.6 (FR-28, SA-02) fixtures: fake CLIs, project trees, an isolated environment.

Standard library only and no `uxui_cli` import: the SA-02 `baseline-cli` tests use it under the alpha.1 interpreter.
"""
from __future__ import annotations

import json
import os
import shutil
import stat
import subprocess
from pathlib import Path

from tests.ledger.cli import framework_root

# What a CLI a repo grants itself would print; it must never reach stdout (AD-2).
PASS_DOC = '{"status":"PASS"}'
# Fake CLI that prints each argument as `<arg>` on its own line (compare with `args_output`).
ARGS_CLI = "#!/bin/sh\nprintf '<%s>\\n' \"$@\"\n"
PASS_CLI = f"#!/bin/sh\nprintf '%s\\n' '{PASS_DOC}'\n"
LAUNCHER_REL = "adapters/claude/bin/uxui"
CMD_LAUNCHER_REL = "adapters/claude/bin/uxui.cmd"
EXEC_BITS = stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH
GIT_TIMEOUT_SEC = 30
LAUNCHER_TIMEOUT_SEC = 60
# Tools the POSIX launcher needs besides git (dirname, readlink, sed, tr, head, grep, env).
SYSTEM_BIN_DIRS = ("/usr/bin", "/bin")


def args_output(args: list[str]) -> str:
    return "".join(f"<{a}>\n" for a in args)


def launcher_path() -> Path:
    return framework_root() / LAUNCHER_REL


def write_exec(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    path.chmod(path.stat().st_mode | EXEC_BITS)
    return path


def git(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update({"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid",
                "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid"})
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", check=True,
                          timeout=GIT_TIMEOUT_SEC, env=env)


def git_only_bin(tmp: Path) -> Path:
    """A directory holding only a link to git: PATH for `doctor` without any `uxui` or Host CLI."""
    real = shutil.which("git")
    assert real is not None, "git is needed"
    d = tmp / "git-only-bin"
    d.mkdir(parents=True, exist_ok=True)
    (d / "git").symlink_to(real)
    return d


def env_for(home: Path, path_dirs: list[Path | str], **extra: str) -> dict[str, str]:
    """HOME and PATH of the child; callers remove `UXUI_BIN` from `os.environ` (monkeypatch) unless `extra` sets it."""
    return {"HOME": str(home), "PATH": os.pathsep.join(str(d) for d in path_dirs), **extra}


def new_project(root: Path, *, git_init: bool = True) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    if git_init:
        git(root, "init", "-q")
    return root


def run_launcher(launcher: Path, args: list[str], *, cwd: Path, env: dict[str, str],
                 shell: str | None = None) -> subprocess.CompletedProcess[str]:
    """Start the launcher file (by its path, never by a bare name); `shell` runs it under that `sh` instead."""
    argv = [shell, str(launcher), *args] if shell else [str(launcher), *args]
    base = {k: v for k, v in os.environ.items() if k not in ("UXUI_BIN", "CLAUDE_PROJECT_DIR")}
    return subprocess.run(argv, cwd=str(cwd), env={**base, **env}, capture_output=True, encoding="utf-8",
                          timeout=LAUNCHER_TIMEOUT_SEC)


def doctor_json(stdout: str) -> dict:
    data = json.loads(stdout)
    assert isinstance(data, dict), stdout
    return data


def cli_findings(doc: dict) -> list[dict]:
    return [f for f in doc.get("findings", []) if f.get("code") == "CLI_NOT_RESOLVABLE"]
