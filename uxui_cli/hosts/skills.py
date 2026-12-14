"""Skill catalog services: `uxui skills list`, MCP `uxui_skills_list` and `uxui_skill_read` (AD-23, Story 4.1b).

Moved from alpha.1 `uxui_cli/mcp_server.py` (`_list_skills_data`, the `uxui_skill_read` branch) and
`uxui_cli/main.py` (`skills list`). Each service takes one typed request; every default lives on it.
Read-only: never writes to the Consumer repo. Story 3.3 (AD-4): the Skills come from the verified bytes of
`frameworkdata.open_runtime` (the project's pinned Runtime, or the CLI's own payload without a Lock); a Runtime
without Skills falls back to the payload's (alpha.1 rule).
"""
from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, ClassVar

from ..frameworkdata import DATA_MISSING_CODE, RUNTIME_TRUST_FIELD, OpenedRuntime, TrustCatalog, open_bundled_runtime, open_runtime
from ..kernel import TRANSPORT_CLI_ONLY_FLAGS, InvalidError, UnavailableError, find_repo_root, request_arg

# Skill catalog of a Runtime tree: one SKILL.md per Skill directory.
SKILLS_DIR, SKILL_FILE = "skills", "SKILL.md"
# alpha.1 allowlist of a Skill name (MCP `uxui_skill_read`): lowercase words joined by single hyphens.
SKILL_NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
SKILL_NAME_MAX_LEN = 64  # alpha.1 bound of `skillName`, also the Agent Skills spec limit of `name`
FRONTMATTER_OPEN, FRONTMATTER_CLOSE = "---\n", "\n---"
# A project argument left out means the current directory (alpha.1 `--project` default).
DEFAULT_PROJECT = Path(".")
# Story 4.3: the CLI flag is `--project`, the MCP argument `projectPath` (alpha.1 names).
PROJECT_ARG = request_arg(mcp_name="projectPath")


class InvalidSkillName(InvalidError):
    """`skillName` fails the allowlist; MCP reports it as a tool result with `isError` (alpha.1)."""


@dataclass(frozen=True)
class SkillsListRequest:
    CLI_ONLY_FLAGS: ClassVar[Mapping[str, str]] = TRANSPORT_CLI_ONLY_FLAGS
    project: Path = field(default=DEFAULT_PROJECT, metadata=PROJECT_ARG)


@dataclass(frozen=True)
class SkillReadRequest:
    project: Path = field(default=DEFAULT_PROJECT, metadata=PROJECT_ARG)
    # Required by the MCP schema (Story 4.3: a call without it is INVALID_ARGUMENTS); a direct caller that
    # leaves it out gets "" and fails the allowlist (alpha.1: "Invalid skillName: ''").
    skill_name: str = field(default="", metadata=request_arg(required=True))


def _skill_files(runtime: OpenedRuntime) -> list[str]:
    """`skills/<name>/SKILL.md` paths of `runtime` (the alpha.1 glob `skills/*/SKILL.md`), sorted."""
    return [rel for rel in runtime.names(SKILLS_DIR + "/") if len(rel.split("/")) == 3 and rel.endswith("/" + SKILL_FILE)]


def skills_runtime(root: Path, trust_catalog: TrustCatalog | None = None) -> OpenedRuntime:
    """The project's verified Runtime when it has Skills, else the CLI's own payload (alpha.1 `skills list`)."""
    runtime = open_runtime(root, trust_catalog or TrustCatalog(()))
    return runtime if _skill_files(runtime) else open_bundled_runtime()


def _frontmatter(text: str) -> dict[str, Any]:
    import yaml  # only Skill reads need it; the `hosts` barrel loads with every command (alpha.1 imported it here too)

    if not text.startswith(FRONTMATTER_OPEN):
        return {}
    end = text.find(FRONTMATTER_CLOSE, len(FRONTMATTER_OPEN))
    if end == -1:
        return {}
    return yaml.safe_load(text[len(FRONTMATTER_OPEN):end]) or {}


def list_skills_data(runtime: OpenedRuntime) -> list[dict[str, Any]]:
    """Name, description, metadata and path of every Skill of `runtime`."""
    files = _skill_files(runtime)
    if not files:  # FRAMEWORK_DATA_MISSING when even the payload has none (Epic 1 review M12)
        raise UnavailableError(f"Runtime payload missing ({SKILLS_DIR}/*/{SKILL_FILE})", reason_code=DATA_MISSING_CODE)
    out: list[dict[str, Any]] = []
    for rel in files:
        fm = _frontmatter(runtime.read_text(rel))
        out.append(
            {
                "name": fm.get("name", rel.split("/")[1]),
                "description": fm.get("description", ""),
                "metadata": fm.get("metadata", {}),
                "path": rel,
            }
        )
    return out


def run_skills_list(req: SkillsListRequest, *, trust_catalog: TrustCatalog | None = None) -> dict[str, Any]:
    rt = skills_runtime(find_repo_root(req.project), trust_catalog)
    skills = list_skills_data(rt)
    return {"runtimeRoot": str(rt.source), RUNTIME_TRUST_FIELD: rt.trust, "count": len(skills), "skills": skills}


def run_skill_read(req: SkillReadRequest, *, trust_catalog: TrustCatalog | None = None) -> dict[str, Any]:
    """The SKILL.md text of one Skill; `InvalidSkillName` for a name outside the allowlist."""
    name = str(req.skill_name).strip()
    if not SKILL_NAME_RE.fullmatch(name) or len(name) > SKILL_NAME_MAX_LEN:
        raise InvalidSkillName(f"Invalid skillName: {name!r}")
    rt = skills_runtime(find_repo_root(req.project), trust_catalog)
    rel = f"{SKILLS_DIR}/{name}/{SKILL_FILE}"
    if not rt.has(rel):
        raise InvalidError(f"Missing required path: {name}/{SKILL_FILE}", reason_code="MISSING_PATH")  # alpha.1 text
    return {"skillName": name, "content": rt.read_text(rel), RUNTIME_TRUST_FIELD: rt.trust}  # Story 4.4: trust last
