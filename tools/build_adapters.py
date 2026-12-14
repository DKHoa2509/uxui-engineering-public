#!/usr/bin/env python3
"""Generate host adapter packages from canonical skills/ (Claude, Codex, Gemini, MCP).

Shell (Story 8.1, AD-15): the adapter content lives in `uxui_cli.hosts`; this script reads `skills/` and the
Workflow contract, then empties the replaced directories and writes the files.
Story 8.2: only the contract's Skills are copied; an invalid contract stops the run before any write
(JSON error with `WORKFLOW_CONTRACT_INVALID`, exit 2).
Story 8.6: the Claude Code launchers (`build.executables`) are written executable.
Story 8.8: adapter SKILL.md files are byte copies of skills/ (no marker re-stamp); a file the build no longer
writes (`build.removed_files`, e.g. alpha.1 `adapters/claude/marketplace.json`) is deleted.
Story 8.9: `adapters/antigravity/` is in `build.replaced_dirs` with nothing written back, so it is deleted.
"""
from __future__ import annotations

import shutil
import stat
import sys

from common import ROOT, generator_error, write
from uxui_cli.hosts import build_adapter_files, read_canonical_skills, read_workflow_contract
from uxui_cli.kernel import UxuiError

# Generator named in the marker of every file this script writes (AD-15, Story 1.3).
GENERATOR = "tools/build_adapters.py"
# Mode bits added to a launcher file (owner, group and others may run it; git records 100755).
EXECUTABLE_BITS = stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH


def build_all() -> dict:
    contract = read_workflow_contract(ROOT)
    canonical = read_canonical_skills(ROOT / "skills", require_dir=False)
    build = build_adapter_files(canonical, contract, generator=GENERATOR)
    ad_root = ROOT / "adapters"
    for rel in build.replaced_dirs:
        if (ad_root / rel).exists():
            shutil.rmtree(ad_root / rel)
    for rel in build.removed_files:
        (ad_root / rel).unlink(missing_ok=True)
    for rel, text in build.files.items():
        write(ad_root / rel, text)
    for rel in build.executables:
        path = ad_root / rel
        path.chmod(path.stat().st_mode | EXECUTABLE_BITS)
    print(build.report_line)
    return build.summary


def main() -> int:
    try:
        build_all()
    except UxuiError as e:
        return generator_error(e)
    return 0


if __name__ == "__main__":
    sys.exit(main())
