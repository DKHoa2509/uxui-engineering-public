"""Git repositories of the Story 3.5 Scope tests (`tests/test_verify_scope_*.py`): a staged Reference consumer
committed into a git repo, and an in-process `uxui verify` / MCP `uxui_verify` call that returns the Envelope.

Git runs here as a child of the test (no `uxui_cli` frame), so the exec guard of the verify test modules does not
record it; only the git calls `uxui verify` makes are checked against `kernel/git.py`.
"""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest

from uxui_cli import mcp
from uxui_cli.main import main

# A raw color: `FND-001` in a CSS file of the App scope (the Story 3.5 AC text).
RAW_COLOR_CSS = ".bad{color:#ff0000}\n"
CLEAN_EDIT = "\n/* reviewed */\n"
_COMMIT_IDENTITY = ("-c", "user.name=t", "-c", "user.email=t@example.invalid")


def git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, encoding="utf-8").stdout.strip()


def commit_all(repo: Path, message: str = "base") -> str:
    git(repo, "add", "-A")
    git(repo, *_COMMIT_IDENTITY, "commit", "-qm", message)
    return git(repo, "rev-parse", "HEAD")


def committed_copy(consumer: Path, dest: Path, *, project: str = ".") -> tuple[Path, Path]:
    """(git root, project root): `consumer` copied to `dest/<project>`, `dest` a git repo with one commit."""
    root = dest / project
    shutil.copytree(consumer, root)
    git(dest, "init", "-q")
    commit_all(dest)
    return dest, root


def append(path: Path, text: str) -> None:
    path.write_text((path.read_text(encoding="utf-8") if path.exists() else "") + text, encoding="utf-8")


def verify_env(capsys: pytest.CaptureFixture[str], project: Path, *argv: str) -> tuple[int, dict[str, Any]]:
    code = main(["verify", "--project", str(project), *argv, "--json"])
    env: dict[str, Any] = json.loads(capsys.readouterr().out)
    assert env["exitCode"] == code, env
    return code, env


def mcp_verify_env(project: Path, **args: Any) -> dict[str, Any]:
    """The whole Envelope (alpha.13: the tool's default is the summary)."""
    payload, _is_error = mcp.UxuiMcpServer(project)._call_tool("uxui_verify", {"part": "full", **args})
    return payload
