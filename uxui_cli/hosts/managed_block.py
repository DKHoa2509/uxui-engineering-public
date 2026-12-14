"""Body of the Managed block written into Host instruction files (Story 2.1b moved the alpha.1 text here; AD-16).

Story 8.7 (FR-32; SA-14, SA-18): the body has three sections an agent needs — the `uxui` CLI resolution order
(`cli_resolution.CLI_RESOLUTION_ORDER`, Story 8.6), the Skill table (one row per Skill of the target Runtime's
Workflow contract with its `Use when` sentence) and the rule not to activate for work without UI — plus the Token
bridge sentence. English only (NFR-7), no absolute path. `managed_block_check.managed_body_errors` validates it.
Only the body lives here. Markers, parsing and merging stay in `lifecycle` (AD-8).
"""
from __future__ import annotations

from collections.abc import Iterable, Sequence

from .cli_resolution import CLI_COMMAND, CLI_RESOLUTION_ORDER
from .skill_rows import SkillRow
from .skill_cover import plan_skill_cover
from .table import HOST_SKILL_READ_DIRS

BODY_TITLE = "## UXUI Engineering Framework (Managed Block)"
SECTION_CLI = "### Run the uxui CLI"
SECTION_SKILLS = "### Pick a Skill"
SECTION_NO_UI = "### No UI, no Framework"
SECTION_TOKEN_BRIDGE = "### Token bridge"
# Kinds of work the no-UI rule names (FR-32: backend, API, SQL, infrastructure).
NO_UI_WORK = ("backend", "API", "SQL", "infrastructure")
NO_UI_SENTENCE = (f"Do not activate any UXUI Skill or run `{CLI_COMMAND}` for work without a user interface: "
                  f"{', '.join(NO_UI_WORK[:-1])} or {NO_UI_WORK[-1]} tasks.")
# Story 7.1b sentence (same recognition condition as rule FND-001; the owner decision of 2026-12-12: a repo that uses
# a Token bridge never gets PASS).
TOKEN_BRIDGE_SENTENCE = ("Tokens declared in an approved Token bridge (the same condition rule FND-001 uses) raise no "
                         "Issue, but a repo that uses a Token bridge, approved or not, gets `NO_NEW_ISSUES` "
                         "(`TOKEN_BRIDGE_ACTIVE`), never `PASS`; only Framework tokens give `PASS`.")
SKILL_TABLE_HEAD = ("| Skill | Use when |", "| --- | --- |")
NO_USE_WHEN = "read the Skill's `SKILL.md` description first"


def _cli_lines() -> list[str]:
    order = "; ".join(f"({i}) {s.description}" for i, s in enumerate(CLI_RESOLUTION_ORDER, 1))
    return [
        SECTION_CLI,
        f"- Resolve the `{CLI_COMMAND}` command in this order: {order}. If none resolves, stop and say so; never "
        "guess another path.",
        "- Read `design.config.json` and `vendor/rulebook/RULEBOOK.md` before UI edits.",
        "- Run `uxui verify --scope changed --json` (or `--scope full --release`) to verify; never fabricate PASS. "
        "`NO_NEW_ISSUES` and `PARTIAL` are not `PASS`.",
        "- Do not edit generated files under `vendor/rulebook/` or `.uxui/lock.json` manually.",
    ]


def _cell(text: str) -> str:
    return text.replace("|", "\\|")


def _skill_lines(hosts: Sequence[str], catalog: Iterable[SkillRow]) -> list[str]:
    dirs = plan_skill_cover(hosts, HOST_SKILL_READ_DIRS).directories
    where = " and ".join(f"`{d}/`" for d in dirs) or "the Skill folders of the configured hosts"
    rows = [f"| `{r.name}` | {_cell(r.use_when or NO_USE_WHEN)} |" for r in catalog]
    lines = [SECTION_SKILLS, f"Skills are installed in {where}; read a Skill's `SKILL.md` before using it."]
    if not rows:
        return [*lines, f"This Runtime lists no Skill; run `{CLI_COMMAND} skills list --json`."]
    return [*lines, "", *SKILL_TABLE_HEAD, *rows]


def managed_instruction_body(runtime_version: str, hosts: list[str], profiles: list[str],
                             catalog: Iterable[SkillRow] = ()) -> str:
    """The body for `hosts`, with the Skill table of `catalog` (the target Runtime's Workflow contract)."""
    return "\n".join([
        BODY_TITLE,
        f"- Runtime version: `{runtime_version}` (pinned in `.uxui/lock.json`)",
        f"- Active profiles: `{', '.join(profiles) if profiles else 'no-ui'}`",
        f"- Configured hosts: `{', '.join(hosts)}`",
        "",
        *_cli_lines(),
        "",
        *_skill_lines(hosts, catalog),
        "",
        SECTION_NO_UI,
        f"- {NO_UI_SENTENCE}",
        "- A project whose `design.config.json` has `platform: \"no-ui\"` uses no UXUI Skill.",
        "",
        SECTION_TOKEN_BRIDGE,
        f"- {TOKEN_BRIDGE_SENTENCE}",
    ])


def legacy_managed_instruction_body(runtime_version: str, hosts: list[str], profiles: list[str]) -> str:
    """The six-line alpha.1 / alpha.2 body. Only recovery uses it, to prove a block an older CLI wrote."""
    return "\n".join([
        BODY_TITLE,
        f"- Runtime version: `{runtime_version}` (pinned in `.uxui/lock.json`)",
        f"- Active profiles: `{', '.join(profiles) if profiles else 'no-ui'}`",
        f"- Configured hosts: `{', '.join(hosts)}`",
        "- Read `design.config.json` and `vendor/rulebook/RULEBOOK.md` before UI edits.",
        "- Run `uxui verify --scope changed --json` (or `--scope full --release`) to verify; never fabricate PASS.",
        "- Do not edit generated files under `vendor/rulebook/` or `.uxui/lock.json` manually.",
    ])
