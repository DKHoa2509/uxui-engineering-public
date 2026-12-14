"""Skill text views of the MCP replay parity test (`tests/test_mcp_replay_parity.py`, moved here in Story 8.10).

Each view rewrites one story's intended change to Skill texts the same way on the pre and post side; anything else in
a Skill text must still match.
"""
from __future__ import annotations

from typing import Any


# Story 8.2 (FR-56): generated Skills gained three `metadata` fields from the Workflow contract and a marker naming
# it as source. The pre side's bundled Skills predate that; both sides drop exactly these additions before comparing.
STORY_8_2_METADATA = ("defaultTaskHint", "defaultProfile", "userInvocable")
STORY_8_2_SOURCE = " Source: workflows/workflow-contracts.json."


def story_8_2_view(value: Any) -> Any:
    if isinstance(value, dict):
        out = {k: story_8_2_view(v) for k, v in value.items()}
        if isinstance(out.get("metadata"), dict):
            out["metadata"] = {k: v for k, v in out["metadata"].items() if k not in STORY_8_2_METADATA}
        return out
    if isinstance(value, list):
        return [story_8_2_view(v) for v in value]
    if isinstance(value, str) and STORY_8_2_SOURCE in value:
        lines = [ln for ln in value.split("\n") if not ln.startswith(tuple(f"  {k}: " for k in STORY_8_2_METADATA))]
        return "\n".join(lines).replace(STORY_8_2_SOURCE, "")
    return value


# Story 8.3 (FR-30, SA-06, SA-09): every Skill description was rewritten («Use when … Do not use …») and the four
# explicit-write Skills gained `disable-model-invocation: true`. Both sides mask the description and drop that line.
STORY_8_3_FLAG_LINE = "disable-model-invocation: true"
STORY_8_3_MASK = "<description: Story 8.3>"


def story_8_3_view(value: Any) -> Any:
    if isinstance(value, dict):
        out = {k: story_8_3_view(v) for k, v in value.items()}
        if isinstance(out.get("name"), str) and out["name"].startswith("uxui-") and "description" in out:
            out["description"] = STORY_8_3_MASK
        return out
    if isinstance(value, list):
        return [story_8_3_view(v) for v in value]
    if isinstance(value, str) and "name: uxui-" in value and "\ndescription: " in value:  # SKILL.md text, also embedded
        lines = [STORY_8_3_MASK if ln.startswith("description: ") else ln
                 for ln in value.split("\n") if ln != STORY_8_3_FLAG_LINE]
        return "\n".join(lines)
    return value


# Story 8.10 (FR-33, SA-17): Skill texts name Consumer paths in full, real Rule families and their own Task hint.
# The pre side's old wording is rewritten to the new one; nothing else in a Skill text may differ.
STORY_8_10_REWRITES = (
    ("Never treat `archive/` as normative.", "Never treat archived rulebook copies as normative."),
    ("`uxui context --task <task> --json`", "`uxui context --task context --json`"),
    ("`uxui context --task <area> --json`", "`uxui context --task build --json`"),
    ("(`MBN-*`)", "(`MED-*`) and `vendor/rulebook/profiles/landing-content.md` (`LND-*`)"),
    ("never edit generated `tokens.css`", "never edit generated `vendor/rulebook/tokens/tokens.css`"),
    ("import both `tokens.css` and `runtime.css`",
     "import both `vendor/rulebook/tokens/tokens.css` and `vendor/rulebook/tokens/runtime.css`"),
    ("`patterns/", "`vendor/rulebook/patterns/"),
    ("`profiles/", "`vendor/rulebook/profiles/"),
    ("`tokens/", "`vendor/rulebook/tokens/"),
)


def story_8_10_view(value: Any) -> Any:
    if isinstance(value, dict):
        return {k: story_8_10_view(v) for k, v in value.items()}
    if isinstance(value, list):
        return [story_8_10_view(v) for v in value]
    if isinstance(value, str) and "name: uxui-" in value:
        for old, new in STORY_8_10_REWRITES:
            value = value.replace(new, old)  # back to the old wording first so a rewrite never applies twice
        for old, new in STORY_8_10_REWRITES:
            value = value.replace(old, new)
    return value


def skill_text_view(value: Any) -> Any:
    """The Story 8.2, 8.3 and 8.10 views, in story order."""
    return story_8_10_view(story_8_3_view(story_8_2_view(value)))
