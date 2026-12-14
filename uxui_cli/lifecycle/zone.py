"""The Framework zone (AD-7, AD-8; Story 2.7, LC-05): the only paths a Transaction or its recovery may touch.

Fixed in code; nothing in the Consumer repo widens it (the repo may be untrusted: config, Ownership manifest and
`.uxui/transactions/` are all editable). It holds the Runtime directory, `.uxui/` (the Transaction directory itself
excluded), each Host's Projection directory and instruction file from the `hosts` table (every Host, so a Transaction
that drops a Host is covered), the config and the `seeded` files the Framework drafts at their default paths
(`SEEDED_ALLOWLIST`). A config `paths` / `*Ref` key pointing elsewhere is not followed: Story 5.6 (FR-55, TR-19) has
`init` draft such a file after the commit, outside any Journal (`planner/seeded_files.py`, `seeded_drafts.py`), so
recovery and `repair` never delete or overwrite a file at a repo-declared path. Story 7.4 follow-up (AD-8: `paths`
relocates the Baseline): the zone admits the Baseline by its reserved file name (`BASELINE_FILE_NAME`) in any directory
outside the Framework's own directories (`is_baseline_file`), so `<paths.root>/governance/uxui-baseline.json` and any
`paths.baseline` with that name are in the zone while a config pointing elsewhere still steers recovery onto no user
file of another name; recovery and `repair` prove such a file by the Ownership manifest hash, as every Managed file.
Story 6.8: `uxui tokens export` writes into a directory the user picks (`--out`), so the zone admits its output files by their fixed file names
(`frameworkdata.TOKEN_EXPORT_FILE_NAMES`) in any directory; the names are fixed in code. Recovery and `repair` delete or
put back such a file (one the zone admits by its name alone, `is_named_only`) only when its bytes equal an export rebuilt
from a trusted Runtime tree, never on an Ownership manifest hash (`recovery_policy`, Story 6.8 follow-up); `uninstall`,
`update`, `rollback` and `tokens export` delete one, and `rollback` / `tokens export` overwrite one, on the same proof
only (`planner/export_trust`; Backup slot Runtimes count too; a refused overwrite is `MODIFIED_MANAGED_FILE`).
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from ..config import DEFAULT_SEEDED_NAMES
from ..frameworkdata import TOKEN_EXPORT_FILE_NAMES
from ..hosts import ALL_SKILL_DIRS, HOST_INSTRUCTION_FILES
from .layout import TX_DIR_REL, VENDOR_REL
from .ownership import ALPHA1_SEEDED_PATHS

FRAMEWORK_STATE_DIR_REL = ".uxui"
CONFIG_REL = "design.config.json"
# A zone path is POSIX, relative, without empty, `.` or `..` segments, backslashes or NUL.
_SEGMENT_RE = re.compile(r"^[^/\\\x00]+$")


def is_normal_rel(rel: object) -> bool:
    """`rel` is a normalized project-relative POSIX path (the only form a Journal may list)."""
    if not isinstance(rel, str) or not rel or rel.startswith("/"):
        return False
    return all(_SEGMENT_RE.match(seg) and seg not in (".", "..") for seg in rel.split("/"))


def _under(rel: str, root: str) -> bool:
    return rel == root or rel.startswith(root + "/")


@dataclass(frozen=True)
class FrameworkZone:
    """Directories (with everything below) and single files the Framework owns in one Consumer repo."""

    dirs: frozenset[str]
    files: frozenset[str]
    excluded_dirs: frozenset[str]
    # Story 6.8: file names admitted in any directory (the outputs of `tokens export`).
    file_names: frozenset[str] = frozenset()
    # Story 7.4 follow-up: the Baseline's reserved file name, admitted in any directory outside `dirs`.
    baseline_name: str = ""

    def contains(self, rel: object) -> bool:
        if not isinstance(rel, str) or not is_normal_rel(rel):
            return False
        if any(_under(rel, d) for d in self.excluded_dirs):
            return False
        return (rel in self.files or any(_under(rel, d) for d in self.dirs) or self.is_named_file(rel)
                or self.is_baseline_file(rel))

    def is_baseline_file(self, rel: str) -> bool:
        """Story 7.4 follow-up: `rel` is a Baseline path (`paths.baseline`) the zone admits: the reserved name,
        outside every zone directory (`.uxui/`, the Runtime, Host Skill directories)."""
        return (bool(self.baseline_name) and rel.rsplit("/", 1)[-1] == self.baseline_name
                and not any(_under(rel, d) for d in self.dirs))

    def is_named_file(self, rel: str) -> bool:
        """Story 6.8: `rel` is admitted by its file name alone (a `tokens export` output)."""
        return rel.rsplit("/", 1)[-1] in self.file_names

    def is_named_only(self, rel: object) -> bool:
        """`rel` is in the zone by its file name alone: outside every zone directory and fixed file."""
        if not isinstance(rel, str) or not self.contains(rel):
            return False
        return rel not in self.files and not any(_under(rel, d) for d in self.dirs) and self.is_named_file(rel)

    def may_hold_created_dir(self, rel: object) -> bool:
        """A directory a Transaction may have created: inside the zone, or above one of its roots (`.claude`)."""
        if not isinstance(rel, str) or not is_normal_rel(rel):
            return False
        return self.contains(rel) or any(root.startswith(f"{rel}/") for root in (*self.dirs, *self.files))

    def outside(self, rels: list[str]) -> list[str]:
        return sorted({rel for rel in rels if not self.contains(rel)})


# `seeded` files the Framework drafts (AD-8), only ever at these default paths.
# Story 7.1a (AD-8, AD-14): the Token bridge too.
SEEDED_ALLOWLIST: tuple[str, ...] = (*ALPHA1_SEEDED_PATHS, DEFAULT_SEEDED_NAMES["tokenBridge"])
# Story 7.4 (AD-8): the Baseline, a Managed file of source `baseline`, at its default path (`paths.root` default).
BASELINE_REL = DEFAULT_SEEDED_NAMES["baseline"]
# Story 7.4 follow-up: its file name, reserved: `paths.baseline` may name another directory, never another name.
BASELINE_FILE_NAME = BASELINE_REL.rsplit("/", 1)[-1]


def framework_zone() -> FrameworkZone:
    """The zone: built-in paths and the `hosts` table only (never the config, the manifest or the Journal)."""
    files = {CONFIG_REL, *SEEDED_ALLOWLIST, BASELINE_REL, *HOST_INSTRUCTION_FILES.values()}
    dirs = {VENDOR_REL, FRAMEWORK_STATE_DIR_REL, *ALL_SKILL_DIRS}  # Story 8.4: `.gemini/skills` stays (AD-25)
    return FrameworkZone(dirs=frozenset(dirs), files=frozenset(files), excluded_dirs=frozenset({TX_DIR_REL}),
                         file_names=frozenset(TOKEN_EXPORT_FILE_NAMES.values()),  # Story 6.8
                         baseline_name=BASELINE_FILE_NAME)
