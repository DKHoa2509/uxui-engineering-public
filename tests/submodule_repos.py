"""Git repositories with submodules, a sparse checkout or a shallow history, for the Scope tests."""
from __future__ import annotations

import subprocess
from pathlib import Path

from tests.sweep_repos import write

GIT_TIMEOUT_SEC = 120
# `git submodule` with a local path needs the file protocol (off by default since git 2.38.1).
# A clone keeps LF, whatever the machine says (Windows: `core.autocrlf=true`): the installed Runtime is pinned by its bytes.
_OPTIONS = ("-c", "protocol.file.allow=always", "-c", "core.autocrlf=false", "-c", "user.name=t",
            "-c", "user.email=t@example.invalid")


def git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", *_OPTIONS, *args], cwd=cwd, check=True, capture_output=True, encoding="utf-8",
                          timeout=GIT_TIMEOUT_SEC).stdout.strip()


def commit(repo: Path, message: str = "change") -> str:
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", message)
    return git(repo, "rev-parse", "HEAD")


def new_repo(path: Path, files: dict[str, str]) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    write(path, files)
    git(path, "init", "-q", "-b", "main")
    commit(path, "base")
    return path


def add_submodule(repo: Path, source: Path, rel: str) -> Path:
    git(repo, "submodule", "add", "-q", source.as_uri(), rel)
    return repo / rel
