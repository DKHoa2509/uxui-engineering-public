"""Versions of the parsers whose results the verify cache keeps: part of every key, so that an upgraded parser never
reuses an entry of the old one (the CLI version alone does not change with them)."""
from __future__ import annotations

import platform
from importlib import metadata

# Parsers of JS/TS (`adapters.jsx_parse`), used by the import specifiers and by the facts.
JS_PARSER_PACKAGES = ("tree-sitter", "tree-sitter-typescript")
# Every parser behind the facts of a file; HTML is read with the standard library, so Python's version joins them.
FACTS_PARSER_PACKAGES = (*JS_PARSER_PACKAGES, "tinycss2")


def parser_versions(packages: tuple[str, ...]) -> list[str] | None:
    """Version of each package, None when one is not known: nothing may be kept then."""
    try:
        return [metadata.version(p) for p in packages]
    except metadata.PackageNotFoundError:
        return None


def facts_parser_versions() -> list[str] | None:
    versions = parser_versions(FACTS_PARSER_PACKAGES)
    return None if versions is None else [*versions, platform.python_version()]
