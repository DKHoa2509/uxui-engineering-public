#!/usr/bin/env python3
"""Version stamp generator (Story 1.5, FR-17, AD-15): write `uxui_cli.kernel.VERSION` into every
`stamped` file of `tools/version-checklist.json`, replacing only the version strings.

A version string is a match of one of the checklist `patterns` (group `v`). A match that already
spells VERSION or its PEP 440 form stays; any other is replaced by VERSION. Every `stamped` file is
written on each run (same bytes when nothing changed), so the drift check sees one generator per path.

Usage: python tools/stamp_version.py
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

from common import ROOT, Invalid, load, read, write
from uxui_cli.kernel import VERSION, UxuiError, pep440_version

CHECKLIST_REL = "tools/version-checklist.json"
# Name of the regex group that holds the version text in every checklist pattern.
VERSION_GROUP = "v"


def load_checklist(root: Path = ROOT) -> dict:
    data = load(Path(root) / CHECKLIST_REL)
    for entry in data["stamped"]:
        if any(ch in entry["path"] for ch in "*?["):
            raise Invalid(f"{CHECKLIST_REL}: stamped path must be literal, not a glob: {entry['path']}")
    return data


def compile_patterns(checklist: dict) -> list[re.Pattern[str]]:
    out = [re.compile(p) for p in checklist["patterns"]]
    for p in out:
        if VERSION_GROUP not in p.groupindex:
            raise Invalid(f"{CHECKLIST_REL}: pattern lacks group {VERSION_GROUP!r}: {p.pattern}")
    return out


def stamp_text(text: str, patterns: list[re.Pattern[str]], version: str, lines: str | None = None) -> str:
    """`text` with every version string that is not `version` (or its PEP 440 form) set to `version`; with `lines` only
    in the lines that regex matches."""
    if lines is not None:
        return "".join(stamp_text(line, patterns, version) if re.search(lines, line) else line
                       for line in text.splitlines(keepends=True))
    accepted = {version, pep440_version(version)}

    def repl(m: re.Match[str]) -> str:
        found = m.group(VERSION_GROUP)
        if found in accepted:
            return m.group(0)
        start, end = m.span(VERSION_GROUP)
        whole = m.group(0)
        return whole[: start - m.start()] + version + whole[end - m.start():]

    for pattern in patterns:
        text = pattern.sub(repl, text)
    return text


def stamp(root: Path = ROOT, version: str = VERSION) -> list[str]:
    """Stamp every `stamped` file under `root`; return their paths."""
    checklist = load_checklist(root)
    patterns = compile_patterns(checklist)
    written: list[str] = []
    for entry in checklist["stamped"]:
        path = Path(root) / entry["path"]
        write(path, stamp_text(read(path), patterns, version, entry.get("lines")))
        written.append(entry["path"])
    return written


if __name__ == "__main__":
    try:
        files = stamp()
        print(f"Stamped version {VERSION} into {len(files)} files")
    except (UxuiError, Invalid, ValueError, KeyError, OSError) as e:
        print("ERROR:", e, file=sys.stderr)
        sys.exit(1)
