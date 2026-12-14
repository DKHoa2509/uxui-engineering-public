"""Story 2.4: every projecting write command refuses to overwrite an Unmanaged file (FR-1; AD-6, AD-8).

The collision check lives in the planner (`lifecycle/planner/collisions.py`) and `init`, `install`,
`update`, `rollback` run the same case: a Host Skill path the new projection writes already holds a
customer file. Each stops with exit 4 `UNMANAGED_COLLISION`, the Envelope names the path, and no file
or directory of the Consumer repo changes. LC-01/LC-06 `baseline-cli` proofs: `test_lifecycle_unmanaged_baseline.py`.
"""
from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Callable

import pytest

from tests.lifecycle_guards.consumer import (
    CUSTOMER_BYTES,
    FIXTURE_SKILL_REL,
    INSTRUCTION_REL,
    MARKER_END,
    MARKER_START,
    NEW_SKILL_REL,
    Release,
    build_release,
    init,
    install,
    ok,
    refused,
    rollback,
    tree_state,
    update,
)

R1, R2, R3 = "4.0.0-alpha.1", "4.0.0-alpha.2", "4.0.0-alpha.3"
UNTRACKED_BLOCK = f"# Team\n\n{MARKER_START}\nTEAM RULE: never delete this\n{MARKER_END}\n\ntail\n".encode("utf-8")


@pytest.fixture(scope="module")
def releases(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Release]:
    base = tmp_path_factory.mktemp("story-2-4-releases")
    return {
        "plain-r1": build_release(base, R1, new_skill=False),
        "new-r2": build_release(base, R2, new_skill=True),
        "plain-r3": build_release(base, R3, new_skill=False),
    }


def _customer(project: Path, rel: str) -> None:
    path = project / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(CUSTOMER_BYTES)


Run = Callable[[], subprocess.CompletedProcess[str]]


def _case_init(project: Path, rels: dict[str, Release]) -> tuple[str, Run]:
    _customer(project, FIXTURE_SKILL_REL)
    return FIXTURE_SKILL_REL, lambda: init(project, rels["plain-r1"])


def _case_install(project: Path, rels: dict[str, Release]) -> tuple[str, Run]:
    _customer(project, FIXTURE_SKILL_REL)
    return FIXTURE_SKILL_REL, lambda: install(project, rels["plain-r1"])


def _case_update(project: Path, rels: dict[str, Release]) -> tuple[str, Run]:
    ok(init(project, rels["plain-r1"]))
    _customer(project, NEW_SKILL_REL)
    return NEW_SKILL_REL, lambda: update(project, rels["new-r2"])


def _case_rollback(project: Path, rels: dict[str, Release]) -> tuple[str, Run]:
    # The Backup slot of alpha.2 projects `uxui-new`; alpha.3 dropped it, then the customer wrote that path.
    ok(init(project, rels["new-r2"]))
    ok(update(project, rels["plain-r3"]))
    assert not (project / NEW_SKILL_REL).exists()
    _customer(project, NEW_SKILL_REL)
    return NEW_SKILL_REL, lambda: rollback(project, R2)


CASES = {"init": _case_init, "install": _case_install, "update": _case_update, "rollback": _case_rollback}


@pytest.mark.parametrize("command", sorted(CASES))
def test_story_2_4_every_projecting_command_refuses_an_unmanaged_collision(
        command: str, tmp_path: Path, releases: dict[str, Release]) -> None:
    project = tmp_path / "consumer"
    project.mkdir()
    rel, run = CASES[command](project, releases)
    before = tree_state(project)
    env = refused(run(), "UNMANAGED_COLLISION")
    assert env["paths"] == [rel]
    assert rel in env["error"]
    assert (project / rel).read_bytes() == CUSTOMER_BYTES
    assert tree_state(project) == before


def test_story_2_4_update_dry_run_reports_the_collision_and_writes_nothing(
        tmp_path: Path, releases: dict[str, Release]) -> None:
    project = tmp_path / "consumer"
    project.mkdir()
    ok(init(project, releases["plain-r1"]))
    _customer(project, NEW_SKILL_REL)
    before = tree_state(project)
    env = refused(update(project, releases["new-r2"], apply=False), "UNMANAGED_COLLISION")
    assert env["paths"] == [NEW_SKILL_REL]
    assert tree_state(project) == before


def test_story_2_4_a_projected_path_with_identical_bytes_is_not_a_collision(
        tmp_path: Path, releases: dict[str, Release]) -> None:
    source = tmp_path / "source"
    source.mkdir()
    ok(init(source, releases["plain-r1"]))
    project = tmp_path / "consumer"
    (project / FIXTURE_SKILL_REL).parent.mkdir(parents=True)
    (project / FIXTURE_SKILL_REL).write_bytes((source / FIXTURE_SKILL_REL).read_bytes())
    ok(init(project, releases["plain-r1"]))


def test_story_2_4_init_refuses_an_untracked_managed_block_that_differs(
        tmp_path: Path, releases: dict[str, Release]) -> None:
    project = tmp_path / "consumer"
    project.mkdir()
    (project / INSTRUCTION_REL).write_bytes(UNTRACKED_BLOCK)
    before = tree_state(project)
    for proc in (init(project, releases["plain-r1"], apply=False), init(project, releases["plain-r1"])):
        env = refused(proc, "UNMANAGED_COLLISION")
        assert env["paths"] == [INSTRUCTION_REL]
        assert tree_state(project) == before


def test_story_2_4_an_untracked_block_equal_to_the_new_one_is_adopted(
        tmp_path: Path, releases: dict[str, Release]) -> None:
    source = tmp_path / "source"
    source.mkdir()
    ok(init(source, releases["plain-r1"]))
    project = tmp_path / "consumer"
    project.mkdir()
    (project / INSTRUCTION_REL).write_bytes((source / INSTRUCTION_REL).read_bytes())
    ok(init(project, releases["plain-r1"]))
    assert (project / INSTRUCTION_REL).read_bytes() == (source / INSTRUCTION_REL).read_bytes()
