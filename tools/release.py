#!/usr/bin/env python3
"""Thin shell: build the deterministic source and thin consumer trees (Story 1.6a, AD-3).

The consumer tree comes from the one Runtime payload generator (`release.build_runtime_tree`), the
same code that builds the consumer ZIP and `uxui_cli/_data/runtime`. Prints `<kind> <MANIFEST.json sha256>`.
"""
import argparse
import sys
from pathlib import Path

from common import ROOT, VERSION, Invalid, files, sha
from uxui_cli.kernel import UxuiError
from uxui_cli.release import build_runtime_tree, check_manifest, populate_distribution


def manifest(root: Path, kind: str) -> dict:
    """alpha.1 `{version, kind, files}` of `root`; `tools/run_suite.py` seals the source tree with it."""
    return {"version": VERSION, "kind": kind,
            "files": {p.relative_to(root).as_posix(): sha(p) for p in files(root) if p.name != "MANIFEST.json"}}


def build(out: Path) -> dict[str, Path]:
    out.mkdir(parents=True, exist_ok=True)
    trees = {
        "source": populate_distribution(ROOT, out / "source", kind="source", version=VERSION),
        "consumer": build_runtime_tree(ROOT, out / "consumer", version=VERSION),
    }
    for tree in trees.values():
        check_manifest(tree, version=VERSION)
    return trees


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    try:
        for kind, tree in build(a.out).items():
            print(kind, sha(tree / "MANIFEST.json"))
    except (UxuiError, Invalid, OSError, ValueError) as e:
        print("ERROR:", e, file=sys.stderr)
        sys.exit(2)
