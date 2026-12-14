"""Managed blocks the Framework can prove it wrote, for recovery (security review of Epic 2 HIGH 1; AD-7, AD-8).

A preimage of `CLAUDE.md` / `AGENTS.md` is written by whoever writes `.uxui/transactions/`, so its Managed block
proves nothing. `rendered_block_hashes` returns the SHA-256 of every block the Framework would have written from
what it trusts: the Runtime version of the Lock on disk (the commit marker) and of each trusted Runtime tree
(`recovery_proof.runtime_trusted`), with the Hosts of that Lock or of the config, and the config's profiles
(`hosts.managed_instruction_body`, `managed_block.render_managed_block`). Reads only; anything unreadable adds nothing.
Story 8.7 (FR-32): the body's Skill table comes from a trusted Runtime tree's Workflow contract
(`hosts.read_runtime_skill_catalog`), so each trusted tree adds its catalog; the six-line body of alpha.1 / alpha.2
(`hosts.legacy_managed_instruction_body`) is still rendered so a block an older CLI wrote stays provable.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Iterable, Mapping

from ..config import DEFAULT_HOSTS
from ..frameworkdata import DESCRIPTOR_NAME
from ..hosts import SkillRow, legacy_managed_instruction_body, managed_instruction_body, read_runtime_skill_catalog
from ..kernel import UxuiError, parse_json, safe_inside, sha256_bytes
from .managed_block import render_managed_block
from .zone import CONFIG_REL

NEWLINES = ("\n", "\r\n")  # `managed_block.detect_newline`: a block is written with the file's newline
AGENT_INTEGRATION_KEY, HOSTS_KEY, PROFILES_KEY = "agentIntegration", "hosts", "profiles"


def _read_json_object(path: Path) -> Mapping[str, Any] | None:
    try:
        if path.is_symlink() or not path.is_file():
            return None
        doc = parse_json(path.read_text(encoding="utf-8"))
    except (UxuiError, OSError, UnicodeDecodeError):
        return None
    return doc if isinstance(doc, Mapping) else None


def _strings(value: object) -> list[str] | None:
    if isinstance(value, list) and all(isinstance(v, str) for v in value):
        return list(value)
    return None


def _host_lists(lock: Mapping[str, Any] | None, config: Mapping[str, Any]) -> list[list[str]]:
    out: list[list[str]] = []
    adapters = lock.get("adapters") if lock is not None else None
    if isinstance(adapters, Mapping):
        out.append([str(h) for h in adapters])
    elif _strings(adapters) is not None:
        out.append(list(adapters))
    integration = config.get(AGENT_INTEGRATION_KEY)
    hosts = integration.get(HOSTS_KEY) if isinstance(integration, Mapping) else None
    out.append(_strings(hosts) or list(DEFAULT_HOSTS))
    return out


def rendered_block_hashes(root: Path, lock: Mapping[str, Any] | None, runtime_dirs: Iterable[Path]) -> frozenset[str]:
    """SHA-256 of each Managed block the Framework would render from `lock` and the trusted `runtime_dirs`."""
    try:
        config = _read_json_object(safe_inside(root, CONFIG_REL))
    except UxuiError:
        return frozenset()
    profiles = _strings(config.get(PROFILES_KEY, [])) if config is not None else None
    if config is None or profiles is None:
        return frozenset()
    versions = {lock.get("runtimeVersion")} if lock is not None else set()
    catalogs: set[tuple[SkillRow, ...]] = set()
    for d in runtime_dirs:
        descriptor = _read_json_object(d / DESCRIPTOR_NAME)
        versions.add(descriptor.get("version") if descriptor is not None else None)
        catalogs.add(read_runtime_skill_catalog(d))
    out: set[str] = set()
    for version in versions:
        if not isinstance(version, str):
            continue
        for hosts in _host_lists(lock, config):
            bodies = [legacy_managed_instruction_body(version, hosts, profiles),
                      *(managed_instruction_body(version, hosts, profiles, c) for c in catalogs)]
            out.update(sha256_bytes(render_managed_block(body, newline=nl).encode("utf-8"))
                       for body in bodies for nl in NEWLINES)
    return frozenset(out)
