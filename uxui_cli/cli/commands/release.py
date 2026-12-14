"""`release build`: deterministic release artifacts from git at HEAD of the Framework checkout."""
from __future__ import annotations

import argparse

from ...frameworkdata import source_checkout_root
from ...kernel import Status, exit_code
from ...release import build_release_from_git, check_release_version
from ..output import emit


def release_build_cmd(args: argparse.Namespace, as_json: bool) -> int:
    check_release_version(args.release_version)  # before --out is created (Story 1.5)
    # Story 1.8 (FR-16): content from git at HEAD of the Framework checkout, never the work tree.
    res = build_release_from_git(source_checkout_root(), args.out, version=args.release_version, allow_dirty=args.allow_dirty, wheel=args.wheel)
    emit(res, as_json=as_json)
    return exit_code(Status.PASS)
