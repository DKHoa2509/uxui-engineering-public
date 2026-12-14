"""Scratch copies of the Framework for generated-file tests (Story 1.3): copy, git, run generators.

Standard library only. Every git call uses a fixed argv, no shell, and drops `GIT_*` variables so
the developer's repository settings cannot leak into the scratch repo.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CATALOG_REL = "tools/generated-files.json"
DRIFT_TOOL_REL = "tools/check_generated_drift.py"
# Upper bound for one git call or one tool run in a scratch copy.
SUBPROCESS_TIMEOUT_SEC = 300
# Fixed identity and signing off for commits in scratch repos (no dependence on the user's config).
_GIT_CONFIG = ("-c", "user.name=uxui-test", "-c", "user.email=uxui-test@example.invalid",
               "-c", "commit.gpgsign=false", "-c", "core.autocrlf=false", "-c", "core.quotepath=off")


def _env(extra: dict[str, str] | None = None) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
    env.update(extra or {})
    return env


def git(repo: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    r = subprocess.run(["git", *_GIT_CONFIG, *args], cwd=str(repo), capture_output=True, encoding="utf-8",
                       errors="replace", timeout=SUBPROCESS_TIMEOUT_SEC, env=_env(), shell=False)
    if check and r.returncode != 0:
        raise AssertionError(f"git {' '.join(args)} failed in {repo}: {r.stderr}")
    return r


def is_git_checkout(root: Path = ROOT) -> bool:
    return shutil.which("git") is not None and git(root, "rev-parse", "--is-inside-work-tree", check=False).returncode == 0


def tracked_files(root: Path = ROOT) -> list[str]:
    return [p for p in git(root, "ls-files", "-z").stdout.split("\0") if p]


def copy_tracked(dest: Path, root: Path = ROOT) -> Path:
    """Copy the working-tree bytes and mode of every tracked file of `root` into `dest`."""
    for rel in tracked_files(root):
        src = root / rel
        if not src.is_file():
            continue
        dst = dest / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(src, dst)  # Story 8.6: keeps the mode (git tracks the launchers' executable bit)
    return dest


def init_repo(repo: Path, message: str = "scratch") -> Path:
    git(repo, "init", "-q")
    commit_all(repo, message)
    return repo


def commit_all(repo: Path, message: str) -> None:
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "--no-verify", "-m", message)


def run_python(root: Path, script_rel: str, *args: str) -> subprocess.CompletedProcess[str]:
    """`python <root>/<script_rel> <args>` with cwd `root` and `uxui_cli` taken from `root`."""
    pythonpath = os.pathsep.join(x for x in (str(root), os.environ.get("PYTHONPATH", "")) if x)
    return subprocess.run([sys.executable, str(root / script_rel), *args], cwd=str(root), capture_output=True,
                          encoding="utf-8", errors="replace", timeout=SUBPROCESS_TIMEOUT_SEC,
                          env=_env({"PYTHONPATH": pythonpath}), shell=False)


def run_generators(root: Path, generators: list[str]) -> None:
    for gen in generators:
        r = run_python(root, gen)
        assert r.returncode == 0, f"{gen} failed: {r.stderr or r.stdout}"


def run_drift_check(root: Path) -> subprocess.CompletedProcess[str]:
    """The exact command of the CI step `generated-drift`: `python tools/check_generated_drift.py`."""
    return run_python(root, DRIFT_TOOL_REL)


def files_written_by(root: Path, generators: list[str]) -> set[str]:
    """Run `generators` in `root` and return every file (POSIX, relative) they created or rewrote."""
    old = 1_000_000_000  # any fixed past mtime (2001); a write by a generator moves mtime to now
    for p in root.rglob("*"):
        if p.is_file():
            os.utime(p, (old, old))
    run_generators(root, generators)
    return {
        p.relative_to(root).as_posix()
        for p in root.rglob("*")
        if p.is_file() and "__pycache__" not in p.parts and int(p.stat().st_mtime) != old
    }
