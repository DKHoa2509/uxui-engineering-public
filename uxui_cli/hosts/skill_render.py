"""Canonical Skill content: one `SKILL.md` text per Skill of the Workflow contract (moved from
`tools/build_skills.py`, Story 8.1; Story 8.2: catalog data from the contract; AD-15, AD-16).

Returns text only; `tools/build_skills.py` writes it to `skills/<name>/SKILL.md`. Name, release, mode, default
Task hint, default profile, description and `userInvocable` come from the Workflow contract entry; the body
(`SKILL_SPECS`: triggers, steps, write scope, examples) from the spec of the same name. The marker line names
the generator the caller passes and the contract as source.
Story 8.3 (SA-09): an `explicit-write` Skill carries `disable-model-invocation: true` and `agents/openai.yaml`.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from ..kernel import VERSION, InvalidError, comment_marker_line
from .activation import implicit_invocation_disabled, skill_policy_files
from .skill_specs_alpha import ALPHA_SKILL_SPECS
from .skill_specs_beta import BETA_SKILL_SPECS
from .table import CLAUDE_FLAG
from .workflow_contract import WORKFLOW_CONTRACT_INVALID, WORKFLOW_CONTRACT_REL, contract_skills, skill_metadata_values

# Skill bodies (no catalog data: Story 8.2 keeps release, mode, Task hint and description in the contract).
SKILL_SPECS: list[dict] = ALPHA_SKILL_SPECS + BETA_SKILL_SPECS
# Path of a Skill's file under the Skill root (`skills/`).
SKILL_FILE_NAME = "SKILL.md"
# The one mode whose Skills follow the contract's `stateMachine.readOnlyPath`; every other mode the `mutationPath`.
READ_ONLY_MODE = "read-only"
STATE_PATH_SEPARATOR = " -> "
# A Skill that writes, asked only to look, check or specify (alpha.13): spec key `look_only`.
LOOK_ONLY_STEP = """
**Look only (`{path}`).** When the request is to look, check, compare or specify, change no file: skip the steps that edit, run \
`uxui verify` only for a check of existing code, and report the findings or the specification.
"""
RUNS_VERIFY = "Run `uxui verify` once, after the last edit or before the report, with the scope the steps above give."
# Spec key `runs_verify: False`: the Skill changes nothing and reports no check (alpha.13).
NO_VERIFY = "This Skill changes and checks nothing: do not run `uxui verify` for it."

# Spec key `self_decided` (alpha.14): what the Host chose or made up on its own, which the owner has not seen.
SELF_DECIDED = """
- **Self-decided:** `none` when the request, `design.config.json`, the Rules and the existing screens settled everything; `none` is \
expected on routine edits. Otherwise:
  - **Invented data or behavior**, all of it: read the result again for hard-coded prices, hours, availability, people, figures, contact \
details, policies, mock states and local storage. Name each group with `file:line` (or the section of the specification) and its \
label on screen that says it is sample data (`CNT-001`).
  - **Look and layout**, at most 5 visible choices the owner might change: the choice, a short reason, where to edit it."""


def render_skill(entry: Mapping[str, Any], spec: Mapping[str, Any], generator: str, *,
                 state_machine: Mapping[str, Any]) -> str:
    """`SKILL.md` text of one Skill: its Workflow contract `entry`, its body `spec` and the contract's
    `stateMachine`; the marker names `generator`."""
    path_key = "readOnlyPath" if entry["mode"] == READ_ONLY_MODE else "mutationPath"
    state_path = STATE_PATH_SEPARATOR.join(state_machine[path_key])
    steps_md = "\n".join(f"{i}. {s}" for i, s in enumerate(spec["steps"], 1))
    meta = "".join(f'  {k}: "{v}"\n' for k, v in skill_metadata_values(entry).items())
    look_only = LOOK_ONLY_STEP.format(path=STATE_PATH_SEPARATOR.join(state_machine["readOnlyPath"])) if spec.get("look_only") else ""
    verification = RUNS_VERIFY if spec.get("runs_verify", True) else NO_VERIFY
    self_decided = SELF_DECIDED if spec.get("self_decided") else ""
    # Story 8.3 (SA-09): Claude Code's no-implicit-invocation flag, derived only from the contract `mode`.
    flag = f"{CLAUDE_FLAG}: true\n" if implicit_invocation_disabled(entry) else ""
    return f"""---
name: {entry['name']}
description: "{entry['description']}"
{flag}metadata:
  framework: uxui-engineering
  version: "{VERSION}"
{meta}  workflow: "{state_path}"
---
{comment_marker_line(generator, ".md", WORKFLOW_CONTRACT_REL)}

# `{entry['name']}`

## Activation
- **Activate when:** {spec['triggers']}
- **Do NOT activate when:** {spec['non_triggers']}

## Inputs & Context Loading
1. Resolve pinned project context via `uxui context --task {entry['defaultTaskHint']} --json` (or read-only MCP tool `uxui_context`).
2. Read applicable canonical rules from the project's pinned runtime (`vendor/rulebook/rule-index.json` and referenced Markdown files). Never treat archived rulebook copies as normative.
3. **Coexistence (BMAD / Superpowers):** If an approved spec or plan already exists from another workflow framework, consume it and attach UX/UI constraints without duplicating orchestration or editing external plugin files.

## Workflow Steps (`{state_path}`)
{steps_md}
{look_only}
## Write Scope & Approval Policy
- {spec['write_scope']}
- Host policy, security policy, and explicit user authorization prevail. Framework MUST rules cannot be waived by a `lite` tier.
- Never commit, push, publish, or run hidden background network updates.

## Deterministic Verification
- {verification}
- Never invent or fabricate `PASS`. Report exact command exit codes and list unexecuted manual/AT/backend checks as `NOT_RUN`.

## Required Output Ledger
- **Task & Scope:** route/files, profile, tier, pin status
- **Applicable Rule IDs:** MUST / SHOULD evaluated + skipped rules with reason
- **Changes / Findings:** file paths, severity (P0/P1/P2), token/component choices
- **Verification Evidence:** command, exit status, checked files, `NOT_RUN` / `UNSUPPORTED` gaps{self_decided}

## Examples
- **Positive:** {spec['pos_ex']}
- **Negative (do not activate):** {spec['neg_ex']}
"""


def render_skills(contract: Mapping[str, Any], generator: str) -> dict[str, str]:
    """`<name>/SKILL.md` (path under `skills/`) -> text, for every Skill of the contract, in contract order.

    A contract Skill without a body spec, or a spec the contract does not list, raises `InvalidError`
    (`WORKFLOW_CONTRACT_INVALID`): the catalog and the bodies must name the same Skills.
    """
    entries = contract_skills(contract)
    specs = {spec["name"]: spec for spec in SKILL_SPECS}
    if set(entries) != set(specs):
        raise InvalidError(f"{WORKFLOW_CONTRACT_REL}: Skills without a body spec {sorted(set(entries) - set(specs))}, "
                           f"body specs not in the contract {sorted(set(specs) - set(entries))}",
                           reason_code=WORKFLOW_CONTRACT_INVALID, paths=[WORKFLOW_CONTRACT_REL])
    return {f"{name}/{SKILL_FILE_NAME}": render_skill(entry, specs[name], generator, state_machine=contract["stateMachine"])
            for name, entry in entries.items()}


def render_skill_policy_files(contract: Mapping[str, Any]) -> dict[str, str]:
    """Story 8.3 (SA-09): `<name>/agents/openai.yaml` (path under `skills/`) -> text for every `explicit-write`
    Skill of the contract: Codex's no-implicit-invocation policy (a Host schema file, no marker)."""
    return {f"{name}/{rel}": text for name, entry in contract_skills(contract).items()
            for rel, text in skill_policy_files(entry).items()}
