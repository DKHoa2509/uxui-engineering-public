"""Story 2.5: `init`, `update` and `rollback` stop on a Modified managed file (FR-2; AD-6, AD-8).

The check lives in the planner (`lifecycle/planner/drift.py`). Scenario of every AC: the Consumer repo
was installed at alpha.1 and updated to alpha.2, then the user appended a line to an installed Skill.
Apply and dry-run stop with exit 4 `MODIFIED_MANAGED_FILE`, the Envelope lists the path in
`modifiedManagedFiles`, and no file or directory changes. A managed entry another source wrote never
stops `update` and is never touched by it. LC-02 `baseline-cli` proof: `test_lifecycle_modified_baseline.py`.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path
from typing import Callable

import pytest

from tests.lifecycle_guards.consumer import (
    FIXTURE_SKILL_REL,
    Release,
    build_release,
    init,
    ok,
    refused,
    rollback,
    tree_state,
    update,
)

R1, R2 = "4.0.0-alpha.1", "4.0.0-alpha.2"
CUSTOMER_LINE = b"MY CUSTOM NOTE\n"
MANIFEST_REL = ".uxui/managed-files.json"
# A managed file another command (`baseline`) wrote: `update` does not own it (AD-8).
OTHER_SOURCE_REL = ".uxui/baseline/issues.json"
OTHER_SOURCE = "baseline"


@pytest.fixture(scope="module")
def releases(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Release]:
    base = tmp_path_factory.mktemp("story-2-5-releases")
    return {R1: build_release(base, R1, new_skill=False), R2: build_release(base, R2, new_skill=False)}


def _updated_and_edited(project: Path, rels: dict[str, Release], *, update_to_r2: bool = True) -> bytes:
    """alpha.1 installed, updated to alpha.2, then a line appended to the installed Skill; its new bytes.

    Story 2.10a: `init` reruns on alpha.1 (`update_to_r2=False`): on a repo at alpha.2 this alpha.1 CLI stops first
    with `CLI_OLDER_THAN_RUNTIME`."""
    project.mkdir()
    ok(init(project, rels[R1]))
    if update_to_r2:
        ok(update(project, rels[R2]))
    skill = project / FIXTURE_SKILL_REL
    edited = skill.read_bytes() + CUSTOMER_LINE
    skill.write_bytes(edited)
    return edited


Run = Callable[[Path, dict[str, Release]], subprocess.CompletedProcess[str]]
APPLY: dict[str, Run] = {
    "rollback": lambda p, r: rollback(p, R1),
    "update": lambda p, r: update(p, r[R2]),
    "init": lambda p, r: init(p, r[R1]),
}
DRY_RUN: dict[str, Run] = {
    "rollback": lambda p, r: rollback(p, R1, apply=False),
    "update": lambda p, r: update(p, r[R2], apply=False),
    "init": lambda p, r: init(p, r[R1], apply=False),
}


@pytest.mark.parametrize("command", sorted(APPLY))
def test_story_2_5_apply_stops_on_a_modified_managed_file(
        command: str, tmp_path: Path, releases: dict[str, Release]) -> None:
    project = tmp_path / "consumer"
    edited = _updated_and_edited(project, releases, update_to_r2=command != "init")
    before = tree_state(project)
    env = refused(APPLY[command](project, releases), "MODIFIED_MANAGED_FILE")
    assert env["modifiedManagedFiles"] == [FIXTURE_SKILL_REL]
    assert env["paths"] == [FIXTURE_SKILL_REL]
    assert FIXTURE_SKILL_REL in env["error"]
    assert (project / FIXTURE_SKILL_REL).read_bytes() == edited
    assert tree_state(project) == before


@pytest.mark.parametrize("command", sorted(DRY_RUN))
def test_story_2_5_dry_run_lists_modified_managed_files_and_writes_nothing(
        command: str, tmp_path: Path, releases: dict[str, Release]) -> None:
    project = tmp_path / "consumer"
    _updated_and_edited(project, releases, update_to_r2=command != "init")
    before = tree_state(project)
    env = refused(DRY_RUN[command](project, releases), "MODIFIED_MANAGED_FILE")
    assert env["modifiedManagedFiles"] == [FIXTURE_SKILL_REL]
    assert tree_state(project) == before


def test_story_2_5_update_ignores_a_drifted_entry_of_another_source(
        tmp_path: Path, releases: dict[str, Release]) -> None:
    project = tmp_path / "consumer"
    project.mkdir()
    ok(init(project, releases[R1]))
    other = project / OTHER_SOURCE_REL
    other.parent.mkdir(parents=True)
    other.write_bytes(b'{"issues": ["edited by the user"]}\n')
    manifest_path = project / MANIFEST_REL
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    # Recorded hash of other bytes: the entry has drifted.
    entry = {"sha256": hashlib.sha256(b"{}\n").hexdigest(), "owner": "framework", "source": OTHER_SOURCE}
    manifest["files"][OTHER_SOURCE_REL] = entry
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    other_bytes = other.read_bytes()

    plan = ok(update(project, releases[R2], apply=False))
    assert OTHER_SOURCE_REL not in plan["filesDeleted"]
    assert OTHER_SOURCE_REL not in plan["filesWritten"]
    ok(update(project, releases[R2]))
    assert other.read_bytes() == other_bytes
    after = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert after["files"][OTHER_SOURCE_REL] == entry
