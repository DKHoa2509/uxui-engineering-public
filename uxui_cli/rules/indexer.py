"""Canonical multiline Markdown rule bodies + explicit metadata -> deterministic Rule index (Story 1.2b).

Moved from alpha.1 `tools/build_rule_index.py`. Functions take the Framework root as a parameter;
error text is unchanged, errors are `InvalidError`.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from ..kernel import load_source_json, read_text, require

HEADER = re.compile(r"^### ([A-Z0-9]+-\d{3}) — (MUST|SHOULD|MAY) — (.+)$", re.M)
BOUNDARY = re.compile(r"^#{1,3} ", re.M)
FENCE = re.compile(r"^\s*(`{3,}|~{3,})")
MALFORMED_RULE = re.compile(r"^### [A-Z0-9]+-\d{3}")
VERIFY_LINE = re.compile(r"^\*\*Verify:\*\*\s*(.+)$", re.M)
WCAG_REF = re.compile(r"\d+\.\d+\.\d+")
FOLDERS = ("core", "profiles", "patterns", "governance")
METADATA_KEYS = {"profiles", "platforms", "method", "evidence", "passWhen", "wcag"}
PLATFORMS = {"web", "native", "all"}
METHODS = ("automated", "manual", "mixed")


def _heading_offsets(txt: str) -> list[int]:
    # Only headings outside fenced examples may define rules.
    headings: list[int] = []
    fence: str | None = None
    offset = 0
    for line in txt.splitlines(keepends=True):
        m = FENCE.match(line)
        if m:
            if fence is None:
                fence = m[1][0]
            elif m[1][0] == fence:
                fence = None
        if fence is None and BOUNDARY.match(line):
            headings.append(offset)
        offset += len(line)
    return headings


def parse_rules(root: Path) -> list[dict[str, Any]]:
    root = Path(root)
    items: list[dict[str, Any]] = []
    ids: set[str] = set()
    for folder in FOLDERS:
        for p in sorted((root / folder).glob("*.md")):
            txt = read_text(p)
            headings = _heading_offsets(txt)
            for i, start in enumerate(headings):
                end = txt.find("\n", start)
                heading = txt[start : end if end != -1 else len(txt)]
                h = HEADER.fullmatch(heading)
                if not h:
                    require(not MALFORMED_RULE.match(heading), "Malformed rule heading " + heading)
                    continue
                rid, level, title = h.groups()
                require(rid not in ids, "Duplicate rule ID " + rid)
                ids.add(rid)
                body = txt[end + 1 : headings[i + 1] if i + 1 < len(headings) else len(txt)].strip()
                v = VERIFY_LINE.search(body)
                require(v is not None and v.group(1).strip() and body[: v.start()].strip(), "Missing Verify/requirement " + rid)
                items.append(
                    {
                        "id": rid,
                        "level": level,
                        "title": title,
                        "requirement": body[: v.start()].strip(),
                        "verify": v.group(1).strip(),
                        "file": p.relative_to(root).as_posix(),
                    }
                )
    return sorted(items, key=lambda x: x["id"])


def _check_metadata(rid: str, m: dict[str, Any], valid_profiles: set[str]) -> None:
    require(set(m) == METADATA_KEYS, "Invalid metadata " + rid)
    require(
        isinstance(m["profiles"], list) and bool(m["profiles"]) and set(m["profiles"]) <= valid_profiles | {"all"},
        "Invalid profiles " + rid,
    )
    require(
        isinstance(m["platforms"], list) and bool(m["platforms"]) and set(m["platforms"]) <= PLATFORMS,
        "Invalid platforms " + rid,
    )
    require(
        m["method"] in METHODS and all(isinstance(m[k], str) and m[k].strip() for k in ("evidence", "passWhen")),
        "Missing verification metadata " + rid,
    )
    require(
        isinstance(m["wcag"], list) and all(WCAG_REF.fullmatch(x) for x in m["wcag"]),
        "Invalid WCAG references " + rid,
    )


def index(root: Path, *, version: str) -> dict[str, Any]:
    """Rule index of the Framework source tree at `root`, stamped with `version`."""
    root = Path(root)
    rules = parse_rules(root)
    meta = load_source_json(root / "governance/rule-metadata.json")
    baseline = load_source_json(root / "governance/rule-baseline.json")
    ids = {x["id"] for x in rules}
    require(set(meta) == ids, "Rule metadata drift")
    require(set(baseline["requiredIds"]) <= ids, "Required rule deleted; reviewed migration required")
    valid_profiles = {p.stem for p in (root / "profiles").glob("*.md")}
    for r in rules:
        m = meta[r["id"]]
        _check_metadata(r["id"], m, valid_profiles)
        r.update(m)
    return {"version": version, "rules": rules}
