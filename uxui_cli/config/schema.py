"""Config schema check for `design.config.json` (alpha.1 code moved unchanged from `uxui_cli/migration.py`, Story 2.1b)."""
from __future__ import annotations

from typing import Any, Mapping, Sequence

from jsonschema import Draft202012Validator, ValidationError

from ..frameworkdata import framework_text
from ..kernel import InvalidError, parse_json

# Framework data path of each supported `schemaVersion` (read through the frameworkdata gate, AD-3).
SCHEMA_FILES: dict[int, str] = {
    1: "schemas/design.config.v1.schema.json",
    2: "schemas/design.config.v2.schema.json",
}


def load_schema(schema_version: int) -> dict[str, Any]:
    if schema_version in SCHEMA_FILES:
        schema: dict[str, Any] = parse_json(framework_text(SCHEMA_FILES[schema_version]))
        return schema
    raise InvalidError(f"Unsupported config schemaVersion: {schema_version}", reason_code="UNSUPPORTED_SCHEMA")


def load_schemas() -> dict[int, dict[str, Any]]:
    """Every supported config schema, read once so a pure planner can validate without IO (Story 2.2)."""
    return {sv: load_schema(sv) for sv in SCHEMA_FILES}


def json_pointer(parts: Sequence[Any]) -> str:
    """RFC 6901 JSON Pointer of a config key (`/scopes/1/name`); `""` is the whole document."""
    return "".join("/" + str(p).replace("~", "~0").replace("/", "~1") for p in parts)


def _error_pointers(e: ValidationError) -> list[str]:
    """JSON Pointer of the key a schema error is about; a missing required key points at that key (Story 5.1)."""
    base = list(e.absolute_path)
    if e.validator in ("required", "dependentRequired") and isinstance(e.instance, dict):
        wanted = e.validator_value if e.validator == "required" else [
            k for deps in e.validator_value.values() for k in deps]
        missing = [k for k in wanted if k not in e.instance]
        if missing:
            return [json_pointer([*base, k]) for k in missing]
    if e.validator == "additionalProperties" and isinstance(e.instance, dict):
        known = set(e.schema.get("properties", {}))
        extra = [k for k in e.instance if k not in known]
        if extra:
            return [json_pointer([*base, k]) for k in extra]
    return [json_pointer(base)]


def config_errors(cfg: Any, *, schemas: Mapping[int, dict[str, Any]] | None = None) -> list[tuple[list[str], str]]:
    """Schema errors of `cfg` as (JSON Pointers of the keys, alpha.1 message text `a/b: message`)."""
    if not isinstance(cfg, dict):  # Story 2.12 (LC-14): an array, string, number or null is an error, never a crash
        return [([""], f"<root>: must be a JSON object, not {type(cfg).__name__}")]
    sv = cfg.get("schemaVersion")
    if sv not in (1, 2):
        return [(["/schemaVersion"], f"schemaVersion: unsupported value {sv!r} (expected 1 or 2)")]
    schema = schemas[sv] if schemas is not None else load_schema(sv)
    validator = Draft202012Validator(schema)
    return [
        (_error_pointers(e), f"{'/'.join(map(str, e.path)) or '<root>'}: {_message(e)}")
        for e in sorted(validator.iter_errors(cfg), key=lambda e: list(map(str, e.path)))
    ]


def _message(e: ValidationError) -> str:
    """The jsonschema message; a refused key (`{"not": {}}`, Story 5.1) gets the schema's `$comment` instead."""
    if e.validator == "not" and e.validator_value == {} and isinstance(e.schema, dict) and "$comment" in e.schema:
        return str(e.schema["$comment"])
    return e.message


def validate_design_config(cfg: dict[str, Any], *, schemas: Mapping[int, dict[str, Any]] | None = None) -> list[str]:
    """Schema errors of `cfg`; with `schemas` (from `load_schemas`) no Framework data is read."""
    return [message for _, message in config_errors(cfg, schemas=schemas)]
