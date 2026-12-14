"""JSON form of one file's Source adapter facts in the verify cache (Story 6.10a; AD-2, AD-21).

The cache never holds code: `encode_facts` writes the `SourceFacts` of one file as plain JSON (each dataclass as
`[type name, field values...]`, tuples as lists), and `decode_facts` rebuilds it from an allowlist of the facts
dataclasses only. Anything else (unknown type, wrong field count, a value that fails the dataclass checks) is
`CacheEntryInvalid`: the entry is a miss, never trusted.
"""
from __future__ import annotations

import dataclasses
from typing import Any

from ..facts import (AtRuleFact, ClassTokenFact, CssValueToken, DeclarationFact, Diagnostic, ElementFact, Fact,
                     SourceFacts)

_TYPES: dict[str, type] = {t.__name__: t for t in (AtRuleFact, ClassTokenFact, CssValueToken, DeclarationFact,
                                                    Diagnostic, ElementFact, Fact, SourceFacts)}
_FIELDS: dict[str, tuple[str, ...]] = {name: tuple(f.name for f in dataclasses.fields(t)) for name, t in _TYPES.items()}


class CacheEntryInvalid(ValueError):
    """A cache entry that does not decode to facts: read as a miss."""


def _encode(value: Any) -> Any:
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        name = type(value).__name__
        if name not in _TYPES:
            raise TypeError(f"not a facts type: {name}")
        return [name, *(_encode(getattr(value, f)) for f in _FIELDS[name])]
    if isinstance(value, (tuple, list)):
        return {"t": [_encode(v) for v in value]}
    return value


def _decode(value: Any) -> Any:
    if isinstance(value, dict):
        items = value.get("t")
        if set(value) != {"t"} or not isinstance(items, list):
            raise CacheEntryInvalid("bad sequence")
        return tuple(_decode(v) for v in items)
    if isinstance(value, list):
        if not value or value[0] not in _TYPES or len(value) - 1 != len(_FIELDS[value[0]]):
            raise CacheEntryInvalid("bad record")
        try:
            return _TYPES[value[0]](*(_decode(v) for v in value[1:]))
        except (TypeError, ValueError) as e:
            raise CacheEntryInvalid(str(e)) from e
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    raise CacheEntryInvalid("bad value")


def encode_facts(source: SourceFacts) -> Any:
    return _encode(source)


def decode_facts(document: Any) -> SourceFacts:
    out = _decode(document)
    if not isinstance(out, SourceFacts):
        raise CacheEntryInvalid("not SourceFacts")
    return out
