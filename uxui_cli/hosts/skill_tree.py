"""Plan of the canonical `skills/` tree for one generator run (Story 8.2, TP-07; AD-15).

`plan_skill_tree` is pure: it compares the rendered Skills with what is on disk and returns which Skill
directories the writer creates, updates or deletes. A directory under `skills/` (or a Skill copy under a Host
adapter's `skills/`) that the Workflow contract does not list is stale and is deleted. The report line counts
exactly the directories that change on disk.
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from ..kernel import read_text


@dataclass(frozen=True)
class SkillTreePlan:
    """Directory names under `skills/` by change, plus stale `<host dir>/<name>` copies under `adapters/`."""

    created: tuple[str, ...]
    updated: tuple[str, ...]
    deleted: tuple[str, ...]
    unchanged: tuple[str, ...]
    stale_adapter_copies: tuple[str, ...]

    @property
    def report_line(self) -> str:
        return (f"Skills: {len(self.created)} created, {len(self.updated)} updated, {len(self.deleted)} deleted, "
                f"{len(self.unchanged)} unchanged; {len(self.stale_adapter_copies)} stale adapter copies deleted")


def plan_skill_tree(rendered: Mapping[str, object], on_disk: Mapping[str, object],
                    adapter_copies: Mapping[str, list[str]] | None = None) -> SkillTreePlan:
    """Plan for writing `rendered` (Skill name -> its content: SKILL.md text, or since Story 8.3 path -> text of
    every file in the directory) over `on_disk` (every directory name under `skills/` -> its content in the same
    shape, None when it has none). `adapter_copies`: Host adapter Skill directory
    (e.g. `claude/skills`) -> the Skill directory names it holds; copies of Skills outside `rendered` are stale.
    """
    created = tuple(n for n in rendered if n not in on_disk)
    updated = tuple(n for n in rendered if n in on_disk and on_disk[n] != rendered[n])
    unchanged = tuple(n for n in rendered if n in on_disk and on_disk[n] == rendered[n])
    deleted = tuple(sorted(n for n in on_disk if n not in rendered))
    stale = tuple(sorted(f"{host_dir}/{n}" for host_dir, names in (adapter_copies or {}).items()
                         for n in names if n not in rendered))
    return SkillTreePlan(created, updated, deleted, unchanged, stale)


def read_skill_dirs(skills_root: Path) -> dict[str, dict[str, str]]:
    """Story 8.3: every directory name under `skills_root` -> (path under it -> text of every file in it);
    the `on_disk` input of `plan_skill_tree` (a Skill directory holds SKILL.md and maybe `agents/openai.yaml`)."""
    root = Path(skills_root)
    if not root.is_dir():
        return {}
    return {d.name: {f.relative_to(d).as_posix(): read_text(f) for f in sorted(d.rglob("*")) if f.is_file()}
            for d in sorted(root.iterdir()) if d.is_dir()}
