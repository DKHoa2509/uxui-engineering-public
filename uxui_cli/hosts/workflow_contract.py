"""Workflow contract reader (`workflows/workflow-contracts.json`; AD-15, AD-22: owned by `hosts`; Stories 8.1, 8.2).

The Workflow contract is the only source of the Skill catalog: name, release, write mode, default Task hint,
default profile, description and `userInvocable` of every Skill (Story 8.2). The file carries `schemaVersion` 2
and must match `workflow-contract.schema.json` (this package); any mismatch, and a Skill named twice, raises
`InvalidError` with `WORKFLOW_CONTRACT_INVALID` (exit 2) before a generator writes anything.
Story 8.3 (SA-06): so does a `description` without a `Use when` and a `Do not use` sentence; errors name the Skill.
"""
from __future__ import annotations

from collections.abc import Mapping
from importlib import resources
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

from ..kernel import InvalidError, parse_json, parse_source_json, read_text
from .activation import description_errors

# Location of the Workflow contract in the Framework source tree and in a Runtime tree.
WORKFLOW_CONTRACT_REL = "workflows/workflow-contracts.json"
WORKFLOW_CONTRACT_SCHEMA_NAME = "workflow-contract.schema.json"
WORKFLOW_CONTRACT_SCHEMA_VERSION = 2
WORKFLOW_CONTRACT_INVALID = "WORKFLOW_CONTRACT_INVALID"
# Skill entry fields every generated SKILL.md copies into its frontmatter `metadata` (Story 8.2 AC 2).
CONTRACT_METADATA_FIELDS = ("release", "mode", "defaultTaskHint", "defaultProfile", "userInvocable")
# Summed `description` characters allowed when the contract omits `descriptionBudget` (schema default).
DEFAULT_DESCRIPTION_BUDGET = 6000


def workflow_contract_schema() -> dict[str, Any]:
    """The JSON Schema of the Workflow contract (shipped with the package)."""
    schema: dict[str, Any] = parse_json(
        resources.files(__package__).joinpath(WORKFLOW_CONTRACT_SCHEMA_NAME).read_text(encoding="utf-8"))
    return schema


def workflow_contract_errors(contract: Any) -> list[str]:
    """Schema and catalog errors of a parsed Workflow contract (empty = valid)."""
    validator = Draft202012Validator(workflow_contract_schema())
    errors = [f"{_error_where(contract, list(e.path))}: {e.message}"
              for e in sorted(validator.iter_errors(contract), key=lambda e: [str(x) for x in e.path])]
    if errors:
        return errors
    names = [s["name"] for s in contract["skills"]]
    errors = [f"skills: {n} is declared more than once" for n in sorted({n for n in names if names.count(n) > 1})]
    # Story 8.3 (FR-30, SA-06): each description says when to use the Skill and when not to.
    return errors + [e for s in contract["skills"] for e in description_errors(s["name"], s["description"])]


def _error_where(contract: Any, path: list[Any]) -> str:
    """Schema error location; under `skills/<i>` it also names that Skill (Story 8.3: the message names the Skill)."""
    where = "/".join(map(str, path)) or "<root>"
    if len(path) >= 2 and path[0] == "skills" and isinstance(path[1], int):
        skill = contract["skills"][path[1]]
        name = skill.get("name") if isinstance(skill, dict) else None
        if isinstance(name, str):
            return f"{where} ({name})"
    return where


def parse_workflow_contract(text: str) -> dict[str, Any]:
    """The Workflow contract parsed from `text` and checked against its schema.

    Duplicate keys and NaN/Infinity are rejected by the parser (alpha.1 codes); a schema or catalog error raises
    `InvalidError` with `WORKFLOW_CONTRACT_INVALID`.
    """
    contract = parse_source_json(text)
    errors = workflow_contract_errors(contract)
    if errors:
        raise InvalidError(f"{WORKFLOW_CONTRACT_REL}: does not match {WORKFLOW_CONTRACT_SCHEMA_NAME}: "
                           + "; ".join(errors), reason_code=WORKFLOW_CONTRACT_INVALID, paths=[WORKFLOW_CONTRACT_REL])
    return dict(contract)


def read_workflow_contract(root: Path) -> dict[str, Any]:
    """The Workflow contract of the tree at `root` (Framework checkout or Runtime tree)."""
    return parse_workflow_contract(read_text(Path(root) / WORKFLOW_CONTRACT_REL))


def contract_skill_names(contract: Mapping[str, Any]) -> list[str]:
    """Skill names of the catalog, in contract order."""
    return [s["name"] for s in contract["skills"]]


def contract_skills(contract: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    """Skill name -> its contract entry, in contract order."""
    return {s["name"]: dict(s) for s in contract["skills"]}


def contract_description_budget(contract: Mapping[str, Any]) -> int:
    """`descriptionBudget` of the contract (characters), the schema default when absent."""
    return int(contract.get("descriptionBudget", DEFAULT_DESCRIPTION_BUDGET))


def skill_metadata_values(entry: Mapping[str, Any]) -> dict[str, str]:
    """Frontmatter `metadata` values a SKILL.md carries for its contract entry (strings, Agent Skills spec)."""
    return {k: (("true" if entry[k] else "false") if isinstance(entry[k], bool) else str(entry[k]))
            for k in CONTRACT_METADATA_FIELDS}
