"""Run the CLI of a pre-story commit and of the story commit on the same inputs (Epic 1 review M4).

Stories 1.2a, 1.2b, 1.2c and 1.6b claimed «same output before and after the story». Each side is a
clone of this repository checked out at one commit; both sides get the same Consumer repo fixture and
the same arguments, through `tests.ledger.cli.run_cli`. Only the values listed in `VOLATILE_KEYS`,
the absolute paths of the two sides, and the Markdown file count of `verify --package` (which counts
the side's own tree, see `markdown_delta`) are normalized; everything else must be equal.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

from tests.conftest import _make_sample_web_repo
from tests.generated.workspace import ROOT, git
from tests.ledger.cli import clone_framework, run_cli

# (commit before the story, story commit) per story, as full ids. Each pre-story commit is the story commit's parent.
F969205 = "f969205e36ea8f513799bb402f4978b6e54ed717"  # merge before Story 1.2a
S_1_2A = "9272127f60d7f2b9a3fd0af34e4b47eec7653115"
S_1_2B = "b06ed5c1ce615a4564c331297aac6559a08fc859"
S_1_2C = "47f6b3f73f1e1cef7e0d6b75da6ef32be824343c"
F5606DD = "f5606dd9eb74ae8014c7e65536ea5d2971965690"  # parent of Story 1.6b
S_1_6B = "726d90c9015fbf273c5a16cc77b76300df9261d6"
STORY_COMMITS: dict[str, tuple[str, str]] = {
    "1.2a": (F969205, S_1_2A),
    "1.2b": (S_1_2A, S_1_2B),
    "1.2c": (S_1_2B, S_1_2C),
    "1.6b": (F5606DD, S_1_6B),
}
# Stories from 1.6a on read Framework data from the untracked `uxui_cli/_data` payload, built per side.
PAYLOAD_GENERATOR = "tools/build_runtime_payload.py"
# Envelope keys that differ between two runs of the same code (time, run id) or between two checkouts
# of different commits (`commitSha` of the Lock preview names the side's own HEAD).
VOLATILE_KEYS = frozenset({"timestamp", "generatedAt", "runId", "commitSha"})
PLACEHOLDER = "<volatile>"
# Story 3.2 (AD-2): `environment.os` is read without starting `uname`/`file`, a shorter label than the
# `platform.platform()` of earlier commits; it names the machine, not the behavior under comparison.
ENVIRONMENT_KEY, ENVIRONMENT_OS_KEY = "environment", "os"
CODE_TOKEN, RUN_TOKEN = "<CODE>", "<RUN>"
# Bound for one generator / build-function subprocess (payload build, release build of the whole tree).
SUBPROCESS_TIMEOUT_SEC = 600
PROJECT_DIR = "web-app"


def full_sha(rev: str) -> str:
    return git(ROOT, "rev-parse", "--verify", f"{rev}^{{commit}}").stdout.strip()


def _python_env(code_root: Path) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_") and k != "PYTHONPATH"}
    env["PYTHONPATH"] = str(code_root)
    env["PYTHONDONTWRITEBYTECODE"] = "1"  # keep each side's tree exactly its commit (verify --package scans it)
    return env


def run_python(code_root: Path, args: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    """`python <args>` with only `code_root` on the import path (never this checkout's editable install)."""
    return subprocess.run([sys.executable, *args], cwd=str(cwd), env=_python_env(code_root), capture_output=True,
                          encoding="utf-8", errors="replace", timeout=SUBPROCESS_TIMEOUT_SEC, shell=False)


def code_root_at(commit: str, dest: Path, *, payload: bool = False) -> Path:
    """Clone of this repository at `commit`; with `payload`, its own `uxui_cli/_data` built by that commit's generator."""
    clone = clone_framework(dest)
    git(clone, "checkout", "--quiet", "--detach", full_sha(commit))
    if payload:
        r = run_python(clone, [PAYLOAD_GENERATOR], cwd=clone)
        assert r.returncode == 0, r.stdout + r.stderr
    return clone


def markdown_delta(pre: str, post: str) -> int:
    """Markdown files the story added minus those it deleted: the change of `assets.markdown` it must explain."""
    out = git(ROOT, "diff", "--name-status", "--no-renames", "--diff-filter=AD", full_sha(pre), full_sha(post), "--", "*.md").stdout
    return sum(1 if line[0] == "A" else -1 for line in out.splitlines() if line)


def normalize(value: Any, roots: dict[str, str]) -> Any:
    if isinstance(value, dict):
        out = {k: (PLACEHOLDER if k in VOLATILE_KEYS else normalize(v, roots)) for k, v in value.items()}
        env = out.get(ENVIRONMENT_KEY)
        if isinstance(env, dict) and ENVIRONMENT_OS_KEY in env:
            out[ENVIRONMENT_KEY] = {**env, ENVIRONMENT_OS_KEY: PLACEHOLDER}
        return out
    if isinstance(value, list):
        return [normalize(v, roots) for v in value]
    if isinstance(value, str):
        for path, token in roots.items():
            value = value.replace(path, token)
    return value


def _roots(code_root: Path, run_root: Path) -> dict[str, str]:
    paths = {str(code_root): CODE_TOKEN, str(code_root.resolve()): CODE_TOKEN,
             str(run_root): RUN_TOKEN, str(run_root.resolve()): RUN_TOKEN}
    # Longest first, so `/private/var/...` is replaced before `/var/...` (macOS temp dirs).
    return dict(sorted(paths.items(), key=lambda kv: len(kv[0]), reverse=True))


def parse(stdout: str, code_root: Path, run_root: Path) -> Any:
    try:
        data: Any = json.loads(stdout)
    except json.JSONDecodeError:
        data = {"unparsedStdout": stdout}
    return normalize(data, _roots(code_root, run_root))


def run_commands(code_root: Path, run_root: Path, commands: list[list[str]]) -> list[tuple[int, Any]]:
    """(exit code, normalized Envelope) per command; `{p}` = a fresh sample Consumer repo under `run_root`."""
    project = _make_sample_web_repo(run_root)
    assert project.name == PROJECT_DIR
    out = []
    for argv in commands:
        proc = run_cli(*[a.replace("{p}", str(project)) for a in argv], cwd=run_root, code_root=code_root,
                       env={"PYTHONDONTWRITEBYTECODE": "1"})
        out.append((proc.returncode, parse(proc.stdout, code_root, run_root)))
    return out
