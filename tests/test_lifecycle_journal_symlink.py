"""Full review H-2 (FR-5; AD-7, AD-8; LC-05): the Journal is never written or read through a symlink.

`.uxui/transactions/active.json` (or `.uxui/transactions/` itself) pointing outside the Consumer repo made `update`
write its Journal there and create missing parent directories outside the repo. Every Journal path now goes through
`kernel.safe_inside`, as the Lock and the Ownership manifest already did: a symlinked target or parent component
stops the command with `SYMLINK_FORBIDDEN` (exit 4) and nothing is written or created outside the project (`repair`
with no Journal open reads no Ownership manifest and writes nothing, so a symlinked manifest does not stop it). Commands run through the CLI child; post-fix tests of LC-05.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from tests.ledger.cli import run_cli
from tests.lifecycle_guards.consumer import Release, build_release, init, ok, refused, tree_state, update

R1, R2 = "4.0.0-alpha.1", "4.0.0-alpha.2"
TX_REL = ".uxui/transactions"
JOURNAL_REL = f"{TX_REL}/active.json"
FORGED = {"schemaVersion": 2, "txId": "deadbeef0303", "kind": "update", "state": "PREIMAGES_SAVED",
          "startedAt": "2026-12-13T00:00:00Z", "createdFiles": [], "createdHashes": {}, "replacedFiles": [],
          "createdDirectories": [], "runtime": {"action": "none", "hadPrior": True}}


@pytest.fixture(scope="module")
def releases(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Release]:
    base = tmp_path_factory.mktemp("journal-symlink-releases")
    return {v: build_release(base, v, new_skill=False) for v in (R1, R2)}


def _installed(tmp_path: Path, releases: dict[str, Release]) -> tuple[Path, Path]:
    project = tmp_path / "consumer"
    project.mkdir()
    ok(init(project, releases[R1]))
    outside = tmp_path / "outside"
    outside.mkdir()
    return project, outside


def _link(project: Path, outside: Path, how: str) -> None:
    if how == "journal-dangling":  # missing target in a missing directory: nothing may be created there
        (project / JOURNAL_REL).symlink_to(outside / "deep" / "active.json")
    elif how == "journal-existing":  # a Journal outside the project: never read, never removed
        (outside / "active.json").write_text(json.dumps(FORGED), encoding="utf-8")
        (project / JOURNAL_REL).symlink_to(outside / "active.json")
    elif how in ("lock", "manifest"):  # the Lock / Ownership manifest moved outside, a symlink left in its place
        rel = ".uxui/lock.json" if how == "lock" else ".uxui/managed-files.json"
        (project / rel).rename(outside / Path(rel).name)
        (project / rel).symlink_to(outside / Path(rel).name)
    elif how == "transactions-dir":
        real = project / TX_REL
        for child in sorted(real.iterdir()):
            child.rename(outside / child.name)
        real.rmdir()
        real.symlink_to(outside, target_is_directory=True)


@pytest.mark.parametrize("how", ["journal-dangling", "journal-existing", "transactions-dir", "lock", "manifest"])
@pytest.mark.parametrize("command", ["update", "repair"])
def test_LC_05_symlinked_journal_path_is_symlink_forbidden_and_nothing_is_written_outside(
        how: str, command: str, tmp_path: Path, releases: dict[str, Release]) -> None:
    project, outside = _installed(tmp_path, releases)
    _link(project, outside, how)
    before_outside = tree_state(outside)

    if command == "update":
        proc = update(project, releases[R2])
    else:
        proc = run_cli("repair", "--project", project, "--apply", "--json")
    if (command, how) == ("repair", "manifest"):
        assert proc.returncode == 0, proc.stdout
    else:
        refused(proc, "SYMLINK_FORBIDDEN")

    assert tree_state(outside) == before_outside
    assert not (outside / "deep").exists()
    assert (project / "vendor/rulebook/MANIFEST.json").is_file() and R2 not in (project / "CLAUDE.md").read_text()
