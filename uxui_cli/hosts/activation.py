"""Skill activation gating (Story 8.3, FR-30; AD-15, AD-16; audit SA-06, SA-09).

Two concerns, both pure:
- `description_errors`: a Skill `description` (the only text a Host loads before activating a Skill) must hold a
  sentence starting `Use when` and one starting `Do not use`, within the Agent Skills 1024-character limit.
- The no-implicit-invocation flags: derived only from the Workflow contract `mode` (`explicit-write`), never
  declared anywhere else. `HOST_IMPLICIT_INVOCATION_FLAGS` (`table.py`) says which Host reads which flag;
  `invocation_flag_errors` checks a Projection (path -> text) against the contract for every Host that has one.
"""
from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from typing import Any

from .table import CLAUDE_FLAG, CODEX_FLAG, CODEX_POLICY_FILE, CODEX_POLICY_KEY, HOST_IMPLICIT_INVOCATION_FLAGS

# The one mode whose Skills a Host may run only when the user invokes them by name.
EXPLICIT_WRITE_MODE = "explicit-write"
# Agent Skills spec (agentskills.io/specification): `description` holds 1..1024 characters.
MAX_DESCRIPTION_CHARS = 1024
# A sentence starts at the start of the text or after `.`, `!`, `?` plus whitespace.
_SENTENCE_START = r"(?:^|[.!?]\s+)"
USE_WHEN_RE = re.compile(_SENTENCE_START + r"Use when\b")
DO_NOT_USE_RE = re.compile(_SENTENCE_START + r"Do not use\b")
CODEX_POLICY_TEXT = f"policy:\n  {CODEX_POLICY_KEY}: false\n"
SKILL_MD = "SKILL.md"
_FRONTMATTER_OPEN, _FRONTMATTER_CLOSE = "---\n", "\n---"


def description_errors(name: str, description: str) -> list[str]:
    """Why `description` of Skill `name` fails the activation gate (empty = passes); every message names the Skill."""
    errors = []
    if not USE_WHEN_RE.search(description):
        errors.append(f"{name}: description lacks a sentence starting 'Use when'")
    if not DO_NOT_USE_RE.search(description):
        errors.append(f"{name}: description lacks a sentence starting 'Do not use'")
    if len(description) > MAX_DESCRIPTION_CHARS:
        errors.append(f"{name}: description is {len(description)} characters (limit {MAX_DESCRIPTION_CHARS})")
    return errors


def implicit_invocation_disabled(entry: Mapping[str, Any]) -> bool:
    """True when the contract entry's `mode` forbids a Host from activating the Skill on its own."""
    return entry["mode"] == EXPLICIT_WRITE_MODE


def skill_policy_files(entry: Mapping[str, Any]) -> dict[str, str]:
    """Extra files (path under the Skill directory -> text) the flag needs: Codex's policy for explicit-write."""
    return {CODEX_POLICY_FILE: CODEX_POLICY_TEXT} if implicit_invocation_disabled(entry) else {}


def _frontmatter(text: str) -> dict[str, Any]:
    import yaml  # only the check needs it; the `hosts` barrel loads with every command

    if not text.startswith(_FRONTMATTER_OPEN):
        return {}
    end = text.find(_FRONTMATTER_CLOSE, len(_FRONTMATTER_OPEN))
    loaded = yaml.safe_load(text[len(_FRONTMATTER_OPEN):end]) if end != -1 else None
    return loaded if isinstance(loaded, dict) else {}


def _codex_flag_set(text: str | None) -> bool:
    import yaml

    loaded = yaml.safe_load(text) if text is not None else None
    policy = loaded.get("policy") if isinstance(loaded, dict) else None
    return isinstance(policy, dict) and policy.get(CODEX_POLICY_KEY) is False


def _flag_set(host_flag: str, files: Mapping[str, str], skill_dir: str) -> bool:
    if host_flag == CLAUDE_FLAG:
        return _frontmatter(files.get(f"{skill_dir}/{SKILL_MD}", "")).get(CLAUDE_FLAG) is True
    if host_flag == CODEX_FLAG:
        return _codex_flag_set(files.get(f"{skill_dir}/{CODEX_POLICY_FILE}"))
    raise ValueError(f"no reader for Host flag {host_flag!r}")


def invocation_flag_errors(files: Mapping[str, str], contract: Mapping[str, Any],
                           host_dirs: Mapping[str, str], hosts: Iterable[str] | None = None) -> list[str]:
    """Flag errors of a Projection: `files` path -> text, `host_dirs` Host -> its Skill directory in `files`.

    Every `explicit-write` Skill carries the flag of each Host that has one; every other Skill carries none.
    A Host whose flag is None in `HOST_IMPLICIT_INVOCATION_FLAGS` (Gemini CLI, Antigravity) is never checked.
    """
    errors = []
    for host in hosts if hosts is not None else host_dirs:
        host_flag = HOST_IMPLICIT_INVOCATION_FLAGS.get(host)
        if host_flag is None or host not in host_dirs:
            continue
        for entry in contract["skills"]:
            skill_dir = f"{host_dirs[host]}/{entry['name']}"
            want, got = implicit_invocation_disabled(entry), _flag_set(host_flag, files, skill_dir)
            if want and not got:
                errors.append(f"{entry['name']}: host {host} lacks flag {host_flag} (mode {EXPLICIT_WRITE_MODE})")
            elif got and not want:
                errors.append(f"{entry['name']}: host {host} carries flag {host_flag} but mode is {entry['mode']}")
    return errors
