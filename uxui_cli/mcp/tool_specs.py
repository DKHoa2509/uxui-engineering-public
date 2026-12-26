"""Published tool list of `tools/list` (alpha.1 texts; schemas built from the request types, Stories 4.1b, 4.3).

Each tool's `inputSchema` is built from the request type of its service (AD-23): one property per published
field (`kernel.mcp_arg_name`), its JSON type from the field type, `enum` from the declared choices, `default`
from the field default (none for the project, whose default is the server's root, nor for `None`), and
`additionalProperties: false`. `mcp` declares no default or value set of its own. Every tool is read-only
(`annotations.readOnlyHint`, AD-17). `arguments.py` validates every call against these schemas.
"""
from __future__ import annotations

import types
from dataclasses import MISSING, Field, fields
from pathlib import Path
from typing import Any, Union, get_args, get_origin, get_type_hints

from ..context import ContextRequest, DoctorRequest, RulesRequest, StatusRequest
from ..hosts import SkillReadRequest, SkillsListRequest
from ..kernel import arg_of, is_mcp_arg, mcp_arg_name
from ..tokens import TokensRequest
from ..verify import VerifyRequest

# JSON Schema type of each Python type a request field may have.
JSON_TYPES: dict[type, str] = {str: "string", bool: "boolean", int: "integer", Path: "string"}
PROJECT_FIELD = "project"  # its default is the root the server resolved, so the schema publishes none
READ_ONLY_ANNOTATIONS: dict[str, Any] = {"readOnlyHint": True}  # no tool writes to the project (AD-17)

# Tool → (description, request type of its service). alpha.1 texts and order.
TOOL_REQUESTS: dict[str, tuple[str, type]] = {
    "uxui_status": ("Read-only status of a project's UXUI installation, lock pin, config schema, adapters and managed-file drift (no network).", StatusRequest),
    "uxui_doctor": ("Read-only diagnostics: runtime pin integrity, API compatibility, host CLI availability, duplicate skill discovery conflicts, and repair preview.", DoctorRequest),
    "uxui_context": ("Resolve a project's UX/UI context: config, lock pin check, detected stack/components, policy precedence, applicable rule IDs, and gaps.", ContextRequest),
    "uxui_rules": ("Query canonical UX/UI rules filtered by profile, task, MUST/SHOULD/MAY level, or specific rule ID.", RulesRequest),
    "uxui_skills_list": ("List all discoverable portable UXUI skills, their triggers, and release tier.", SkillsListRequest),
    "uxui_skill_read": ("Read a specific canonical SKILL.md instruction document by validated skill name (e.g. 'uxui-audit', 'uxui-build').", SkillReadRequest),
    "uxui_verify": ("Run deterministic read-only verification (package or consumer mode) and return exact PASS/FAIL/NOT_RUN/N/A evidence without modifying project files. Returns a summary; ask for more with part and page.", VerifyRequest),
    "uxui_tokens": ("Inspect available design token modes (themes, densities, brands), contrast pair count, and token bundle summary.", TokensRequest),
}
# alpha.1 argument descriptions (tool → argument → text); presentation only.
ARG_DESCRIPTIONS: dict[str, dict[str, str]] = {
    "uxui_status": {"projectPath": "Optional project path (defaults to server project root)"},
    "uxui_context": {"task": "Optional task description (e.g. 'accessibility', 'table', 'banner', 'ai', 'theme')",
                     "appScope": "App scope whose Rules to return (Story 5.4)",
                     # Story 9.4 (FR-27)
                     "full": "Full text of every Rule entry (default: summary; one Rule in full: uxui_rules ruleId)"},
    "uxui_skill_read": {"skillName": "Lowercase hyphenated skill name, e.g. uxui-audit"},
    "uxui_verify": {"base": "Git revision a changed/staged Scope is taken against",  # Story 3.5
                    "redactPaths": "Every path of the Envelope relative to the project root",  # Story 3.6
                    "appScope": "Run the Checks of this App scope only (Story 5.4)",
                    "part": "What to return: summary (default, under 12 KB; `cut` counts what is left out), one list of the "
                            "Envelope by page, or full (the whole Envelope, some MB for a large project)",
                    "page": "Page of the list named by part, from 1 (50 entries each; pageCount says how many)"},
}


def json_type(hint: Any) -> str:
    """JSON Schema type of a field type; `X | None` is the type of `X` (an argument left out keeps `None`)."""
    if get_origin(hint) in (Union, types.UnionType):
        present = [a for a in get_args(hint) if a is not type(None)]
        if len(present) != 1:
            raise TypeError(f"request field type {hint!r} has no single JSON type")
        hint = present[0]
    return JSON_TYPES[hint]


def _property(f: Field[Any], hint: Any, description: str | None) -> dict[str, Any]:
    prop: dict[str, Any] = {"type": json_type(hint)}
    if description is not None:
        prop["description"] = description
    meta = arg_of(f)
    if meta.choices is not None:
        prop["enum"] = list(meta.choices)
    if f.name != PROJECT_FIELD and not meta.required and f.default is not MISSING and f.default is not None:
        prop["default"] = f.default
    return prop


def input_schema(cls: type, descriptions: dict[str, str] | None = None) -> dict[str, Any]:
    """`inputSchema` of a tool whose service takes request type `cls`."""
    hints = get_type_hints(cls)
    props: dict[str, Any] = {}
    required: list[str] = []
    for f in fields(cls):
        if not is_mcp_arg(f):
            continue
        name = mcp_arg_name(f)
        props[name] = _property(f, hints[f.name], (descriptions or {}).get(name))
        if arg_of(f).required:
            required.append(name)
    schema: dict[str, Any] = {"type": "object", "properties": props, "additionalProperties": False}
    if required:
        schema["required"] = required
    return schema


TOOLS_SPEC: list[dict[str, Any]] = [
    {"name": name, "description": text, "inputSchema": input_schema(cls, ARG_DESCRIPTIONS.get(name)),
     "annotations": dict(READ_ONLY_ANNOTATIONS)}
    for name, (text, cls) in TOOL_REQUESTS.items()
]
