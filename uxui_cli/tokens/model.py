"""Pure DTCG 2025.10 subset model: flatten, value validation, alias resolution, layer rules (Story 1.2b).

Moved verbatim from alpha.1 `tools/build_tokens.py`; error text is unchanged, errors are `InvalidError`.
"""
from __future__ import annotations

import math
import re
from typing import Any

from ..kernel import require

REF = re.compile(r"^\{([a-z0-9.-]+)\}$")
NAME = re.compile(r"^[a-z0-9][a-z0-9-]*$")
META = {"$description", "$extensions", "$deprecated", "$type"}
LAYERS = ("primitive", "semantic", "component")
# CSS generic family keywords are emitted bare; every other family name is quoted.
GENERIC_FONT_FAMILIES = ("system-ui", "-apple-system", "serif", "sans-serif", "monospace", "cursive", "fantasy")


def css_name(path: str) -> str:
    return "--ds-" + path.replace(".", "-")


def metadata(value: dict[str, Any], path: str) -> None:
    if "$description" in value:
        require(isinstance(value["$description"], str), "Invalid description " + path)
    if "$extensions" in value:
        require(isinstance(value["$extensions"], dict), "Invalid extensions " + path)
    if "$deprecated" in value:
        require(type(value["$deprecated"]) in (bool, str), "Invalid deprecated " + path)


def flatten(doc: Any, prefix: str = "", inherited: dict[str, Any] | None = None) -> dict[str, dict[str, Any]]:
    require(isinstance(doc, dict), "Expected token/group: " + prefix)
    metadata(doc, prefix)
    inherited = dict(inherited or {})
    for k in ("$type", "$deprecated"):
        if k in doc:
            inherited[k] = doc[k]
    out: dict[str, dict[str, Any]] = {}
    for key, value in doc.items():
        if key in META:
            continue
        require(NAME.fullmatch(key), "Invalid key " + key)
        path = f"{prefix}.{key}" if prefix else key
        require(isinstance(value, dict), "Expected object " + path)
        metadata(value, path)
        if "$value" in value:
            require(set(value) <= META | {"$value"}, "Unexpected token fields: " + path)
            entry = {**inherited, **value}
            require("$type" in entry, "Missing type: " + path)
            require(
                isinstance(entry.get("$description"), str) and entry["$description"].strip(),
                "Missing description (internal policy): " + path,
            )
            out[path] = entry
        else:
            out.update(flatten(value, path, inherited))
    return out


def num(v: Any) -> bool:
    return type(v) in (int, float) and math.isfinite(v)


def dimension(v: Any, units: tuple[str, ...], nonnegative: bool = False) -> bool:
    return (
        isinstance(v, dict)
        and set(v) == {"value", "unit"}
        and num(v["value"])
        and v["unit"] in units
        and (not nonnegative or v["value"] >= 0)
    )


def color(v: Any) -> bool:
    return (
        isinstance(v, dict)
        and {"colorSpace", "components"} <= set(v) <= {"colorSpace", "components", "alpha", "hex"}
        and ("hex" not in v or (isinstance(v["hex"], str) and bool(re.fullmatch(r"#[0-9a-fA-F]{6}", v["hex"]))))
        and v["colorSpace"] == "srgb"
        and isinstance(v["components"], list)
        and len(v["components"]) == 3
        and all(num(x) and 0 <= x <= 1 for x in v["components"])
        and num(v.get("alpha", 1))
        and 0 <= v.get("alpha", 1) <= 1
    )


def _font_name(x: Any) -> bool:
    return isinstance(x, str) and bool(x.strip()) and not any(c in x for c in "\r\n<>")


def _shadow(v: Any) -> bool:
    keys = ("offsetX", "offsetY", "blur", "spread")
    return (
        isinstance(v, dict)
        and set(v) in ({"color", *keys}, {"color", *keys, "inset"})
        and color(v["color"])
        and all(dimension(v[k], ("px", "rem"), k == "blur") for k in keys)
        and type(v.get("inset", False)) is bool
    )


def valid_value(t: str, v: Any) -> bool:
    if t == "color":
        return color(v)
    if t == "dimension":
        return dimension(v, ("px", "rem"), True)
    if t == "duration":
        return dimension(v, ("ms", "s"), True)
    if t == "number":
        return num(v)
    if t == "fontWeight":
        return num(v) and 1 <= v <= 1000
    if t == "fontFamily" and isinstance(v, str):
        return _font_name(v)
    if t == "fontFamily":
        return isinstance(v, list) and bool(v) and all(_font_name(x) for x in v)
    if t == "cubicBezier":
        return isinstance(v, list) and len(v) == 4 and all(num(x) for x in v) and 0 <= v[0] <= 1 and 0 <= v[2] <= 1
    if t == "shadow" and isinstance(v, list):
        return bool(v) and all(isinstance(x, dict) and _shadow(x) for x in v)
    if t == "shadow":
        return _shadow(v)
    return False


def resolve(flat: dict[str, dict[str, Any]]) -> dict[str, Any]:
    resolved: dict[str, Any] = {}
    active: set[str] = set()

    def visit(path: str) -> Any:
        require(path in flat, "Missing reference: " + path)
        require(path not in active, "Alias cycle: " + path)
        if path in resolved:
            return resolved[path]
        active.add(path)
        entry = flat[path]
        v = entry["$value"]
        t = entry["$type"]
        match = REF.fullmatch(v) if isinstance(v, str) else None
        if match:
            target = match.group(1)
            require(target in flat, "Missing reference: " + target)
            require(flat[target]["$type"] == t, "Alias type mismatch: " + path + " -> " + target)
            v = visit(target)
        require(valid_value(t, v), "Invalid value/type " + path + ": " + str(v))
        resolved[path] = v
        active.remove(path)
        return v

    for k in flat:
        visit(k)
    return resolved


def check_layers(flat: dict[str, dict[str, Any]]) -> None:
    for k, v in flat.items():
        require(k.split(".")[0] in LAYERS, "Unknown layer " + k)
        val = v["$value"]
        ref = REF.fullmatch(val) if isinstance(val, str) else None
        if k.startswith("primitive."):
            require(not ref, "Primitive cannot alias: " + k)
        elif k.startswith("semantic."):
            require(ref and ref.group(1).startswith("primitive."), "Semantic must alias primitive: " + k)
        else:
            require(ref and ref.group(1).startswith("semantic."), "Component must alias semantic: " + k)
    resolve(flat)
