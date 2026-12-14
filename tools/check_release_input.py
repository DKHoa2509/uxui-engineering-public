#!/usr/bin/env python3
"""Release input check (Story 1.9a, FR-17, FR-20, AD-15; audit TP-11): the version given to the
release workflow must be SemVer and equal `uxui_cli.kernel.VERSION` of the commit being built; when
the workflow runs on a tag, the tag must be `v<VERSION>`.

The workflow passes the input through an environment variable, never through `${{ }}` in `run:`.
`SEMVER_PATTERN` is also the bash pattern of the workflow's first step; a test keeps both equal.
Messages never echo the raw input: it may hold workflow-command text (`::...`).

Usage: python tools/check_release_input.py --version "$RELEASE_VERSION" \
           --ref-type "$GITHUB_REF_TYPE" --ref-name "$GITHUB_REF_NAME"
Exit 0 when every check passes, 1 otherwise (one `ERROR:` line per failed check).
"""
from __future__ import annotations

import argparse
import re
import sys

from uxui_cli.kernel import VERSION

# SemVer 2.0.0 (semver.org regex, without non-capturing groups so bash `[[ =~ ]]` reads the same text).
SEMVER_PATTERN = (
    r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)"
    r"(-((0|[1-9][0-9]*|[0-9]*[a-zA-Z-][0-9a-zA-Z-]*)(\.(0|[1-9][0-9]*|[0-9]*[a-zA-Z-][0-9a-zA-Z-]*))*))?"
    r"(\+([0-9a-zA-Z-]+(\.[0-9a-zA-Z-]+)*))?$"
)
SEMVER_RE = re.compile(SEMVER_PATTERN)
# Release tags spell the version with a leading "v" (existing tag: v3.0.0-rc.1-baseline).
TAG_PREFIX = "v"
# GITHUB_REF_TYPE value of a run started on a tag ref.
REF_TYPE_TAG = "tag"


def release_input_errors(version: str, ref_type: str = "", ref_name: str = "", code_version: str = VERSION) -> list[str]:
    """Every reason the release input is refused; an empty list means it is accepted."""
    if not SEMVER_RE.fullmatch(version):
        return ["release_version input is not a SemVer version (MAJOR.MINOR.PATCH[-pre][+build])"]
    errors: list[str] = []
    if version != code_version:
        errors.append(f"release_version input differs from VERSION {code_version} of this commit")
    if ref_type == REF_TYPE_TAG and ref_name != f"{TAG_PREFIX}{code_version}":
        errors.append(f"tag differs from {TAG_PREFIX}{code_version} (VERSION of this commit)")
    return errors


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python tools/check_release_input.py", description=__doc__.splitlines()[0])
    ap.add_argument("--version", required=True)
    ap.add_argument("--ref-type", default="")
    ap.add_argument("--ref-name", default="")
    args = ap.parse_args(argv)
    errors = release_input_errors(args.version, args.ref_type, args.ref_name)
    for err in errors:
        print(f"ERROR: {err}", file=sys.stderr)
    print(f"release input: {'REFUSED' if errors else f'OK (VERSION {VERSION})'}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
