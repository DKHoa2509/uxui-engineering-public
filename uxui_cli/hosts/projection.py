"""Projection: Skill files of a Runtime tree placed under the smallest set of Host Skill directories (AD-16).

Story 2.1b moved the alpha.1 code here. Story 8.4 (FR-31; SA-12, SA-13, E2E-07): `project_skills` is pure (a Runtime
tree and the Host list in, paths and bytes out); the directories come from `plan_skill_cover`, so a Host sees each
Skill once; a Host-only file (Codex's `agents/openai.yaml`) goes only where a selected Host that reads it looks; the
Skills come from the target Runtime tree only, never from the CLI install (no bundled fallback any more).
Returns paths and bytes only; writing them is the lifecycle Transaction's job.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..kernel import IGNORED_DIRS
from .activation import invocation_flag_errors
from .skill_cover import SkillCover, plan_skill_cover
from .table import HOST_ONLY_SKILL_FILES, HOST_SKILL_DIRS, HOST_SKILL_READ_DIRS

RUNTIME_SKILLS_PREFIX = "skills/"


@dataclass(frozen=True)
class SkillProjection:
    """Project-relative path -> bytes, and the cover the paths were placed by."""

    files: dict[str, bytes]
    cover: SkillCover


def _ignored(rel: str) -> bool:
    return any(part in IGNORED_DIRS for part in rel.split("/"))


def runtime_skill_files(runtime_tree: Mapping[str, bytes]) -> dict[str, bytes]:
    """(path under `skills/` -> bytes) of every Skill file of a Runtime tree given as path -> bytes."""
    return {rel[len(RUNTIME_SKILLS_PREFIX):]: data for rel, data in sorted(runtime_tree.items())
            if rel.startswith(RUNTIME_SKILLS_PREFIX) and not _ignored(rel)}


def read_runtime_skill_tree(runtime_root: Path) -> dict[str, bytes]:
    """The `skills/` part of the Runtime tree at `runtime_root` as path -> bytes (empty when it has no `skills/`)."""
    skills_dir = runtime_root / "skills"
    if not skills_dir.is_dir():
        return {}
    return {f"{RUNTIME_SKILLS_PREFIX}{p.relative_to(skills_dir).as_posix()}": p.read_bytes()
            for p in sorted(skills_dir.rglob("*")) if p.is_file()}


def collect_skill_files(runtime_root: Path) -> list[tuple[str, bytes]]:
    """(path under `skills/`, bytes) of every Skill file in the Runtime tree, sorted. Story 8.4: a tree without
    `skills/` has none (AD-16: never the Skills bundled with the CLI install)."""
    return sorted(runtime_skill_files(read_runtime_skill_tree(runtime_root)).items())


def _skill_subpath(rel: str) -> str:
    """Path of a Skill file inside its Skill directory (`uxui-x/agents/openai.yaml` -> `agents/openai.yaml`)."""
    return rel.split("/", 1)[1] if "/" in rel else rel


def project_skills(runtime_tree: Mapping[str, bytes], hosts: Iterable[str], *,
                   read_dirs: Mapping[str, Sequence[str]] = HOST_SKILL_READ_DIRS,
                   host_only_files: Mapping[str, str] = HOST_ONLY_SKILL_FILES) -> SkillProjection:
    """Pure Projection of `runtime_tree` (Runtime path -> bytes) for `hosts`: one copy per chosen directory."""
    cover = plan_skill_cover(hosts, read_dirs)
    skills = runtime_skill_files(runtime_tree)
    files: dict[str, bytes] = {}
    for base_dir in cover.directories:
        readers = set(cover.readers[base_dir])
        for rel, content in skills.items():
            owner = host_only_files.get(_skill_subpath(rel))
            if owner is None or owner in readers:
                files[f"{base_dir}/{rel}"] = content
    return SkillProjection(files, cover)


def plan_runtime_projection(hosts: Iterable[str], runtime_root: Path) -> SkillProjection:
    """`project_skills` of the Runtime tree at `runtime_root` (the reader, then the pure function)."""
    return project_skills(read_runtime_skill_tree(runtime_root), hosts)


def plan_host_projections(hosts: list[str], runtime_root: Path) -> dict[str, bytes]:
    """Projection for `hosts` read from the Runtime tree at `runtime_root`: project-relative path -> bytes."""
    return plan_runtime_projection(hosts, runtime_root).files


def projection_flag_errors(runtime_root: Path, contract: Mapping[str, Any]) -> list[str]:
    """Story 8.3 (FR-30, SA-09): no-implicit-invocation flag errors of the Projection every Host gets from the
    Runtime tree at `runtime_root` (`invocation_flag_errors`; Hosts without a flag are not checked)."""
    planned = plan_host_projections(list(HOST_SKILL_DIRS), runtime_root)
    return invocation_flag_errors({rel: data.decode("utf-8") for rel, data in planned.items()}, contract, HOST_SKILL_DIRS)
