"""`prompts/list` and `prompts/get` (alpha.1 prompts, Story 4.1b). Each prompt wraps the Skill of the same name."""
from __future__ import annotations

import json
from typing import Any

PROMPTS_SPEC: dict[str, dict[str, Any]] = {
    "uxui-audit": {
        "name": "uxui-audit",
        "description": "Run a read-only UX/UI audit grounded in the project's pinned rulebook and deterministic verifier.",
        "arguments": [{"name": "scope", "description": "Files or route to audit", "required": False}],
    },
    "uxui-review": {
        "name": "uxui-review",
        "description": "Review a UI diff against applicable MUST/SHOULD rules with severity, rule IDs, and evidence.",
        "arguments": [{"name": "target", "description": "Diff or PR scope", "required": False}],
    },
    "uxui-design": {
        "name": "uxui-design",
        "description": "Produce a UX/UI specification covering states, accessibility, tokens, and failure paths before coding.",
        "arguments": [{"name": "feature", "description": "Feature or screen to design", "required": True}],
    },
    "uxui-verify": {
        "name": "uxui-verify",
        "description": "Execute deterministic verification and produce an honest PASS/FAIL/NOT_RUN/N/A ledger.",
        "arguments": [{"name": "scope", "description": "changed or full", "required": False}],
    },
}


def prompt_result(name: str, args: Any, skill_text: str) -> dict[str, Any]:
    """`prompts/get` result of prompt `name` (a key of `PROMPTS_SPEC`) over its Skill text."""
    return {
        "description": PROMPTS_SPEC[name]["description"],
        "messages": [
            {
                "role": "user",
                "content": {
                    "type": "text",
                    "text": f"Follow skill `{name}` strictly (arguments={json.dumps(args, ensure_ascii=False)}):\n\n{skill_text}",
                },
            }
        ],
    }
