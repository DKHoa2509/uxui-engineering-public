#!/usr/bin/env python3
"""Validate all canonical Agent Skills against agentskills.io & SPEC.md §5 constraints.

Shell (Story 8.1, AD-15): the check is `uxui_cli.hosts.check_skills`; this script reads the inputs and prints.
Story 8.3: it also checks the no-implicit-invocation flags of the Projection and the Host adapter packages.
Story 8.7: and the Managed block body rendered from the contract for every combination of Hosts
(`contract_managed_body_errors`).
Story 8.9: and the Gemini CLI adapter against the extension reference (`hosts.gemini_adapter_errors`).
Story 8.10: `check_skills` also fails on a `--task` value other than the Skill's `defaultTaskHint` and on a catalog
over `descriptionBudget`; path, command and Rule ID checks need the installed tree and the CLI, so `tests/hosts/` runs them.
"""
from __future__ import annotations

import sys
from pathlib import Path

from common import ROOT, Invalid, dump
from uxui_cli.hosts import (
    ADAPTER_HOST_SKILL_DIRS,
    SkillCheckError,
    check_skills,
    contract_managed_body_errors,
    gemini_adapter_errors,
    invocation_flag_errors,
    projection_flag_errors,
    read_canonical_skills,
    read_text_tree,
    read_workflow_contract,
)
from uxui_cli.kernel import UxuiError


def validate_all(root: Path = ROOT) -> dict:
    skill_texts = read_canonical_skills(root / "skills")
    contract = read_workflow_contract(root)
    report = check_skills(skill_texts, contract)
    # Story 8.3 (FR-30, SA-09): every explicit-write Skill carries the flag of each Host that has one, both in
    # the Projection a Consumer repo gets (every Host) and in the Host adapter packages.
    errors = projection_flag_errors(root, contract)
    adapters = {k: v for rel_dir in ADAPTER_HOST_SKILL_DIRS.values() for k, v in read_text_tree(root, rel_dir).items()}
    errors += invocation_flag_errors(adapters, contract, ADAPTER_HOST_SKILL_DIRS)
    errors += contract_managed_body_errors(contract)
    errors += gemini_adapter_errors(root, contract)
    if errors:
        raise SkillCheckError("; ".join(errors))
    return report


if __name__ == "__main__":
    try:
        res = validate_all()
        print(dump(res))
    except (Invalid, UxuiError, ValueError, OSError) as e:
        print(dump({"status": "FAIL", "error": str(e)}))
        sys.exit(1)
