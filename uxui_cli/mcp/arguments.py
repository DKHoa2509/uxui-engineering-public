"""Tool arguments checked with `jsonschema` against the published `inputSchema` (FR-13; AD-17; Story 4.3, MV-05).

An argument that breaks the schema never reaches a service: the tool result is `isError` with the Reason code
`INVALID_ARGUMENTS` and one entry per bad argument, its JSON Pointer path and the schema message. Nothing is
coerced (`"false"` is not a boolean) and nothing is dropped (an unknown argument is an error).
"""
from __future__ import annotations

from typing import Any

from jsonschema import Draft202012Validator, ValidationError

from ..kernel import Status, UxuiError, exit_code
from .tool_specs import TOOLS_SPEC

INVALID_ARGUMENTS = "INVALID_ARGUMENTS"
ADDITIONAL_PROPERTIES = "additionalProperties"  # the schema keyword whose error names no path of its own

_VALIDATORS: dict[str, Draft202012Validator] = {}
for _spec in TOOLS_SPEC:
    Draft202012Validator.check_schema(_spec["inputSchema"])
    _VALIDATORS[_spec["name"]] = Draft202012Validator(_spec["inputSchema"])


def _pointer(parts: list[Any]) -> str:
    """RFC 6901 JSON Pointer of an argument path (`""` is the arguments object itself)."""
    return "".join("/" + str(p).replace("~", "~0").replace("/", "~1") for p in parts)


def _entries(err: ValidationError) -> list[dict[str, str]]:
    path = list(err.absolute_path)
    if err.validator == ADDITIONAL_PROPERTIES and isinstance(err.instance, dict) and isinstance(err.schema, dict):
        known = err.schema.get("properties", {})
        return [{"path": _pointer([*path, k]), "message": f"unknown argument {k!r}"}
                for k in sorted(err.instance) if k not in known]
    return [{"path": _pointer(path), "message": err.message}]


def argument_errors(tool: str, args: Any) -> list[dict[str, str]]:
    """Every schema violation of `args` for `tool`, sorted by path then message (empty when valid)."""
    out: list[dict[str, str]] = []
    for err in _VALIDATORS[tool].iter_errors(args):
        out.extend(_entries(err))
    return sorted(out, key=lambda e: (e["path"], e["message"]))


def invalid_arguments_result(tool: str, errors: list[dict[str, str]]) -> dict[str, Any]:
    """Tool payload of a call whose arguments break the schema (the CLI error Envelope fields plus `errors`)."""
    paths = ", ".join(e["path"] or "(arguments)" for e in errors)
    return {
        "status": Status.ERROR.value,
        "reasonCode": INVALID_ARGUMENTS,
        "error": f"Invalid arguments for {tool}: {paths}",
        "exitCode": exit_code(Status.ERROR, INVALID_ARGUMENTS),
        "errors": errors,
    }


def refused_call_result(err: UxuiError) -> dict[str, Any]:
    """Tool payload of a call refused for its project or arguments (Story 4.4): the CLI error Envelope fields,
    plus the added fields the error carries (Story 9.2: `suggestions` of `TASK_HINT_NO_MATCH`)."""
    return {"status": Status.ERROR.value, "reasonCode": err.reason_code, "error": str(err), "exitCode": err.exit_code,
            **err.fields}
