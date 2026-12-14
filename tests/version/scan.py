"""Version checklist scanner (Story 1.5, FR-17, AD-15): find Framework version strings that differ
from an expected version in the files named by `tools/version-checklist.json`.

Standard library only, no `uxui_cli` import: `test_TP_04_version_stamped_everywhere` runs under the
baseline interpreter of the audit-regression-proof job. The checklist is read as a data file; the
stamp generator (`tools/stamp_version.py`) is never imported.
"""
from __future__ import annotations

import fnmatch
import json
import re
from pathlib import Path
from typing import Any, Mapping

TESTS_DIR = Path(__file__).resolve().parents[1]
CHECKLIST_REL = "tools/version-checklist.json"
# Name of the regex group that holds the version text in every checklist pattern.
VERSION_GROUP = "v"
PARTS = ("stamped", "generated")
# Directories never searched for checklist files in a tree.
SKIP_DIRS = frozenset({".git", "__pycache__", "node_modules", ".venv", ".pytest_cache"})
# SemVer pre-release label -> PEP 440 segment; mirrors `uxui_cli.kernel.pep440_version`.
_PEP440_PRE = {"alpha": "a", "beta": "b", "rc": "rc"}
_SEMVER = re.compile(r"^(\d+\.\d+\.\d+)(?:-([0-9A-Za-z.-]+))?$")


def checklist_path() -> Path:
    """`tools/version-checklist.json` next to this `tests/` directory (the proof job copies it there)."""
    return TESTS_DIR.parent / CHECKLIST_REL


def load_checklist(path: Path | None = None) -> dict[str, Any]:
    data = json.loads((path or checklist_path()).read_text(encoding="utf-8"))
    for part in PARTS:
        if not isinstance(data.get(part), list) or not data[part]:
            raise ValueError(f"{CHECKLIST_REL}: `{part}` must be a non-empty list")
    return data


def pep440(version: str) -> str:
    m = _SEMVER.fullmatch(version)
    if not m:
        raise ValueError(f"not a SemVer version: {version!r}")
    if not m.group(2):
        return m.group(1)
    label, _, num = m.group(2).partition(".")
    if label not in _PEP440_PRE or not num.isdigit():
        raise ValueError(f"no PEP 440 form for {version!r}")
    return f"{m.group(1)}{_PEP440_PRE[label]}{int(num)}"


def entries(checklist: Mapping[str, Any]) -> list[dict[str, Any]]:
    return [dict(e, part=part) for part in PARTS for e in checklist[part]]


def matches(rel: str, entry: Mapping[str, Any]) -> bool:
    return fnmatch.fnmatchcase(rel, entry["path"])


def file_problems(rel: str, text: str, entry: Mapping[str, Any], checklist: Mapping[str, Any], version: str) -> list[str]:
    """`file:line` problems of one checklist file: version strings other than `version`, or none at all."""
    accepted = {version, pep440(version)}
    patterns = [re.compile(p) for p in checklist["patterns"]]
    only = re.compile(entry["lines"]) if entry.get("lines") else None
    out: list[str] = []
    found = 0
    for no, line in enumerate(text.splitlines(), 1):
        if only is not None and not only.search(line):
            continue
        for pattern in patterns:
            for m in pattern.finditer(line):
                found += 1
                if m.group(VERSION_GROUP) not in accepted:
                    out.append(f"{rel}:{no}: {m.group(0)!r} != {version}")
    if not found:
        out.append(f"{rel}: no Framework version string ({entry['part']})")
    return out


def scan_files(files: Mapping[str, str], checklist: Mapping[str, Any], version: str, *, require_all: bool = True) -> list[str]:
    """Problems over `files` (POSIX relative path -> text). With `require_all`, an entry that matches
    no file is a problem too (a full tree); without it, `files` may hold a subset (one adapter ZIP)."""
    out: list[str] = []
    for entry in entries(checklist):
        hits = sorted(rel for rel in files if matches(rel, entry))
        if require_all and not hits:
            out.append(f"{entry['path']}: no file matches this {entry['part']} entry")
        for rel in hits:
            out.extend(file_problems(rel, files[rel], entry, checklist, version))
    return out


def tree_files(root: Path, checklist: Mapping[str, Any]) -> dict[str, str]:
    """Text of every file under `root` that a checklist entry names."""
    root = Path(root)
    wanted = entries(checklist)
    out: dict[str, str] = {}
    for p in sorted(root.rglob("*")):
        rel_parts = p.relative_to(root).parts
        if any(x in SKIP_DIRS for x in rel_parts) or not p.is_file():
            continue
        rel = "/".join(rel_parts)
        if any(matches(rel, e) for e in wanted):
            out[rel] = p.read_bytes().decode("utf-8")
    return out


def scan_tree(root: Path, checklist: Mapping[str, Any], version: str) -> list[str]:
    return scan_files(tree_files(root, checklist), checklist, version)
