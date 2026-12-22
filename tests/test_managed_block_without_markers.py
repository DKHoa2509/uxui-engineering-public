"""A Managed block whose marker lines were removed: its recorded text is replaced in place or removed; text that was
changed is the user's, kept and reported (`lifecycle.unmarked_block`)."""
from __future__ import annotations

import importlib
import time
from pathlib import Path
from typing import Any

import pytest

from tests.lifecycle_guards.consumer import (INSTRUCTION_REL, MARKER_END, MARKER_START, Release, build_release, init, ok,
                                             uninstall, update)
from tests.lifecycle_guards.killed_writer import run_cli_killed_writing
from uxui_cli.hosts import BODY_TITLE
from uxui_cli.kernel import sha256_bytes

R1, R2 = "4.0.0-alpha.1", "4.0.0-alpha.2"
BLOCK_MODULE = "uxui_cli.lifecycle.managed_block"  # a package internal, loaded by name
_BLOCK = importlib.import_module(BLOCK_MODULE)
BEFORE, AFTER = b"# Mine\n\nfirst\n\n", b"\nlast words\n"


@pytest.fixture(scope="module")
def releases(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Release]:
    base = tmp_path_factory.mktemp("rel")
    return {v: build_release(base, v, new_skill=False) for v in (R1, R2)}


def _unmarked(project: Path, release: Release, *, newline: bytes = b"\n", edit: bool = False) -> bytes:
    """An installed repo whose CLAUDE.md holds the block text between user text, without the markers."""
    project.mkdir()
    (project / INSTRUCTION_REL).write_bytes(BEFORE)
    ok(init(project, release))
    path = project / INSTRUCTION_REL
    text = path.read_bytes().replace(MARKER_START.encode() + b"\n", b"").replace(MARKER_END.encode() + b"\n", AFTER)
    if edit:
        text = text.replace(BODY_TITLE.encode() + b"\n", BODY_TITLE.encode() + b"\n- my own line\n")
    path.write_bytes(text.replace(b"\n", newline))
    return path.read_bytes()


def _titles(project: Path) -> int:
    return (project / INSTRUCTION_REL).read_text(encoding="utf-8").count(BODY_TITLE)


@pytest.mark.parametrize("newline", [b"\n", b"\r\n"])
def test_init_replaces_the_text_in_place(tmp_path: Path, releases: dict[str, Release], newline: bytes) -> None:
    project = tmp_path / "repo"
    _unmarked(project, releases[R1], newline=newline)
    env = ok(init(project, releases[R1]))
    data = (project / INSTRUCTION_REL).read_bytes()
    assert _titles(project) == 1 and data.count(MARKER_START.encode()) == 1
    assert data.startswith(BEFORE.replace(b"\n", newline)) and data.endswith(AFTER.replace(b"\n", newline))
    assert "warnings" not in env


def test_update_replaces_the_text_of_the_older_version(tmp_path: Path, releases: dict[str, Release]) -> None:
    project = tmp_path / "repo"
    _unmarked(project, releases[R1])
    ok(update(project, releases[R2]))
    text = (project / INSTRUCTION_REL).read_text(encoding="utf-8")
    assert _titles(project) == 1 and R2 in text and R1 not in text


def test_uninstall_removes_the_text_and_keeps_the_rest(tmp_path: Path, releases: dict[str, Release]) -> None:
    project = tmp_path / "repo"
    _unmarked(project, releases[R1])
    env = ok(uninstall(project))
    data = (project / INSTRUCTION_REL).read_bytes()
    assert _titles(project) == 0 and data.startswith(BEFORE) and data.endswith(AFTER)
    assert env["managedBlocksToStrip"] == [INSTRUCTION_REL]


def test_changed_text_is_kept_with_a_warning(tmp_path: Path, releases: dict[str, Release]) -> None:
    project = tmp_path / "repo"
    before = _unmarked(project, releases[R1], edit=True)
    env = ok(init(project, releases[R1]))
    assert (project / INSTRUCTION_REL).read_bytes().startswith(before) and _titles(project) == 2
    (warning,) = env["warnings"]
    assert (warning["code"], warning["path"]) == ("MODIFIED_MANAGED_BLOCK", INSTRUCTION_REL)
    env = ok(uninstall(project))
    assert b"- my own line\n" in (project / INSTRUCTION_REL).read_bytes()


def test_killed_while_replacing_the_text_loses_nothing(tmp_path: Path, releases: dict[str, Release]) -> None:
    project = tmp_path / "repo"
    before = _unmarked(project, releases[R1])
    rel = releases[R2]
    run_cli_killed_writing(INSTRUCTION_REL, project, tmp_path / "hook", "update", "--project", project, "--to", rel.version,
                           "--artifact", rel.zip_path, "--sha256", rel.sha256, "--apply", "--json")
    assert (project / INSTRUCTION_REL).read_bytes() == before
    ok(update(project, rel))
    data = (project / INSTRUCTION_REL).read_bytes()
    assert _titles(project) == 1 and data.startswith(BEFORE) and data.endswith(AFTER)


def _merge(text: str, recorded: str | None, body: str) -> bytes:
    merged: bytes = _BLOCK.merge_managed_block(text.encode(), body, rel=INSTRUCTION_REL, expected_prev_block_sha=recorded)[0]
    return merged


def test_text_nobody_recorded_is_never_touched() -> None:
    body = f"{BODY_TITLE}\n- new"
    text = f"intro\n\n{BODY_TITLE}\n- old\n"
    assert _merge(text, None, body).startswith(text.encode())
    recorded: Any = sha256_bytes(_BLOCK.render_managed_block(f"{BODY_TITLE}\n- older").encode())
    assert _merge(text, recorded, body).startswith(text.encode())
    assert _BLOCK.remove_managed_block(text.encode(), rel=INSTRUCTION_REL, expected_block_sha=recorded) == (text.encode(), False)


def test_search_is_bounded_on_a_large_file_of_titles() -> None:
    text = (BODY_TITLE + "\n") * 40_000
    started = time.perf_counter()
    assert _merge(text, "0" * 64, f"{BODY_TITLE}\n- new").startswith(text.encode())
    assert time.perf_counter() - started < 10
