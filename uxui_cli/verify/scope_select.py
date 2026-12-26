"""Apply the Scope file of a `changed`/`staged` run to the files consumer verify selects (Story 3.5, AD-5, AD-13).

The Scope file of R1 is the changed File UI of the App scope (Story 5.4: of the App scopes the run selected, placed
by `config.placement` through `run_selection`); a changed File UI they do not read is only counted
(`changedFilesOutsideAppScope`) and no Check of the app reads it. A non-empty Scope
file always yields the conformance gap `SCOPE_EXCLUDED` / `partial-scope`, counted as the File UI of the App
scope not in the Scope file (at least 1), so a narrow run is never `PASS`. Live exception register entries on
files outside the Scope file still count in `EXCEPTIONS_ACTIVE` (AD-5: gaps by App scope, not by Scope file): they
match no Issue of the run, and `outcome` counts every unmatched live entry (review C-1).
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ..config import is_template_candidate
from .file_kinds import is_swept
from .run_selection import RunSelection
from .scope import ScopeSelection, nfc

# Report keys the run reads: Envelope fields of a narrow run, and the inputs of its conformance gaps.
NARROW_FIELDS = "narrowScope"
UNCOVERED_UI = "uncoveredUiFiles"
# Internal (not an Envelope field): the only changes of the Scope are ones the run cannot read (`ScopeSelection.unread`).
ONLY_UNREAD = "onlyUnreadChanges"
PARTIAL_SCOPE = "partial-scope"
# Minimum `count` of a gap that has a source (AD-5): a Scope file that covers every File UI still left out
# the File UI the run did not look for. `outcome` applies it after the union with the File UI the config leaves out.
MIN_GAP_COUNT = 1


@dataclass
class NarrowScan:
    """Selection of a narrow run: files to check (file to resolve references from, Envelope path), unsupported
    File UI, staged content by path (None for `changed`), and the report fields. `not_run`: Framework test/story
    files of the Scope file kept unchecked because the import graph is not known (`RunSelection.not_run`)."""

    selected: list[tuple[Path, str]]
    unsupported: list[str]
    texts: Mapping[str, bytes] | None
    fields: dict[str, Any] = field(default_factory=dict)
    not_run: list[str] = field(default_factory=list)
    swept: list[str] = field(default_factory=list)  # Story 6.9b: Scope files `raw-literal-sweep` reads
    unread: bool = False  # something changed that this run cannot read: not "no changed files"

    @property
    def empty(self) -> bool:
        return not self.selected and not self.unsupported and not self.not_run and not self.swept

    @property
    def only_unread(self) -> bool:
        return self.empty and self.unread


def narrow_to_scope(selection: ScopeSelection, root: Path, run: RunSelection, disk_selected: Sequence[tuple[Path, str]],
                    disk_unsupported: Sequence[str], sweep_targets: Mapping[str, str | None] | None = None) -> NarrowScan:
    """The files of `selection` the run's App scopes read; `disk_*` (the `--scope full` selection) give the gap count.
    Story 6.9b (AD-13): a changed file `raw-literal-sweep` reads in this run (`sweep_targets`) is in the Scope file
    too, in an App scope or not; a non-File-UI file no Source adapter reads is then swept only, never `UNSUPPORTED`."""
    targets = sweep_targets or {}
    staged = selection.index_blobs
    selected: list[tuple[Path, str]] = []
    unsupported: list[str] = []
    not_run: list[str] = []
    swept: list[str] = []
    outside = 0
    for f in selection.files:
        if is_template_candidate(f.path) and not run.is_ui(f.path) and not is_swept(f.path):
            continue  # a template that writes no HTML (`resolve_scope` knows the suffix only)
        present = (f.path in staged) if staged is not None else (root / f.disk).is_file()
        if f.path in targets and present:
            swept.append(f.path)
        if not run.reads(f.path):
            outside += 0 if f.path in targets else 1
        elif run.suspect(f.path):
            not_run.append(f.path)
        elif run.unsupported_suffix(f.path):
            if run.is_ui(f.path):
                unsupported.append(f.path)
        elif present:
            selected.append((root / f.disk, f.path))
    in_scope = {p for _, p in selected} | set(unsupported) | set(not_run) | set(swept)
    ui_files = {nfc(rel) for _, rel in disk_selected if run.is_ui(rel)}
    ui_files |= {nfc(rel) for rel in disk_unsupported}
    ui_files |= {nfc(rel) for rel in run.not_run if run.is_ui(rel)}
    changed = sorted(in_scope)
    narrow = NarrowScan(selected, unsupported, staged, not_run=not_run, swept=swept, unread=bool(selection.unread))
    narrow.fields = {
        "base": selection.base,
        "baseRef": selection.base_ref,
        "scopeFileCount": len(changed),
        "changedFiles": changed,
        "changedFilesOutsideAppScope": outside,
        UNCOVERED_UI: len(ui_files - in_scope),
        ONLY_UNREAD: narrow.only_unread,
    }
    return narrow


def scoped_issues(issues: list[dict[str, Any]], narrow: NarrowScan) -> tuple[list[dict[str, Any]], int]:
    """(Issues of files in the Scope file or of no file, number of Issues left out as outside the Scope)."""
    in_scope = set(narrow.fields["changedFiles"])
    kept = [i for i in issues if not i.get("file") or i["file"] in in_scope]
    return kept, len(issues) - len(kept)
