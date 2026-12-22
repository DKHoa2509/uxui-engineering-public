#!/usr/bin/env python3
"""Write the hash-locked dependency files from `pyproject.toml` (audit TP-12). Maintainer tool; needs `uv` and network.

`pyproject.toml` is the only place a version is chosen. After changing one there, run this script and commit the files
of `LOCKS`; every workflow installs from them with `pip install --require-hashes`. A lock holds every transitive
package, for every OS and every Python >= the floor of `requires-python`. A rerun keeps the locked transitive versions;
`--upgrade` moves them to the newest allowed ones.

Not a generator of `tools/generated-files.json`: its output depends on the package index, so the drift check cannot
rerun it offline. `tests/test_dependency_locks.py` compares the files with `pyproject.toml` instead.
"""
from __future__ import annotations

import argparse
import subprocess
import sys

from common import ROOT

# Lowest supported interpreter (`requires-python`); markers in the locks cover the newer ones.
PYTHON_FLOOR = "3.11"
# Resolving and hashing a few dozen packages takes seconds; a stalled index must not hang the script.
UV_TIMEOUT_SEC = 300
# Lock file -> what it holds besides the runtime dependencies.
LOCKS: dict[str, tuple[str, ...]] = {
    "uxui_cli/frameworkdata/runtime-requirements.txt": (),
    "tools/locks/ci.txt": ("--extra", "dev", "--group", "release"),
    "tools/locks/browser.txt": ("--extra", "browser", "--extra", "dev", "--group", "release"),
}


def compile_command(rel: str, extras: tuple[str, ...], upgrade: bool) -> list[str]:
    return ["uv", "pip", "compile", "pyproject.toml", *extras, "--universal", "--python-version", PYTHON_FLOOR,
            "--generate-hashes", "--no-config", "--quiet", "--custom-compile-command", "python tools/lock_dependencies.py",
            "--output-file", rel, *(["--upgrade"] if upgrade else [])]


def main() -> int:
    parser = argparse.ArgumentParser(description="Write the hash-locked dependency files from pyproject.toml")
    parser.add_argument("--upgrade", action="store_true", help="move transitive packages to the newest allowed versions")
    args = parser.parse_args()
    for rel, extras in LOCKS.items():
        (ROOT / rel).parent.mkdir(parents=True, exist_ok=True)
        try:
            subprocess.run(compile_command(rel, extras, args.upgrade), cwd=str(ROOT), check=True, timeout=UV_TIMEOUT_SEC)
        except (OSError, subprocess.SubprocessError) as e:
            print(f"ERROR: {rel} not written: {e}", file=sys.stderr)
            return 1
        print(f"Locked {rel}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
