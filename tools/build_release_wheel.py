#!/usr/bin/env python3
"""Build the release wheel from the git export of HEAD (Story 1.9b; FR-16, FR-20, AD-18).

  python tools/build_release_wheel.py --out <new dir> [--version X]

Exports HEAD of this clean Framework checkout (paths of `git ls-files`, bytes of the commit's blobs) into a
temporary directory, builds the Runtime payload into that export, then runs `python -m build --wheel
--no-isolation` on the export (never on the checkout, which may have an editable install) with a fixed
`SOURCE_DATE_EPOCH`, so two builds of one commit are byte-identical. Prints the wheel path on stdout.
`uxui release build --wheel <path>` then checks the wheel against its own export and lists it in
`release-manifest.json` and `SHA256SUMS.txt`. The build tools (`build`, `setuptools`) are pinned by the caller.

Exit status: 0 = wheel built, 1 = build failed, 2 = refused (dirty tree, not a checkout, bad arguments).
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from common import ROOT, VERSION
from uxui_cli.kernel import UxuiError
from uxui_cli.release import WHEEL_SOURCE_DATE_EPOCH, check_release_version, export_wheel_source, wheel_file_name

EXIT_OK, EXIT_FAILED, EXIT_REFUSED = 0, 1, 2
# One `python -m build` run (sdist skipped); the slowest runners take about a minute.
BUILD_TIMEOUT_SEC = 600


def build_wheel(out: Path, version: str, root: Path = ROOT) -> Path:
    """Export HEAD of `root`, build the wheel of `version` into `out` (must not exist); returns its path."""
    check_release_version(version)
    out = Path(out).resolve()
    if out.exists():
        raise FileExistsError(f"Wheel output directory already exists: {out}")
    with tempfile.TemporaryDirectory(prefix="uxui-wheel-export-") as tmp:
        export = Path(tmp) / "source"
        export_wheel_source(root, export, version=version)
        env = {**os.environ, "SOURCE_DATE_EPOCH": str(WHEEL_SOURCE_DATE_EPOCH)}
        proc = subprocess.run(
            [sys.executable, "-m", "build", "--wheel", "--no-isolation", "--outdir", str(out), str(export)],
            cwd=str(export), env=env, capture_output=True, encoding="utf-8", errors="replace",
            timeout=BUILD_TIMEOUT_SEC, shell=False,
        )
        if proc.returncode != 0:
            raise RuntimeError(f"python -m build failed (exit {proc.returncode}):\n{proc.stdout}\n{proc.stderr}")
    wheels = sorted(p.name for p in out.glob("*.whl"))
    if wheels != [wheel_file_name(version)]:
        raise RuntimeError(f"expected exactly {wheel_file_name(version)} in {out}, found {wheels}")
    return out / wheels[0]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--version", default=VERSION)
    args = ap.parse_args(argv)
    try:
        print(build_wheel(args.out, args.version))
    except (UxuiError, FileExistsError) as e:
        print("ERROR:", e, file=sys.stderr)
        return EXIT_REFUSED
    except (RuntimeError, OSError, subprocess.TimeoutExpired) as e:
        print("ERROR:", e, file=sys.stderr)
        return EXIT_FAILED
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
