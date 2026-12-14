#!/usr/bin/env python3
"""Generate the canonical portable Agent Skills (skills/<name>/SKILL.md) from the Workflow contract.

Shell (Story 8.1, AD-15): the Skill content lives in `uxui_cli.hosts`; this script writes it.
Story 8.2 (FR-56, TP-07): the catalog is `workflows/workflow-contracts.json`; a directory under `skills/` (or a
Skill copy under `adapters/<host>/skills/`) the contract does not list is deleted, and the report line counts
the Skill directories created, updated and deleted. An invalid contract stops the run before any write:
JSON error with `WORKFLOW_CONTRACT_INVALID`, exit 2.
Story 8.3 (SA-09): an `explicit-write` Skill also gets `agents/openai.yaml`; it is removed when the mode changes.
"""
from __future__ import annotations

import shutil
import sys

from common import ROOT, generator_error, write
from uxui_cli.hosts import (
    ADAPTER_SKILL_DIRS,
    plan_skill_tree,
    read_skill_dirs,
    read_workflow_contract,
    render_skill_policy_files,
    render_skills,
)
from uxui_cli.kernel import UxuiError

# The generator named in each SKILL.md marker (AD-15, Story 1.3).
GENERATOR = "tools/build_skills.py"


def main() -> int:
    skills_root, adapters_root = ROOT / "skills", ROOT / "adapters"
    try:
        contract = read_workflow_contract(ROOT)
        files = {**render_skills(contract, GENERATOR), **render_skill_policy_files(contract)}
    except UxuiError as e:
        return generator_error(e)
    # Story 8.3: a Skill directory is compared as a whole (SKILL.md plus Codex's agents/openai.yaml).
    rendered: dict[str, dict[str, str]] = {}
    for rel, text in files.items():
        name, sub = rel.split("/", 1)
        rendered.setdefault(name, {})[sub] = text
    on_disk = read_skill_dirs(skills_root)
    copies = {rel: sorted(p.name for p in (adapters_root / rel).iterdir() if p.is_dir())
              for rel in ADAPTER_SKILL_DIRS if (adapters_root / rel).is_dir()}
    plan = plan_skill_tree(rendered, on_disk, copies)
    for name in plan.deleted:
        shutil.rmtree(skills_root / name)
    for rel in plan.stale_adapter_copies:
        shutil.rmtree(adapters_root / rel)
    # A file the contract no longer derives (e.g. agents/openai.yaml after `mode` leaves explicit-write) is removed.
    for name in plan.updated:
        for sub in sorted(set(on_disk[name]) - set(rendered[name]), reverse=True):
            stale = skills_root / name / sub
            stale.unlink()
            if stale.parent != skills_root / name and not any(stale.parent.iterdir()):
                stale.parent.rmdir()
    # Every Skill file is written (the drift check needs each generator to write its whole output, Story 1.3);
    # the report counts only the directories whose content changes.
    for rel, text in files.items():
        write(skills_root / rel, text)
    print(plan.report_line)
    return 0

if __name__ == "__main__":
    sys.exit(main())
