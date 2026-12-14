"""Validator of the Managed block body (Story 8.7; FR-32; NFR-7; audit SA-14, SA-18).

`managed_body_errors(body)` names every part that is missing: the three sections (CLI resolution order, Skill table,
no-UI rule), the Token bridge sentence, and it refuses an absolute path or a Vietnamese letter. Pure.
`contract_managed_body_errors(contract)` runs it on the body of every non-empty combination of Hosts
(`tools/validate_skills.py`).
"""
from __future__ import annotations

import re
import unicodedata
from itertools import combinations

from .cli_resolution import CLI_RESOLUTION_ORDER
from .managed_block import (NO_UI_SENTENCE, SECTION_CLI, SECTION_NO_UI, SECTION_SKILLS, SECTION_TOKEN_BRIDGE,
                            SKILL_TABLE_HEAD, TOKEN_BRIDGE_SENTENCE, managed_instruction_body)
from .skill_check import ABSOLUTE_PATH_RE
from .skill_rows import skill_catalog
from .table import HOST_INSTRUCTION_READS

# Placeholder version and profile for the contract check: the checked parts of the body do not depend on them.
_CHECK_VERSION, _CHECK_PROFILES = "0.0.0", ("saas-erp-crm",)

_VOWELS = "aăâeêioôơuưy"
# Grave, acute, tilde, hook above, dot below: the five Vietnamese tone marks.
_TONE_MARKS = ("", "̀", "́", "̃", "̉", "̣")
_LETTERS = {unicodedata.normalize("NFC", v + t) for v in _VOWELS for t in _TONE_MARKS} | {"đ"}
# Every Vietnamese letter that is not plain ASCII, both cases (NFR-7: agent-facing text is English).
VIETNAMESE_LETTERS = frozenset(c for low in _LETTERS for c in (low, low.upper()) if not c.isascii())


def vietnamese_letters(text: str) -> list[str]:
    """Vietnamese letters with diacritics in `text`, in order (NFC first, so decomposed text counts too)."""
    return [c for c in unicodedata.normalize("NFC", text) if c in VIETNAMESE_LETTERS]


def _section(body: str, heading: str) -> str | None:
    """Text under `heading` up to the next `###` heading; None when the heading is missing."""
    lines = body.split("\n")
    if heading not in lines:
        return None
    start = lines.index(heading) + 1
    end = next((i for i in range(start, len(lines)) if lines[i].startswith("### ")), len(lines))
    return "\n".join(lines[start:end])


def managed_body_errors(body: str) -> list[str]:
    """Every missing or wrong part of a Managed block body (empty = valid)."""
    errors: list[str] = []
    cli = _section(body, SECTION_CLI)
    if cli is None or not all(s.description in cli for s in CLI_RESOLUTION_ORDER):
        errors.append(f"section '{SECTION_CLI}' with the CLI resolution order is missing")
    skills = _section(body, SECTION_SKILLS)
    rows = [ln for ln in (skills or "").split("\n") if ln.startswith("| `")]
    if skills is None or not all(h in skills for h in SKILL_TABLE_HEAD) or not rows:
        errors.append(f"section '{SECTION_SKILLS}' with the Skill table is missing")
    no_ui = _section(body, SECTION_NO_UI)
    if no_ui is None or NO_UI_SENTENCE not in no_ui:
        errors.append(f"section '{SECTION_NO_UI}' with the no-UI rule is missing")
    bridge = _section(body, SECTION_TOKEN_BRIDGE)
    if bridge is None or TOKEN_BRIDGE_SENTENCE not in bridge:
        errors.append("the Token bridge sentence is missing")
    if ABSOLUTE_PATH_RE.search(body):
        errors.append("the body holds an absolute path")
    if vietnamese_letters(body):
        errors.append("the body holds Vietnamese letters (NFR-7: English only)")
    return errors


def contract_managed_body_errors(contract: dict) -> list[str]:
    """Errors of the body rendered from `contract` for every non-empty combination of Hosts (Story 8.7, FR-32)."""
    hosts = list(HOST_INSTRUCTION_READS)
    catalog = skill_catalog(contract)
    errors: list[str] = []
    for size in range(1, len(hosts) + 1):
        for combo in combinations(hosts, size):
            body = managed_instruction_body(_CHECK_VERSION, list(combo), list(_CHECK_PROFILES), catalog)
            errors += [f"Managed block for {','.join(combo)}: {e}" for e in managed_body_errors(body)]
    return errors
