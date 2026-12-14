"""Skill check: canonical `SKILL.md` files against agentskills.io and SPEC §5 (moved unchanged from
`tools/validate_skills.py`, Story 8.1; AD-1, AD-15). Story 8.2 (SA-10): each Skill's frontmatter `metadata`
and `description` must equal its Workflow contract entry. Story 8.3 (SA-06, SA-09): the description holds a
`Use when` and a `Do not use` sentence; `disable-model-invocation` follows the contract `mode`.
Story 8.10 (SA-17, SA-20): every `--task` value is the Skill's `defaultTaskHint` and the catalog descriptions stay
within `descriptionBudget` (`skill_refs.py`; the checks that need an installed tree or the CLI command list run
from `tests/hosts/`).

`check_skills` is pure: it takes every input that lives outside `hosts` (the Skill texts read from disk, the
Workflow contract) as a parameter and never imports `cli` or `lifecycle`. `read_canonical_skills` is the only
reader. Failures raise `SkillCheckError` with the alpha.1 message.
"""
from __future__ import annotations

import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from ..kernel import InvalidError, read_text
from .activation import description_errors, implicit_invocation_disabled
from .skill_refs import description_budget_errors, skill_task_hint_errors
from .skill_render import SKILL_FILE_NAME
from .skills import SKILL_NAME_MAX_LEN, SKILL_NAME_RE
from .table import CLAUDE_FLAG
from .workflow_contract import contract_skill_names, contract_skills, skill_metadata_values

# agentskills.io: a SKILL.md stays under 500 lines; a description holds 1..1024 characters (alpha.1 floor 10).
MAX_SKILL_LINES = 500
MIN_DESCRIPTION_CHARS, MAX_DESCRIPTION_CHARS = 10, 1024
FRONTMATTER_OPEN, FRONTMATTER_CLOSE = "---\n", "\n---"
REQUIRED_SECTIONS = (
    "## Activation",
    "## Inputs & Context Loading",
    "## Workflow Steps",
    "## Write Scope & Approval Policy",
    "## Deterministic Verification",
    "## Required Output Ledger",
    "## Examples",
)
# A portable Skill never names an author's machine path.
ABSOLUTE_PATH_RE = re.compile(r"/Users/|/home/|C:\\\\")


class SkillCheckError(InvalidError):
    """A Skill or the Skill catalog fails the check; the message names the Skill."""


def _require(condition: object, message: str) -> None:
    if not condition:
        raise SkillCheckError(message)


def read_canonical_skills(skills_dir: Path, *, require_dir: bool = True) -> dict[str, str]:
    """Directory name -> `SKILL.md` text of every `<skills_dir>/*/SKILL.md`, sorted by path.

    `require_dir`: a missing directory fails (`Missing skills/ directory`); otherwise it gives no Skills.
    """
    skills_dir = Path(skills_dir)
    if require_dir:
        _require(skills_dir.is_dir(), "Missing skills/ directory")
    return {p.parent.name: read_text(p) for p in sorted(skills_dir.glob(f"*/{SKILL_FILE_NAME}"))}


def read_text_tree(root: Path, rel_dir: str) -> dict[str, str]:
    """Story 8.3: `<rel_dir>/<path>` -> text of every file under `root/rel_dir` (none when it is missing), sorted;
    the input of `invocation_flag_errors` for a Skill tree on disk."""
    base = Path(root) / rel_dir
    if not base.is_dir():
        return {}
    return {f"{rel_dir}/{p.relative_to(base).as_posix()}": read_text(p) for p in sorted(base.rglob("*")) if p.is_file()}


def _check_one(dname: str, txt: str) -> dict[str, Any]:
    import yaml  # only the check needs it; the `hosts` barrel loads with every command

    lines = txt.splitlines()
    _require(len(lines) < MAX_SKILL_LINES, f"{dname}: SKILL.md exceeds {MAX_SKILL_LINES} lines ({len(lines)})")
    _require(txt.startswith(FRONTMATTER_OPEN), f"{dname}: missing YAML frontmatter")
    end = txt.find(FRONTMATTER_CLOSE, len(FRONTMATTER_OPEN))
    _require(end != -1, f"{dname}: unclosed YAML frontmatter")

    fm = yaml.safe_load(txt[len(FRONTMATTER_OPEN):end])
    _require(isinstance(fm, dict), f"{dname}: frontmatter must be a mapping")
    name = fm.get("name")
    desc = fm.get("description")
    _require(name == dname, f"{dname}: frontmatter name {name!r} != directory name")
    _require(isinstance(name, str) and 1 <= len(name) <= SKILL_NAME_MAX_LEN and SKILL_NAME_RE.fullmatch(name)
             and "--" not in name, f"{dname}: invalid skill name")
    _require(isinstance(desc, str) and MIN_DESCRIPTION_CHARS <= len(desc.strip()) <= MAX_DESCRIPTION_CHARS,
             f"{dname}: invalid description length")
    # Story 8.3 (SA-06): the description (all a Host sees before activating) says when to use and when not to.
    gate = description_errors(dname, desc)
    _require(not gate, "; ".join(gate))
    _require("license" not in fm, f"{dname}: license must be omitted until owner approval (SPEC §5)")

    meta = fm.get("metadata", {})
    _require(isinstance(meta, dict), f"{dname}: metadata must be mapping")
    for k, v in meta.items():
        _require(isinstance(k, str) and isinstance(v, str), f"{dname}: metadata values must be strings ({k}={v!r})")

    body = txt[end + len(FRONTMATTER_CLOSE):]
    for sec in REQUIRED_SECTIONS:
        _require(sec in body, f"{dname}: missing required section '{sec}'")
    _require("Do NOT activate" in body and "Negative" in body, f"{dname}: missing negative activation guidance")
    _require(not ABSOLUTE_PATH_RE.search(txt), f"{dname}: absolute author path found in portable skill")
    return {"name": name, "lines": len(lines), "descriptionChars": len(desc),
            "release": meta.get("release"), "mode": meta.get("mode"), "_meta": meta, "_description": desc,
            "_flag": fm.get(CLAUDE_FLAG)}


def _check_against_contract(name: str, one: dict[str, Any], entry: Mapping[str, Any]) -> None:
    """Story 8.2 (SA-10): frontmatter `metadata` and `description` equal the Skill's Workflow contract entry."""
    for key, want in skill_metadata_values(entry).items():
        got = one["_meta"].get(key)
        _require(got == want, f"{name}: metadata {key} {got!r} != Workflow contract {want!r}")
    _require(one["_description"] == entry["description"], f"{name}: description differs from the Workflow contract")
    # Story 8.3 (SA-09): Claude Code's flag is present exactly when `mode` is explicit-write.
    want_flag = True if implicit_invocation_disabled(entry) else None
    _require(one["_flag"] is want_flag,
             f"{name}: frontmatter {CLAUDE_FLAG} {one['_flag']!r} does not follow mode {entry['mode']!r}")


def check_skills(skill_texts: Mapping[str, str], contract: Mapping[str, Any]) -> dict[str, Any]:
    """Report `{"status": "PASS", "count", "skills"}` of the Skill texts (directory name -> text), checked
    against the Workflow contract's catalog; raises `SkillCheckError` on the first failure."""
    expected_names = set(contract_skill_names(dict(contract)))
    found: dict[str, dict[str, Any]] = {}
    for dname, txt in skill_texts.items():
        one = _check_one(dname, txt)
        found[one.pop("name")] = one
    _require(set(found.keys()) == expected_names,
             f"Skill catalog mismatch: extra={set(found)-expected_names}, missing={expected_names-set(found)}")
    for name, entry in contract_skills(contract).items():
        _check_against_contract(name, found[name], entry)
        del found[name]["_meta"], found[name]["_description"], found[name]["_flag"]
    # Story 8.10 (FR-33): Task hints and the description budget need only the contract and the Skill texts.
    errors = skill_task_hint_errors(skill_texts, contract) + description_budget_errors(contract)
    _require(not errors, "; ".join(errors))
    return {"status": "PASS", "count": len(found), "skills": found}
