"""Story 4.3 (FR-13; AD-17, AD-23): published tool schemas and CLI flags both follow the request types.

- `tools/list`: every tool is `uxui_*`, read-only (`annotations.readOnlyHint`) and closed
  (`additionalProperties: false`); each `inputSchema` equals the schema this test derives from the request type
  of the tool's service, on its own: names, JSON types, enums and defaults.
- The six tools with a CLI command: every flag of the command maps to a request field (`--kebab-case` of the
  field, or the alias the field declares: `--id`, `--package`, `--config`), or is a `CLI_ONLY_FLAGS` entry of
  the request type with a reason. A field published to MCP has the same name, accepted values and type kind on
  the CLI; a `cli_only` field has a flag and a reason. `uxui_skill_read` and `uxui_tokens` have no CLI command.
"""
from __future__ import annotations

import argparse
import dataclasses
import types
from typing import Any, Union, get_args, get_origin, get_type_hints

import pytest

import uxui_cli.main as cli_main
from uxui_cli import mcp
from uxui_cli.context import ContextRequest, DoctorRequest, RulesRequest, StatusRequest
from uxui_cli.hosts import SkillReadRequest, SkillsListRequest
from uxui_cli.kernel import arg_of
from uxui_cli.tokens import TokensRequest
from uxui_cli.verify import VerifyRequest

# Tool → (request type of its service, CLI command path or None).
TOOLS: dict[str, tuple[type, tuple[str, ...] | None]] = {
    "uxui_status": (StatusRequest, ("status",)),
    "uxui_doctor": (DoctorRequest, ("doctor",)),
    "uxui_context": (ContextRequest, ("context",)),
    "uxui_rules": (RulesRequest, ("rules",)),
    "uxui_skills_list": (SkillsListRequest, ("skills", "list")),
    "uxui_verify": (VerifyRequest, ("verify",)),
    "uxui_skill_read": (SkillReadRequest, None),
    "uxui_tokens": (TokensRequest, None),
}
CLI_TOOLS = [t for t, (_, cmd) in TOOLS.items() if cmd is not None]
EXPECTED_JSON_TYPE = {"str": "string", "bool": "boolean", "Path": "string", "int": "integer"}
HELP_FLAGS = frozenset({"-h", "--help"})


def _spec(tool: str) -> dict[str, Any]:
    return next(t for t in mcp.TOOLS_SPEC if t["name"] == tool)


def _base_type(hint: Any) -> Any:
    if get_origin(hint) in (Union, types.UnionType):
        (hint,) = [a for a in get_args(hint) if a is not type(None)]
    return hint


def _camel(name: str) -> str:
    head, *rest = name.split("_")
    return head + "".join(w[:1].upper() + w[1:] for w in rest)


def derived_properties(cls: type) -> dict[str, dict[str, Any]]:
    """Published arguments of `cls`: name → {type, enum?, default?} (descriptions are presentation only)."""
    hints = get_type_hints(cls)
    out: dict[str, dict[str, Any]] = {}
    for f in dataclasses.fields(cls):
        meta = arg_of(f)
        if meta.cli_only or meta.internal:
            continue
        prop: dict[str, Any] = {"type": EXPECTED_JSON_TYPE[_base_type(hints[f.name]).__name__]}
        if meta.choices:
            prop["enum"] = list(meta.choices)
        # The project's default is the server root; `None` and a required field publish no default.
        if f.name != "project" and not meta.required and f.default not in (dataclasses.MISSING, None):
            prop["default"] = f.default
        out[meta.mcp_name or _camel(f.name)] = prop
    return out


def _subparser(path: tuple[str, ...]) -> argparse.ArgumentParser:
    parser = cli_main.build_parser()
    for name in path:
        sub = next(a for a in parser._actions if isinstance(a, argparse._SubParsersAction))
        parser = sub.choices[name]
    return parser


def _long_flag(action: argparse.Action) -> str:
    return max(action.option_strings, key=len)


def flag_mismatches(parser: argparse.ArgumentParser, cls: type) -> list[str]:
    """Every disagreement between the flags of `parser` and the request type `cls` (empty when they match)."""
    by_flag = {(arg_of(f).cli_flag or "--" + f.name.replace("_", "-")): f for f in dataclasses.fields(cls)}
    cli_only: dict[str, str] = dict(getattr(cls, "CLI_ONLY_FLAGS", {}))
    hints = get_type_hints(cls)
    problems: list[str] = []
    seen: set[str] = set()
    for action in parser._actions:
        if not action.option_strings or set(action.option_strings) <= HELP_FLAGS:
            continue
        flag = _long_flag(action)
        seen.add(flag)
        f = by_flag.get(flag)
        if f is None:
            if not cli_only.get(flag):
                problems.append(f"{flag}: no request field and not declared in CLI_ONLY_FLAGS with a reason")
            continue
        meta = arg_of(f)
        if action.dest != f.name:
            problems.append(f"{flag}: dest {action.dest!r} != field {f.name!r}")
        if action.choices is not None and tuple(action.choices) != meta.choices:
            problems.append(f"{flag}: choices {tuple(action.choices)} != declared {meta.choices}")
        if action.choices is None and meta.choices is not None:
            problems.append(f"{flag}: the field declares choices the flag does not check")
        is_switch = isinstance(action, argparse._StoreTrueAction)
        if is_switch != (_base_type(hints[f.name]) is bool):
            problems.append(f"{flag}: switch={is_switch} but field type {hints[f.name]}")
    for flag, f in by_flag.items():
        meta = arg_of(f)
        if meta.internal or meta.required:
            continue
        if flag not in seen:
            problems.append(f"{flag}: field {f.name!r} has no CLI flag")
        if meta.cli_only is not None and not meta.cli_only.strip():
            problems.append(f"{flag}: cli_only without a reason")
    return problems


def test_story_4_3_every_tool_is_named_uxui_read_only_and_closed() -> None:
    assert sorted(t["name"] for t in mcp.TOOLS_SPEC) == sorted(TOOLS)
    for spec in mcp.TOOLS_SPEC:
        assert spec["name"].startswith("uxui_")
        assert spec["annotations"]["readOnlyHint"] is True, spec["name"]
        assert spec["inputSchema"]["type"] == "object"
        assert spec["inputSchema"]["additionalProperties"] is False, spec["name"]


@pytest.mark.parametrize("tool", list(TOOLS))
def test_story_4_3_input_schema_matches_the_request_type(tool: str) -> None:
    cls, _ = TOOLS[tool]
    published = {name: {k: v for k, v in prop.items() if k != "description"}
                 for name, prop in _spec(tool)["inputSchema"]["properties"].items()}
    assert published == derived_properties(cls)
    required = [_camel(f.name) for f in dataclasses.fields(cls) if arg_of(f).required]
    assert _spec(tool)["inputSchema"].get("required", []) == required


@pytest.mark.parametrize("tool", CLI_TOOLS)
def test_story_4_3_cli_flags_match_the_request_type(tool: str) -> None:
    cls, cmd = TOOLS[tool]
    assert cmd is not None
    assert flag_mismatches(_subparser(cmd), cls) == []


def test_story_4_3_cli_only_flags_are_declared_with_reasons() -> None:
    for tool in CLI_TOOLS:
        cls, _ = TOOLS[tool]
        declared = dict(getattr(cls, "CLI_ONLY_FLAGS", {}))
        assert {"--json", "--format", "--verbose"} <= set(declared), tool
        assert all(reason.strip() for reason in declared.values()), tool
    verify_fields = {f.name: arg_of(f) for f in dataclasses.fields(VerifyRequest)}
    assert verify_fields["config_rel"].cli_flag == "--config" and verify_fields["config_rel"].cli_only
    # Story 3.5's `--base` is a request field published to MCP too, never `cli_only`.
    if "base" in verify_fields:
        assert verify_fields["base"].cli_only is None and "base" in _spec("uxui_verify")["inputSchema"]["properties"]
    assert not any(hasattr(cls, "CLI_ONLY_FLAGS") for cls in (SkillReadRequest, TokensRequest))


def test_story_4_3_flag_without_field_or_declaration_fails_the_check() -> None:
    parser = _subparser(("verify",))
    parser.add_argument("--bogus-flag", default=argparse.SUPPRESS)
    assert flag_mismatches(parser, VerifyRequest) == [
        "--bogus-flag: no request field and not declared in CLI_ONLY_FLAGS with a reason"]


def test_story_4_3_aliases_are_declared_on_the_request_types() -> None:
    def alias(cls: type, name: str) -> tuple[str | None, str | None]:
        meta = arg_of(next(f for f in dataclasses.fields(cls) if f.name == name))
        return meta.mcp_name, meta.cli_flag

    assert alias(RulesRequest, "rule_id") == (None, "--id")
    assert alias(VerifyRequest, "package_mode") == (None, "--package")
    for cls in (StatusRequest, DoctorRequest, ContextRequest, RulesRequest, SkillsListRequest, VerifyRequest,
                SkillReadRequest, TokensRequest):
        assert alias(cls, "project") == ("projectPath", None), cls.__name__
