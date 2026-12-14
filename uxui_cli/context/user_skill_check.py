"""`doctor`'s user-level `DUPLICATE_SKILL_SOURCE` findings (Story 8.11; FR-31; AD-16, AD-23; audit SA-13).

The list of places to read comes from the pure functions of `hosts` (`user_skill_dirs`, `claude_plugin_files`,
`claude_plugin_skill_dirs`); this module only reads them (never writes): Skill folder names, `installed_plugins.json`
and the user `settings.json` of Claude Code. A missing or unparsable plugin file drops the plugin source and never
fails `doctor`. The project side is every project Skill directory an installed Host reads.
"""
from __future__ import annotations

import json
import os
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from ..hosts import (HOST_DISPLAY_NAMES, HOST_SKILL_READ_DIRS, claude_plugin_files, claude_plugin_skill_dirs,
                     user_duplicate_skill_sources, user_skill_dirs)

DUPLICATE_SKILL_SOURCE = "DUPLICATE_SKILL_SOURCE"
FINDING_SEVERITY = "P1"  # same severity as the project-folder duplicate (Story 8.4)
CLAUDE_HOST = "claude"
SKILL_FILE = "SKILL.md"


def skill_names(base: Path) -> list[str]:
    """Names of the Skill folders (holding `SKILL.md`) directly under `base`; [] when it is not a readable folder."""
    try:
        if not base.is_dir():
            return []
        return sorted(p.name for p in base.iterdir() if (p / SKILL_FILE).is_file())
    except OSError:
        return []  # unreadable user folder: nothing to compare


def _read_json(path: str) -> object:
    """Parsed JSON of `path`; None when missing, unreadable or not JSON (the source is then skipped)."""
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError):
        return None


def _project_roots(root: Path) -> set[str]:
    """The Consumer repo root as given and with symlinks resolved, to compare with a plugin's `projectPath`."""
    return {str(root), os.path.realpath(root)}


def _user_sources(root: Path, hosts: list[str], home: str, env: Mapping[str, str]) -> list[tuple[str, str, list[str]]]:
    sources = [(host, d, skill_names(Path(d))) for host, d in user_skill_dirs(hosts, home, env)]
    if CLAUDE_HOST in hosts:
        files = claude_plugin_files(home, env)
        installed, settings = _read_json(files.installed_plugins), _read_json(files.user_settings)
        for _pid, skills_dir in claude_plugin_skill_dirs(installed, settings, _project_roots(root)):
            sources.append((CLAUDE_HOST, skills_dir, skill_names(Path(skills_dir))))
    return [s for s in sources if s[2]]


def user_duplicate_findings(root: Path, hosts: list[str], home: str, env: Mapping[str, str]) -> list[dict[str, Any]]:
    """One finding per (installed Host, project Skill directory, user-level directory) holding the same Skills."""
    user_present = _user_sources(root, hosts, home, env)
    if not user_present:
        return []
    proj_dirs = sorted({d for h in hosts for d in HOST_SKILL_READ_DIRS.get(h, ())})
    project_present = {d: names for d in proj_dirs
                       if not (root / d).is_symlink() and (names := skill_names(root / d))}
    findings: list[dict[str, Any]] = []
    for d in user_duplicate_skill_sources(hosts, project_present, user_present, HOST_SKILL_READ_DIRS):
        proj, user, skills = d.project_dir, d.user_dir, list(d.skills)
        name = HOST_DISPLAY_NAMES.get(d.host, d.host)
        findings.append({"severity": FINDING_SEVERITY, "code": DUPLICATE_SKILL_SOURCE, "host": d.host,
                         "directories": [proj, user], "skills": skills, "scope": "user",
                         "message": f"{name} reads {len(skills)} Skill(s) twice, from the project folder {proj} and "
                                    f"the user-level folder {user}: {', '.join(skills)}. Remove one source"})
    return findings
