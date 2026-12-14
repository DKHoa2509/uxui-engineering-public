"""`doctor`'s `DUPLICATE_INSTRUCTION_SOURCE` findings (Story 8.7; FR-32; AD-16; audit SA-14).

Reads the installed project's instruction files (never writes): which ones hold a Managed block (the Ownership
manifest's `managedBlocks`), their import lines (`hosts.instruction_imports`) and accepted relative symlinks, then asks
the pure `hosts.duplicate_instruction_sources` which installed Host sees the block in two files. Warning level
(`kernel` Reason code), like `DUPLICATE_SKILL_SOURCE`.
"""
from __future__ import annotations

import os
import posixpath
from pathlib import Path
from typing import Any, Mapping

from ..hosts import HOST_DISPLAY_NAMES, HOST_INSTRUCTION_READS, duplicate_instruction_sources, instruction_imports
from ..lifecycle.inspect import load_managed_manifest

DUPLICATE_INSTRUCTION_SOURCE = "DUPLICATE_INSTRUCTION_SOURCE"
FINDING_SEVERITY = "P2"
INSTRUCTION_FILES = tuple(dict.fromkeys(f for fs in HOST_INSTRUCTION_READS.values() for f in fs))


def _link_target(root: Path, rel: str) -> str | None:
    """Instruction file `rel` points to when it is a relative symlink to another instruction file."""
    text = os.readlink(root / rel)
    target = posixpath.normpath(posixpath.join(posixpath.dirname(rel), text))
    return target if not os.path.isabs(text) and target in INSTRUCTION_FILES and target != rel else None


def _read_instruction_files(root: Path) -> tuple[dict[str, tuple[str, ...]], dict[str, str]]:
    imports: dict[str, tuple[str, ...]] = {}
    links: dict[str, str] = {}
    for rel in INSTRUCTION_FILES:
        path = root / rel
        if path.is_symlink():
            target = _link_target(root, rel)
            if target is not None:
                links[rel] = target
        elif path.is_file():
            try:
                found = instruction_imports(rel, path.read_text(encoding="utf-8"))
            except (OSError, UnicodeDecodeError):
                continue  # unreadable: `status` and the write commands report it
            if found:
                imports[rel] = found
    return imports, links


def instruction_duplicate_findings(root: Path, hosts: list[str]) -> list[dict[str, Any]]:
    """One finding per installed Host seeing the Managed block in two or more instruction files."""
    blocks: Mapping[str, Any] = load_managed_manifest(root).get("managedBlocks", {})
    if not blocks:
        return []
    imports, links = _read_instruction_files(root)
    block_files = {links.get(rel, rel) for rel in blocks}
    findings: list[dict[str, Any]] = []
    for d in duplicate_instruction_sources(hosts, block_files, imports, links):
        files = [str(f) for f in d["files"]]
        name = HOST_DISPLAY_NAMES.get(str(d["host"]), str(d["host"]))
        findings.append({"severity": FINDING_SEVERITY, "code": DUPLICATE_INSTRUCTION_SOURCE, "host": d["host"],
                         "files": files,
                         "message": f"{name} reads the Managed block twice, from {' and '.join(files)}; the Host "
                                    "reads both files, so the duplicate cannot be avoided"})
    return findings
