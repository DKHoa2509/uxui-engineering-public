"""Load the Baseline file verify reads (Story 7.4; FR-52; AD-12, AD-22).

The file must parse as JSON and match the JSON Schema `verify` owns (`baseline.schema.json`, `schemaVersion` 1), and
(Story 7.5a) every entry's `fingerprint` must equal the one recomputed from the inputs stored in it (`file`, `ruleId`,
`checkId`, `snippet`, `occurrence`): an entry whose `file` or hash was edited by hand names that entry; otherwise the run stops with `BASELINE_INVALID` (ERROR, exit 2) and the Envelope field `baselineErrors` lists each
error (`{pointer, error}`, sorted). An invalid Baseline never filters an Issue.
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from importlib import resources
from typing import Any

from jsonschema import Draft202012Validator

from ...kernel import InvalidError, UxuiError, parse_json
from ..fingerprint import CHECK_ID_FIELD, FINGERPRINT_FIELD, SNIPPET_FIELD
from .document import (BASELINE_SCHEMA_NAME, ENTRIES_FIELD, FILE_FIELD, FORMULA_FIELD, OCCURRENCE_FIELD,
                       RULE_ID_FIELD, BaselineEntry)

BASELINE_INVALID = "BASELINE_INVALID"
BASELINE_ERRORS_FIELD = "baselineErrors"
BASELINE_INVALID_MESSAGE = "Invalid Baseline {path}: {count} error(s); see baselineErrors"
FINGERPRINT_MISMATCH = ("fingerprint does not match the one recomputed from the entry's file, ruleId, checkId, "
                        "snippet and occurrence")
# Errors listed in `baselineErrors` at most: a broken file of thousands of entries names its first ones only.
MAX_LISTED_ERRORS = 50


@dataclass(frozen=True)
class Baseline:
    """A loaded, valid Baseline: its file (project-relative or as configured) and its entries."""

    path: str
    entries: tuple[BaselineEntry, ...]


def baseline_schema() -> dict[str, Any]:
    schema: dict[str, Any] = parse_json(resources.files(__package__).joinpath(BASELINE_SCHEMA_NAME)
                                        .read_text(encoding="utf-8"))
    return schema


def baseline_invalid(path: str, errors: list[dict[str, str]]) -> InvalidError:
    return InvalidError(BASELINE_INVALID_MESSAGE.format(path=path, count=len(errors)), reason_code=BASELINE_INVALID,
                        fields={BASELINE_ERRORS_FIELD: errors[:MAX_LISTED_ERRORS]})


def _pointer(parts: Any) -> str:
    return "/" + "/".join(str(p) for p in parts)


def schema_errors(doc: Any) -> list[dict[str, str]]:
    """`{pointer, error}` of every JSON Schema error of `doc`, sorted by pointer."""
    found = Draft202012Validator(baseline_schema()).iter_errors(doc)
    return sorted(({"pointer": _pointer(e.absolute_path), "error": e.message} for e in found),
                  key=lambda x: (x["pointer"], x["error"]))


def _entry(item: Mapping[str, Any]) -> BaselineEntry:
    return BaselineEntry(file=item[FILE_FIELD], rule_id=item[RULE_ID_FIELD], check_id=item[CHECK_ID_FIELD],
                         snippet=item[SNIPPET_FIELD], occurrence=item[OCCURRENCE_FIELD],
                         fingerprint=item[FINGERPRINT_FIELD], formula=item[FORMULA_FIELD])


def load_baseline(text: str, path: str, *, checked: bool = False) -> Baseline:
    """The Baseline in `text` (read from `path`), or `BASELINE_INVALID`. `checked`: these exact bytes were already
    found valid by this CLI with the same schema and fingerprint formula (`baseline_read`, verify cache): the JSON
    Schema and fingerprint checks are not run again; the entries are the same."""
    try:
        doc = parse_json(text)
    except UxuiError as e:
        raise baseline_invalid(path, [{"pointer": "", "error": str(e)}]) from e
    if checked:
        return Baseline(path=path, entries=tuple(_entry(item) for item in doc[ENTRIES_FIELD]))
    errors = schema_errors(doc)
    if errors:
        raise baseline_invalid(path, errors)
    entries = tuple(_entry(item) for item in doc[ENTRIES_FIELD])
    mismatched = [{"pointer": f"/{ENTRIES_FIELD}/{i}/{FINGERPRINT_FIELD}", "error": FINGERPRINT_MISMATCH}
                  for i, e in enumerate(entries) if e.computed() != e.fingerprint]
    if mismatched:
        raise baseline_invalid(path, mismatched)
    return Baseline(path=path, entries=entries)
