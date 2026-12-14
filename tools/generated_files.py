"""Generated-files catalog (Story 1.3, AD-15): load and validate it, check each file's marker.

Used by `tools/check_generated_drift.py` (CI) and `tests/test_generated_files.py`.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import jsonschema

from common import Invalid, load
from uxui_cli.kernel import (
    COMMENT_SYNTAX,
    DTCG_MARKER_KEY,
    GENERATED_MARKER_PREFIX,
    comment_marker_line,
    dtcg_marker,
)

CATALOG_REL = "tools/generated-files.json"
SCHEMA_REL = "tools/generated-files.schema.json"
FRONTMATTER_OPEN = "---\n"
FRONTMATTER_CLOSE = "\n---\n"
# Story 8.8: a `canonical-copy` file under `<adapter>/skills/<rel>` copies `skills/<rel>` byte for byte.
CANONICAL_COPY_KIND = "canonical-copy"
CANONICAL_SKILLS_DIR = "skills"


def load_catalog(root: Path) -> dict[str, Any]:
    """Catalog at `root/tools/generated-files.json`, validated against its schema (raises `Invalid`)."""
    catalog = load(Path(root) / CATALOG_REL)
    schema = load(Path(root) / SCHEMA_REL)
    errors = sorted(jsonschema.Draft202012Validator(schema).iter_errors(catalog), key=lambda e: list(e.path))
    if errors:
        raise Invalid("Generated-files catalog invalid: " + "; ".join(f"{list(e.path)}: {e.message}" for e in errors))
    unordered = {e["generator"] for e in catalog["files"].values()} - set(catalog["generators"])
    if unordered:
        raise Invalid(f"Generated-files catalog: generators missing from the run order: {sorted(unordered)}")
    return catalog


def _first_line(text: str) -> str:
    return text.split("\n", 1)[0]


def _line_after_frontmatter(text: str) -> str | None:
    if not text.startswith(FRONTMATTER_OPEN):
        return None
    end = text.find(FRONTMATTER_CLOSE, len(FRONTMATTER_OPEN) - 1)
    if end == -1:
        return None
    return _first_line(text[end + len(FRONTMATTER_CLOSE):])


def _dtcg_marker_of(text: str) -> object:
    try:
        doc = json.loads(text)
    except ValueError:
        return None
    ext = doc.get("$extensions") if isinstance(doc, dict) else None
    return ext.get(DTCG_MARKER_KEY) if isinstance(ext, dict) else None


def canonical_copy_rel(rel: str) -> str | None:
    """`skills/<rel>` for `<anything>/skills/<rel>` (Story 8.8), None when `rel` has no `/skills/` part."""
    sep = f"/{CANONICAL_SKILLS_DIR}/"
    return f"{CANONICAL_SKILLS_DIR}/{rel.split(sep, 1)[1]}" if sep in rel else None


def marker_error(rel: str, text: str, generator: str, kind: str, source: str | None = None,
                 canonical: str | None = None) -> str | None:
    """None when `text` (content of `rel`) carries exactly the marker `kind` requires, else the reason.

    `source`: the file the generator reads (catalog `sources`, Story 8.2); the marker must name it.
    `canonical`: for `canonical-copy`, the text of the canonical file (None when it is missing).
    """
    suffix = Path(rel).suffix
    if kind == CANONICAL_COPY_KIND:
        if canonical is None:
            return f"{rel}: no canonical file {canonical_copy_rel(rel)} to copy"
        if text != canonical:
            return f"{rel}: not a byte copy of {canonical_copy_rel(rel)}"
        return None
    if kind == "comment-first-line":
        if suffix not in COMMENT_SYNTAX:
            return f"{rel}: no comment syntax known for {suffix!r}"
        if _first_line(text) != comment_marker_line(generator, suffix, source):
            return f"{rel}: line 1 is not the marker of {generator}"
        return None
    if kind == "comment-second-line":  # Story 8.6: after `#!/bin/sh` or `@echo off`
        if suffix not in COMMENT_SYNTAX:
            return f"{rel}: no comment syntax known for {suffix!r}"
        lines = text.split("\n", 2)
        if len(lines) < 2 or lines[1] != comment_marker_line(generator, suffix, source):
            return f"{rel}: line 2 is not the marker of {generator}"
        return None
    if kind == "comment-after-frontmatter":
        if _line_after_frontmatter(text) != comment_marker_line(generator, ".md", source):
            return f"{rel}: line after the closing frontmatter `---` is not the marker of {generator}"
        return None
    if kind == "dtcg-extensions":
        if _dtcg_marker_of(text) != dtcg_marker(generator):
            return f"{rel}: $extensions[{DTCG_MARKER_KEY!r}] is not the marker of {generator}"
        return None
    if GENERATED_MARKER_PREFIX in text or DTCG_MARKER_KEY in text:
        return f"{rel}: marker kind {kind} must not carry a marker"
    return None


def marker_errors(root: Path, catalog: dict[str, Any]) -> list[str]:
    """Marker problems of every catalog file under `root` (missing files included)."""
    out: list[str] = []
    for rel, entry in sorted(catalog["files"].items()):
        p = Path(root) / rel
        if not p.is_file():
            out.append(f"{rel}: listed in the catalog but missing")
            continue
        canonical = None
        if entry["marker"] == CANONICAL_COPY_KIND:
            c_rel = canonical_copy_rel(rel)
            c_path = Path(root) / c_rel if c_rel else None
            canonical = c_path.read_bytes().decode("utf-8") if c_path and c_path.is_file() else None
        err = marker_error(rel, p.read_bytes().decode("utf-8"), entry["generator"], entry["marker"],
                           catalog.get("sources", {}).get(entry["generator"]), canonical)
        if err:
            out.append(err)
    return out
