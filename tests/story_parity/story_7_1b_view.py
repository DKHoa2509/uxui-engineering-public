"""Story 7.1b view of the parity tests (`tests/test_context_parity.py`, `tests/test_mcp_replay_parity.py`).

Story 7.1b (FR-51) changed on purpose the text of Rule `FND-001` (`core/foundations.md`, `passWhen`), `AGENTS.md`
sections 4 and 6, the Skills `uxui-build` / `uxui-verify`, the Workflow contract (`invariants`, `uxui-verify`
`description`) and the MCP `initialize` `instructions`. The pairs (new text, text before) are read from git: each
source as of `BEFORE_STORY_7_1B` (the Story 7.1a commit) against this checkout, so the view never copies a sentence.
Both sides rewrite every string from the new text back to the old one; anything else must still match.
"""
from __future__ import annotations

import ast
import difflib
import json
import subprocess
from functools import lru_cache
from pathlib import Path
from typing import Any

from .frontend_architecture import previous_metadata

ROOT = Path(__file__).resolve().parents[2]
BEFORE_STORY_7_1B = "49ad917"
GIT_TIMEOUT_SEC = 60
TEXT_SOURCES = ("core/foundations.md", "AGENTS.md", "skills/uxui-build/SKILL.md", "skills/uxui-verify/SKILL.md")
MCP_SERVER = "uxui_cli/mcp/server.py"
INSTRUCTIONS_NAME = "INSTRUCTIONS"


def _before(rel: str) -> str:
    return subprocess.run(["git", "show", f"{BEFORE_STORY_7_1B}:{rel}"], cwd=ROOT, check=True, capture_output=True,
                          text=True, timeout=GIT_TIMEOUT_SEC).stdout


def _line_pairs(old: str, new: str) -> list[tuple[str, str]]:
    a, b = old.splitlines(), new.splitlines()
    pairs: list[tuple[str, str]] = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag == "insert":
            pairs.append(("\n" + "\n".join(b[j1:j2]), ""))
        elif tag == "replace":
            pairs.append(("\n".join(b[j1:j2]), "\n".join(a[i1:i2])))
    return pairs


def _json_pairs(rel: str) -> list[tuple[str, str]]:
    def strings(value: Any) -> list[str]:
        if isinstance(value, dict):
            return [s for v in value.values() for s in strings(v)]
        if isinstance(value, list):
            return [s for v in value for s in strings(v)]
        return [value] if isinstance(value, str) else []
    old = strings(json.loads(_before(rel)))
    current = json.loads((ROOT / rel).read_text(encoding="utf-8"))
    if rel == "governance/rule-metadata.json":
        current = previous_metadata(current)  # alpha.4 adds five Rules, not a change to any Story 7.1b pair
    new = strings(current)
    return [(n, o) for o, n in zip(old, new) if o != n] if len(old) == len(new) else []


def _instructions() -> tuple[str, str]:
    def value(text: str) -> str:  # the module's string constant, read without importing `mcp` internals (AD-1)
        node = next(n for n in ast.parse(text).body if isinstance(n, ast.Assign)
                    and any(isinstance(t, ast.Name) and t.id == INSTRUCTIONS_NAME for t in n.targets))
        return str(ast.literal_eval(node.value))

    return value((ROOT / MCP_SERVER).read_text(encoding="utf-8")), value(_before(MCP_SERVER))


@lru_cache(maxsize=1)
def story_7_1b_pairs() -> tuple[tuple[str, str], ...]:
    pairs = [p for rel in TEXT_SOURCES for p in _line_pairs(_before(rel), (ROOT / rel).read_text(encoding="utf-8"))]
    pairs += _json_pairs("governance/rule-metadata.json") + _json_pairs("workflows/workflow-contracts.json")
    pairs.append(_instructions())
    return tuple(sorted((p for p in pairs if p[0]), key=lambda p: len(p[0]), reverse=True))  # longest first


def story_7_1b_view(value: Any) -> Any:
    """`value` with every Story 7.1b text rewritten to the text before it."""
    if isinstance(value, dict):
        return {k: story_7_1b_view(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return type(value)(story_7_1b_view(v) for v in value)
    if isinstance(value, str):
        for new, old in story_7_1b_pairs():
            value = value.replace(new, old)
    return value
