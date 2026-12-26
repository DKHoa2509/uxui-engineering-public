"""JSON form of the facts schema (Story 6.1, AD-10): `facts_document`, its JSON Schema and validation.

Facts live in memory only (no file on disk, so AD-22 does not list them); the JSON form exists for the golden tests of
each Source adapter and for any later transport. Field names are camelCase like the Envelope's.
"""
from __future__ import annotations

from typing import Any

import jsonschema

from .click_paths import KEYBOARD_STATES
from .control_names import CONTENT_STATES
from .facts import (
    AT_RULE,
    CLASS_TOKEN,
    CUSTOM_PROPERTY,
    DECLARATION,
    DIAGNOSTIC_KINDS,
    ELEMENT,
    FACT_KINDS,
    FACTS_SCHEMA_VERSION,
    AtRuleFact,
    ClassTokenFact,
    CssValueToken,
    DeclarationFact,
    Diagnostic,
    ElementFact,
    Fact,
    SourceFacts,
)

_POSITION = {"type": "integer", "minimum": 1}
_COMMON = {"kind": {"enum": list(FACT_KINDS)}, "file": {"type": "string"}, "line": _POSITION, "column": _POSITION,
           "snippet": {"type": "string"}}
_COMMON_REQUIRED = ["kind", "file", "line", "column", "snippet"]


def _kind(kind: str, props: dict[str, Any], required: list[str]) -> dict[str, Any]:
    return {"if": {"properties": {"kind": {"const": kind}}},
            "then": {"properties": props, "required": required}}


_DECLARATION_PROPS = {"property": {"type": "string"}, "value": {"type": "string"}, "important": {"type": "boolean"},
                      "valueTokens": {"type": "array", "items": {"$ref": "#/$defs/valueToken"}},
                      "context": {"type": "array", "items": {"type": "string"}}}  # Story 7.2
FACTS_JSON_SCHEMA: dict[str, Any] = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "title": "uxui verify facts",
    "type": "object",
    "additionalProperties": False,
    "required": ["schemaVersion", "file", "facts", "diagnostics"],
    "properties": {
        "schemaVersion": {"const": FACTS_SCHEMA_VERSION},
        "file": {"type": "string"},
        "facts": {"type": "array", "items": {"$ref": "#/$defs/fact"}},
        "diagnostics": {"type": "array", "items": {
            "type": "object", "additionalProperties": False,
            "required": [*(_COMMON_REQUIRED), "message"],
            "properties": {**_COMMON, "kind": {"enum": list(DIAGNOSTIC_KINDS)}, "message": {"type": "string"}}}},
    },
    "$defs": {
        "valueToken": {
            "type": "object", "additionalProperties": False, "required": ["type", "line", "column"],
            "properties": {"type": {"type": "string"}, "line": _POSITION, "column": _POSITION,
                           "value": {"type": ["string", "number"]}, "unit": {"type": "string"},
                           "name": {"type": "string"},
                           "children": {"type": "array", "items": {"$ref": "#/$defs/valueToken"}}},
        },
        "fact": {
            "type": "object", "required": _COMMON_REQUIRED, "properties": _COMMON,
            "allOf": [
                _kind(DECLARATION, _DECLARATION_PROPS, list(_DECLARATION_PROPS)),
                _kind(CUSTOM_PROPERTY, _DECLARATION_PROPS, list(_DECLARATION_PROPS)),
                _kind(AT_RULE, {"name": {"type": "string"}, "prelude": {"type": "string"},
                                "supported": {"type": "boolean"},
                                "preludeTokens": {"type": "array", "items": {"$ref": "#/$defs/valueToken"}}},
                      ["name", "prelude", "supported", "preludeTokens"]),
                _kind(ELEMENT, {"tag": {"type": "string"}, "elementId": _POSITION, "attributes": {
                    "type": "array", "items": {"type": "array", "prefixItems": [{"type": "string"},
                                                                                {"type": ["string", "null"]}],
                                               "minItems": 2, "maxItems": 2}}, "parentId": _POSITION,
                    "content": {"enum": list(CONTENT_STATES)},
                    "keyboard": {"enum": list(KEYBOARD_STATES)}}, ["tag", "attributes", "elementId"]),
                _kind(CLASS_TOKEN, {"raw": {"type": "string"}, "elementId": _POSITION,
                                    "variants": {"type": "array", "items": {"type": "string"}},
                                    "choice": {"type": "array", "minItems": 1, "items": {
                                        "type": "array", "items": {"type": "string"}, "minItems": 2, "maxItems": 2}},
                                    "alpha": {"type": "number", "minimum": 0, "maximum": 1},
                                    "declarations": {"type": ["array", "null"], "items": {
                                        "type": "object", "additionalProperties": False,
                                        "required": ["property", "value"],
                                        "properties": {"property": {"type": "string"}, "value": {"type": "string"}}}}},
                      ["raw", "declarations", "variants"]),
            ],
        },
    },
}


def _token_json(t: CssValueToken) -> dict[str, Any]:
    out: dict[str, Any] = {"type": t.type, "line": t.line, "column": t.column}
    for key, value in (("value", t.value), ("unit", t.unit), ("name", t.name)):
        if value is not None:
            out[key] = value
    if t.children:
        out["children"] = [_token_json(c) for c in t.children]
    return out


def fact_json(fact: Fact) -> dict[str, Any]:
    """One fact as JSON (camelCase fields)."""
    out: dict[str, Any] = {"kind": fact.kind, "file": fact.file, "line": fact.line, "column": fact.column,
                           "snippet": fact.snippet}
    if isinstance(fact, DeclarationFact):
        out.update(property=fact.property, value=fact.value, important=fact.important,
                   valueTokens=[_token_json(t) for t in fact.value_tokens], context=list(fact.context))
    elif isinstance(fact, AtRuleFact):
        out.update(name=fact.name, prelude=fact.prelude, supported=fact.supported,
                   preludeTokens=[_token_json(t) for t in fact.prelude_tokens])
    elif isinstance(fact, ElementFact):
        out.update(tag=fact.tag, attributes=[list(a) for a in fact.attributes], elementId=fact.element_id)
        out.update({k: v for k, v in (("parentId", fact.parent_id), ("content", fact.content),
                                                ("keyboard", fact.keyboard)) if v is not None})
    elif isinstance(fact, ClassTokenFact):
        out.update(raw=fact.raw, declarations=None if fact.declarations is None else
                   [{"property": p, "value": v} for p, v in fact.declarations], variants=list(fact.variants))
        if fact.element_id is not None:  # a class outside any JSX element (`.ts`) has none (Story 6.4)
            out["elementId"] = fact.element_id
        if fact.alpha is not None:
            out["alpha"] = fact.alpha
        if fact.choice:
            out["choice"] = [list(c) for c in fact.choice]
    return out


def _diagnostic_json(d: Diagnostic) -> dict[str, Any]:
    return {"kind": d.kind, "file": d.file, "line": d.line, "column": d.column, "snippet": d.snippet,
            "message": d.message}


def facts_document(source: SourceFacts) -> dict[str, Any]:
    """The facts of one file as a JSON document of schema version `FACTS_SCHEMA_VERSION`."""
    return {"schemaVersion": FACTS_SCHEMA_VERSION, "file": source.file,
            "facts": [fact_json(f) for f in source.facts],
            "diagnostics": [_diagnostic_json(d) for d in source.diagnostics]}


def facts_schema_errors(document: Any) -> list[str]:
    """Validation errors of a facts document against `FACTS_JSON_SCHEMA` (empty when valid)."""
    validator = jsonschema.Draft202012Validator(FACTS_JSON_SCHEMA)
    return [f"{'/'.join(map(str, e.absolute_path))}: {e.message}" for e in validator.iter_errors(document)]
