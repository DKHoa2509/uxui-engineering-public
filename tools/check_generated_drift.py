#!/usr/bin/env python3
"""Generated-file drift check (Story 1.3, FR-38, AD-15). CI step `generated-drift` runs exactly this.

Run every generator of `tools/generated-files.json` in the catalog's fixed order on a clean git
checkout, then fail when `git diff --exit-code` is not empty, when `git status --porcelain` shows a
new untracked file, or when a catalog file lacks its marker. Prints one line per drifted file.

Usage: python tools/check_generated_drift.py [--root <framework git checkout>]
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

from common import ROOT, Invalid
from generated_files import CATALOG_REL, load_catalog, marker_errors

# Exit status: 0 = generated files match git, 1 = drift found, 2 = check could not run.
EXIT_CLEAN, EXIT_DRIFT, EXIT_UNUSABLE = 0, 1, 2
# Upper bound for one generator run; all five finish in about a second on a CI runner.
GENERATOR_TIMEOUT_SEC = 300
# Upper bound for one git query on the checkout.
GIT_TIMEOUT_SEC = 60


class CheckUnusable(Exception):
    """The check cannot give a verdict (dirty tree, git missing, generator crashed)."""


def _git(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
    try:
        return subprocess.run(
            ["git", "-c", "core.quotepath=off", *args], cwd=str(root), capture_output=True,
            encoding="utf-8", errors="replace", timeout=GIT_TIMEOUT_SEC, env=env, shell=False,
        )
    except (OSError, subprocess.TimeoutExpired) as e:
        raise CheckUnusable(f"git {' '.join(args)} failed: {e}") from e


def _status(root: Path) -> list[tuple[str, str]]:
    """(XY code, path) of every entry of `git status --porcelain -z --untracked-files=all`."""
    r = _git(root, "status", "--porcelain", "-z", "--untracked-files=all")
    if r.returncode != 0:
        raise CheckUnusable("git status failed: " + r.stderr.strip())
    parts = r.stdout.split("\0")
    out: list[tuple[str, str]] = []
    i = 0
    while i < len(parts):
        item = parts[i]
        i += 1
        if not item:
            continue
        code, path = item[:2], item[3:]
        if "R" in code or "C" in code:
            i += 1  # rename/copy: the original path follows as its own field
        out.append((code, path))
    return out


def _run_generator(root: Path, generator: str) -> None:
    env = dict(os.environ)
    # The generators import `uxui_cli`: take it from the checkout under test, not another install.
    env["PYTHONPATH"] = os.pathsep.join(x for x in (str(root), env.get("PYTHONPATH", "")) if x)
    try:
        r = subprocess.run(
            [sys.executable, str(root / generator)], cwd=str(root), capture_output=True,
            encoding="utf-8", errors="replace", timeout=GENERATOR_TIMEOUT_SEC, env=env, shell=False,
        )
    except (OSError, subprocess.TimeoutExpired) as e:
        raise CheckUnusable(f"{generator} could not run: {e}") from e
    if r.returncode != 0:
        raise CheckUnusable(f"{generator} exited {r.returncode}: {(r.stderr or r.stdout).strip()}")


def check(root: Path) -> list[str]:
    """Problem lines (empty = no drift). Raises `CheckUnusable` / `Invalid` when no verdict is possible."""
    catalog = load_catalog(root)
    files = catalog["files"]
    dirty = _status(root)
    if dirty:
        listed = ", ".join(p for _, p in dirty)
        raise CheckUnusable(f"working tree not clean before generating; commit or stash first: {listed}")
    tracked = _git(root, "ls-files", "-z")
    if tracked.returncode != 0:
        raise CheckUnusable("git ls-files failed: " + tracked.stderr.strip())
    untracked_entries = sorted(set(files) - set(tracked.stdout.split("\0")))
    if untracked_entries:
        raise CheckUnusable(f"{CATALOG_REL} lists files git does not track: {untracked_entries}")
    for generator in catalog["generators"]:
        _run_generator(root, generator)
    problems: list[str] = []
    for code, path in _status(root):
        if code == "??":
            problems.append(f"UNTRACKED {path}: a generator wrote a file that is not in {CATALOG_REL}")
        elif path in files:
            problems.append(f"DRIFT {path}: differs from git after {files[path]['generator']}; "
                            "edit the source, re-run the generator and commit the result")
        else:
            problems.append(f"CHANGED {path}: a generator changed a tracked file that is not in {CATALOG_REL}")
    diff = _git(root, "diff", "--exit-code", "--name-only")
    if diff.returncode not in (0, 1):
        raise CheckUnusable("git diff failed: " + diff.stderr.strip())
    if diff.returncode == 1 and not problems:
        problems.append("DRIFT git diff --exit-code reports changes: " + diff.stdout.strip())
    problems.extend("MARKER " + e for e in marker_errors(root, catalog))
    return problems


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", type=Path, default=ROOT, help="framework git checkout (default: this script's repo)")
    root = ap.parse_args(argv).root.resolve()
    try:
        problems = check(root)
    except (CheckUnusable, Invalid, OSError) as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return EXIT_UNUSABLE
    for line in problems:
        print(line)
    if problems:
        print(f"FAIL: {len(problems)} generated-file problem(s); see lines above", file=sys.stderr)
        return EXIT_DRIFT
    print(f"OK: {len(load_catalog(root)['files'])} generated files match git and carry their markers")
    return EXIT_CLEAN


if __name__ == "__main__":
    sys.exit(main())
