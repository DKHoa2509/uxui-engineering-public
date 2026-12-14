"""Epic 2 review HIGH 1 (FR-5; AD-7, AD-8; LC-05): a planted Journal never deletes or overwrites the user's own files
inside the Framework zone.

The zone holds every file under `.claude/skills/` (user Skills too) and whole `CLAUDE.md` / `AGENTS.md` (user text
around the Managed block). `createdHashes` and `.complete` are written by whoever writes the Journal, so they prove
nothing: recovery and `repair` delete or replace a file only when the Framework recorded it (Ownership manifest hash,
a Runtime Skill projection, the Runtime directory or `.uxui/` internals); an instruction file is changed only in its
Managed block region. Commands run through the CLI child (`tests.ledger.cli.run_cli`); post-fix tests of LC-05.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from tests.ledger.cli import run_cli
from tests.lifecycle_guards.consumer import MARKER_START, Release, build_release, envelope, init, ok

R1 = "4.0.0-alpha.1"
JOURNAL_REL = ".uxui/transactions/active.json"
TX_DIR_REL = ".uxui/transactions"
TX_ID = "deadbeef0301"
USER_SKILL_REL = ".claude/skills/my-own/SKILL.md"
USER_SKILL = b"---\nname: my-own\n---\nmy own skill\n"
USER_TEXT = b"# My project rules\n\nKeep this text.\n"
PLANTED = b"planted by a forged Journal\n"
TARGETS = (USER_SKILL_REL, "CLAUDE.md")


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


@pytest.fixture(scope="module")
def release(tmp_path_factory: pytest.TempPathFactory) -> Release:
    return build_release(tmp_path_factory.mktemp("ownership-release"), R1, new_skill=False)


def _user_files(project: Path) -> None:
    (project / USER_SKILL_REL).parent.mkdir(parents=True, exist_ok=True)
    (project / USER_SKILL_REL).write_bytes(USER_SKILL)
    (project / "CLAUDE.md").write_bytes(USER_TEXT)


def _plant(project: Path, listed_as: str, state: str = "PREIMAGES_SAVED") -> None:
    """Schema-valid Journal listing the user's Skill and `CLAUDE.md` with matching hashes and a matching `.complete`."""
    tx = project / TX_DIR_REL
    pre = tx / f"pre-{TX_ID}"
    pre.mkdir(parents=True)
    preimages: dict[str, str] = {}
    if listed_as == "replaced":
        for rel in TARGETS:
            (pre / rel).parent.mkdir(parents=True, exist_ok=True)
            (pre / rel).write_bytes(PLANTED)
            preimages[rel] = _sha(PLANTED)
    (pre / ".complete").write_text(json.dumps({"txId": TX_ID, "preimages": preimages}), encoding="utf-8")
    created = {rel: _sha((project / rel).read_bytes()) for rel in TARGETS} if listed_as == "created" else {}
    (project / JOURNAL_REL).write_text(json.dumps({
        "schemaVersion": 2, "txId": TX_ID, "kind": "update", "state": state, "startedAt": "2026-12-13T00:00:00Z",
        "createdFiles": sorted(created), "createdHashes": created, "replacedFiles": sorted(preimages),
        "createdDirectories": [], "runtime": {"action": "none", "hadPrior": False}}), encoding="utf-8")


def _assert_user_files_kept(project: Path) -> None:
    assert (project / USER_SKILL_REL).read_bytes() == USER_SKILL
    text = (project / "CLAUDE.md").read_bytes()
    assert text.startswith(USER_TEXT) and PLANTED not in text, text


@pytest.mark.parametrize("listed_as", ["created", "replaced"])
@pytest.mark.parametrize("state", ["PREIMAGES_SAVED", "FILES_WRITTEN"])
def test_LC_05_planted_journal_keeps_user_skill_and_claude_md_on_init(
        listed_as: str, state: str, tmp_path: Path, release: Release) -> None:
    project = tmp_path / "consumer"
    project.mkdir()
    _user_files(project)
    _plant(project, listed_as, state)

    env = ok(init(project, release))

    _assert_user_files_kept(project)
    assert MARKER_START in (project / "CLAUDE.md").read_text(encoding="utf-8")  # init still merged its block
    assert set(TARGETS) <= set(env["recovery"]["kept"]), env["recovery"]
    assert not set(TARGETS) & set(env["recovery"]["removed"] + env["recovery"]["restored"]), env["recovery"]


def test_LC_05_planted_preimages_never_overwrite_user_files_on_repair(tmp_path: Path, release: Release) -> None:
    """A damaged Journal plus a `pre-*/` whose Lock preimage equals the Lock: `repair` rebuilds from the preimages."""
    project = tmp_path / "consumer"
    project.mkdir()
    ok(init(project, release))
    (project / USER_SKILL_REL).parent.mkdir(parents=True)
    (project / USER_SKILL_REL).write_bytes(USER_SKILL)
    claude = (project / "CLAUDE.md").read_bytes()
    (project / "CLAUDE.md").write_bytes(USER_TEXT + b"\n" + claude)
    with_user_text = (project / "CLAUDE.md").read_bytes()
    pre = project / TX_DIR_REL / f"pre-{TX_ID}"
    for rel, data in ((".uxui/lock.json", (project / ".uxui/lock.json").read_bytes()), (USER_SKILL_REL, PLANTED),
                      ("CLAUDE.md", PLANTED)):
        (pre / rel).parent.mkdir(parents=True, exist_ok=True)
        (pre / rel).write_bytes(data)
    (project / JOURNAL_REL).write_bytes(b'{"schemaVersion": 2, "txId": "dead')  # damaged: content ignored

    proc = run_cli("repair", "--project", project, "--apply", "--json")
    env = envelope(proc)

    assert (project / USER_SKILL_REL).read_bytes() == USER_SKILL, env
    assert (project / "CLAUDE.md").read_bytes() == with_user_text, env
    assert proc.returncode == 0, env
    assert set(TARGETS) <= set(env["repair"]["kept"]) and not set(TARGETS) & set(env["repair"]["restored"]), env

