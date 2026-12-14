#!/usr/bin/env python3
"""Trust catalog release step (Story 2.10b, FR-4, FR-39; AD-4, AD-18, AD-20).

`add --version X`: before the release commit of X, append X and the AD-20 Runtime digest of the tree the payload
generator builds from this checkout to `uxui_cli/frameworkdata/trust-catalog.json` (`frameworkdata.append_trust_entry`:
append only; the catalog lies outside the payload, so the line does not change the digest).
`check --version X`: the release workflow fails when the catalog of the commit being built lacks that digest for X.

Usage: python tools/trust_catalog.py add --version 4.0.0-alpha.2
       python tools/trust_catalog.py check --version "$RELEASE_VERSION"
Exit 0 on success, 1 when the check or the append is refused (one `ERROR:` line).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from common import ROOT, Invalid
from uxui_cli.frameworkdata import append_trust_entry, parse_trust_catalog, trust_catalog_file
from uxui_cli.kernel import UxuiError
from uxui_cli.release import generated_runtime_digest


def catalog_errors(catalog_path: Path, version: str, digest: str) -> list[str]:
    """Why the catalog at `catalog_path` does not trust Runtime `version` with `digest` (empty = it does)."""
    catalog = parse_trust_catalog(catalog_path.read_text(encoding="utf-8"))
    listed = [e for e in catalog.entries if e.version == version]
    if not listed:
        return [f"Trust catalog has no entry for {version}; run `python tools/trust_catalog.py add --version {version}` "
                "before the release commit"]
    if listed[0].runtime_digest != digest:
        return [f"Trust catalog lists {version} with digest {listed[0].runtime_digest}, but this commit builds {digest}"]
    return []


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python tools/trust_catalog.py", description=(__doc__ or "").splitlines()[0])
    ap.add_argument("action", choices=("add", "check"))
    ap.add_argument("--version", required=True)
    args = ap.parse_args(argv)
    try:
        path = trust_catalog_file()
        digest = generated_runtime_digest(ROOT, version=args.version)
        if args.action == "add":
            added = append_trust_entry(path, args.version, digest)
            print(f"trust catalog: {'added' if added else 'already lists'} {args.version} {digest}")
            return 0
        errors = catalog_errors(path, args.version, digest)
    except (UxuiError, Invalid, OSError, ValueError) as e:
        errors = [str(e)]
    for err in errors:
        print(f"ERROR: {err}", file=sys.stderr)
    print(f"trust catalog: {'REFUSED' if errors else f'OK ({args.version} {digest})'}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
