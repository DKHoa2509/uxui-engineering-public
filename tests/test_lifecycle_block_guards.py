"""Story 2.4: ambiguous Managed block markers and non-UTF-8 instruction files stop every write command.

Covers FR-1, FR-9; AD-5, AD-8; audit LC-06 (duplicate markers), LC-14 (non-UTF-8 -> exit 4, not 5).
A Host instruction file with a number of `uxui-core` marker pairs other than 0 or 1 gives exit 4
`AMBIGUOUS_MANAGED_BLOCK`; bytes that are not UTF-8 give exit 4 `NON_UTF8_FILE`. Either way no file or
directory of the Consumer repo changes, and `uninstall --apply` removes no part of any block.
"""
from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Callable

import pytest

from tests.lifecycle_guards.consumer import (
    INSTRUCTION_REL,
    MARKER_END,
    MARKER_START,
    Release,
    build_release,
    init,
    ok,
    refused,
    rollback,
    tree_state,
    uninstall,
    update,
)
from uxui_cli.kernel import ConflictError, Level, ReasonCode, Status
from uxui_cli.lifecycle import merge_managed_block, remove_managed_block

R1, R2, R3 = "4.0.0-alpha.1", "4.0.0-alpha.2", "4.0.0-alpha.3"
BLOCK = f"{MARKER_START}\nTEAM RULE\n{MARKER_END}"
# Marker layouts of a fresh project's instruction file (no Ownership manifest yet).
FRESH_LAYOUTS = {
    "stray-start": f"# Team\n\n{MARKER_START}\nnotes\n",
    "stray-end": f"# Team\n\nnotes\n{MARKER_END}\n",
    "two-pairs": f"# Team\n\n{BLOCK}\n\ntail\n\n{BLOCK}\n",
    "end-before-start": f"# Team\n\n{MARKER_END}\nnotes\n{MARKER_START}\n",
}
NON_UTF8 = b"# caf\xe9 latin1\n"


@pytest.fixture(scope="module")
def releases(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Release]:
    base = tmp_path_factory.mktemp("story-2-4-block-releases")
    return {v: build_release(base, v, new_skill=False) for v in (R1, R2, R3)}


def _installed(project: Path, rels: dict[str, Release], *, update_to_r2: bool = True) -> None:
    """alpha.1 installed, then updated to alpha.2 (keeps a Backup slot of alpha.1 for `rollback`).

    Story 2.10a: `init` reruns on alpha.1 (`update_to_r2=False`): on a repo at alpha.2 this alpha.1 CLI stops first
    with `CLI_OLDER_THAN_RUNTIME`."""
    project.mkdir()
    ok(init(project, rels[R1]))
    if update_to_r2:
        ok(update(project, rels[R2]))


def _two_pairs(data: bytes) -> bytes:
    """The installed block written twice (a copy pasted below the original)."""
    text = data.decode("utf-8")
    start, end = text.index(MARKER_START), text.index(MARKER_END) + len(MARKER_END)
    return (text + "\n" + text[start:end] + "\n").encode("utf-8")


def _stray_start(data: bytes) -> bytes:
    return (MARKER_START + "\n").encode("utf-8") + data


def _non_utf8(data: bytes) -> bytes:
    return data + b"caf\xe9\n"


Command = Callable[[Path, dict[str, Release]], subprocess.CompletedProcess[str]]
WRITE_COMMANDS: dict[str, Command] = {
    "init": lambda p, r: init(p, r[R1]),
    "update": lambda p, r: update(p, r[R3]),
    "rollback": lambda p, r: rollback(p, R1),
    "uninstall": lambda p, r: uninstall(p),
}
BREAKAGES: dict[str, tuple[Callable[[bytes], bytes], str]] = {
    "two-pairs": (_two_pairs, "AMBIGUOUS_MANAGED_BLOCK"),
    "stray-start": (_stray_start, "AMBIGUOUS_MANAGED_BLOCK"),
    "non-utf8": (_non_utf8, "NON_UTF8_FILE"),
}


@pytest.mark.parametrize("layout", sorted(FRESH_LAYOUTS))
def test_story_2_4_init_refuses_ambiguous_markers_in_a_fresh_project(
        layout: str, tmp_path: Path, releases: dict[str, Release]) -> None:
    project = tmp_path / "consumer"
    project.mkdir()
    (project / INSTRUCTION_REL).write_text(FRESH_LAYOUTS[layout], encoding="utf-8", newline="\n")
    before = tree_state(project)
    for apply in (False, True):
        env = refused(init(project, releases[R1], apply=apply), "AMBIGUOUS_MANAGED_BLOCK")
        assert env["paths"] == [INSTRUCTION_REL]
        assert tree_state(project) == before


@pytest.mark.parametrize("command", sorted(WRITE_COMMANDS))
@pytest.mark.parametrize("breakage", sorted(BREAKAGES))
def test_story_2_4_every_write_command_touching_a_broken_instruction_file_changes_nothing(
        breakage: str, command: str, tmp_path: Path, releases: dict[str, Release]) -> None:
    project = tmp_path / "consumer"
    _installed(project, releases, update_to_r2=command != "init")
    break_file, code = BREAKAGES[breakage]
    target = project / INSTRUCTION_REL
    target.write_bytes(break_file(target.read_bytes()))
    before = tree_state(project)
    env = refused(WRITE_COMMANDS[command](project, releases), code)
    assert env["paths"] == [INSTRUCTION_REL]
    assert INSTRUCTION_REL in env["error"]
    assert tree_state(project) == before


def test_story_2_4_non_utf8_instruction_file_is_exit_4_with_path_and_fix(
        tmp_path: Path, releases: dict[str, Release]) -> None:
    project = tmp_path / "consumer"
    project.mkdir()
    (project / INSTRUCTION_REL).write_bytes(NON_UTF8)
    before = tree_state(project)
    for apply in (False, True):
        env = refused(init(project, releases[R1], apply=apply), "NON_UTF8_FILE")
        assert env["exitCode"] == 4
        assert INSTRUCTION_REL in env["error"] and "save it with UTF-8 encoding" in env["error"]
        assert tree_state(project) == before


@pytest.mark.parametrize("code", ["AMBIGUOUS_MANAGED_BLOCK", "NON_UTF8_FILE"])
def test_story_2_4_new_codes_are_run_level_blocked_exit_4(code: str) -> None:
    member = ReasonCode[code]
    assert (member.code, member.level, member.status, member.exit_code) == (code, Level.RUN, Status.BLOCKED, 4)
    assert ConflictError("x", reason_code=code).exit_code == 4


def test_story_2_4_block_helpers_refuse_without_returning_partial_bytes() -> None:
    two = f"{BLOCK}\n\n{BLOCK}\n".encode("utf-8")
    with pytest.raises(ConflictError) as merged:
        merge_managed_block(two, "body", rel=INSTRUCTION_REL, expected_prev_block_sha="0" * 64)
    with pytest.raises(ConflictError) as removed:
        remove_managed_block(two, rel=INSTRUCTION_REL)
    with pytest.raises(ConflictError) as latin1:
        remove_managed_block(NON_UTF8, rel=INSTRUCTION_REL)
    assert [e.value.reason_code for e in (merged, removed, latin1)] == [
        "AMBIGUOUS_MANAGED_BLOCK", "AMBIGUOUS_MANAGED_BLOCK", "NON_UTF8_FILE"]
    assert all(e.value.paths == [INSTRUCTION_REL] for e in (merged, removed, latin1))
