"""`plannedFiles` of the `init` plan and its `TARGET_GITIGNORED` warnings (FR-55; AD-6, AD-8; Story 5.6, TR-08, TR-18).

Pure. `plannedFiles` keeps its alpha.1 shape (AD-5, AD-22: an Envelope field is never changed): the sorted paths the
plan writes. The actions go in the added field `plannedFileActions`, one `{path, action}` item per path:
- `create`: nothing is at the path; the apply creates it (a Skill projection, the config, a seeded draft, ...);
- `merge-managed-block`: an existing instruction file gets only its Managed block inserted or replaced;
- `replace-managed`: an existing file the Framework owns (a Host Skill projection) is written again;
- `skip-seeded`: a seeded file (config, exception register, performance budget, support matrix, project context)
  is already there: it is the user's and is never written.
A path git ignores (`kernel.git_check_ignore`, run by the command) gets one warning per target: a Host Skill
directory (count = its ignored files) or the file itself. Warnings carry no status and no exit code.
"""
from __future__ import annotations

from typing import Any, Collection, Mapping

from ...hosts import HOST_SKILL_DIRS
from ...kernel import warning_entry
from .snapshot import CONFIG_REL, Snapshot

CREATE, MERGE_BLOCK, REPLACE_MANAGED, SKIP_SEEDED = "create", "merge-managed-block", "replace-managed", "skip-seeded"
TARGET_GITIGNORED = "TARGET_GITIGNORED"
# AC wording of Story 5.6 (TR-18): the consequence every `TARGET_GITIGNORED` warning states.
GITIGNORED_CONSEQUENCE = "file này không đi theo git và không được chia sẻ qua clone"
_SKILL_DIRS = tuple(sorted(set(HOST_SKILL_DIRS.values())))


def planned_file_entries(snap: Snapshot, file_writes: Mapping[str, bytes], block_files: Collection[str],
                         drafts: Mapping[str, bytes], skipped: Collection[str]) -> list[dict[str, str]]:
    """Sorted `{path, action}` items: every path the plan writes or drafts, then the seeded files it leaves alone."""
    actions: dict[str, str] = {}
    for rel in file_writes:
        exists = snap.config_state.exists if rel == CONFIG_REL else snap.file(rel).exists
        if rel in block_files:
            actions[rel] = MERGE_BLOCK if exists else CREATE
        else:
            actions[rel] = REPLACE_MANAGED if exists else CREATE
    actions.update(dict.fromkeys(drafts, CREATE))
    for rel in skipped:
        actions.setdefault(rel, SKIP_SEEDED)
    return [{"path": rel, "action": actions[rel]} for rel in sorted(actions)]


def planned_file_paths(entries: list[dict[str, str]]) -> list[str]:
    """alpha.1 `plannedFiles`: the sorted paths the plan writes (every item but `skip-seeded`)."""
    return [e["path"] for e in entries if e["action"] != SKIP_SEEDED]


def _target(rel: str) -> str:
    for base in _SKILL_DIRS:
        if rel.startswith(base + "/"):
            return base
    return rel


def gitignored_warnings(entries: list[dict[str, str]], ignored: Collection[str]) -> list[dict[str, Any]]:
    """One `TARGET_GITIGNORED` warning per ignored target the plan writes (never for `skip-seeded` items)."""
    counts: dict[str, int] = {}
    ignored_set = set(ignored)
    for entry in entries:
        if entry["action"] != SKIP_SEEDED and entry["path"] in ignored_set:
            target = _target(entry["path"])
            counts[target] = counts.get(target, 0) + 1
    return [{**warning_entry(TARGET_GITIGNORED, n), "path": target, "consequence": GITIGNORED_CONSEQUENCE}
            for target, n in sorted(counts.items())]
