"""Story 6.8 follow-up (FR-5, FR-23; AD-7, AD-8): recovery never deletes or overwrites a user's own export-named file.

The Framework zone admits `tokens export` file names (`tokens.ts`, ...) in any directory, so a forged Journal may list
the user's own `src/tokens.ts`, and the repo-editable Ownership manifest may carry a forged entry with its hash.
Recovery and `repair` delete or put back such a file only when its bytes equal an export rebuilt in memory from a
trusted (Lock-pinned, digest-verified) Runtime; the manifest hash alone proves nothing. Commands run through the CLI.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from tests.ledger.cli import run_cli
from tests.lifecycle_guards.consumer import envelope, ok
from uxui_cli.frameworkdata import bundled_trust_catalog, open_runtime
from uxui_cli.tokens import export_files, token_set_from_runtime

TS_REL = "src/tokens.ts"
USER_TS = b"export const brand = '#ff0000'\n"
PLANTED = b"planted by a forged Journal\n"
JOURNAL_REL = ".uxui/transactions/active.json"
TX_DIR_REL = ".uxui/transactions"
MANIFEST_REL = ".uxui/managed-files.json"
LOCK_REL = ".uxui/lock.json"
TX_ID = "deadbeef0608"


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


@pytest.fixture()
def project(tmp_path: Path) -> Path:
    root = tmp_path / "app"
    root.mkdir()
    ok(run_cli("init", "--project", root, "--agents", "claude", "--apply", "--json"))
    return root


def _forge_manifest_entry(project: Path, data: bytes) -> None:
    path = project / MANIFEST_REL
    manifest = json.loads(path.read_text(encoding="utf-8"))
    manifest["files"][TS_REL] = {"sha256": _sha(data), "owner": "framework", "source": "tokens-export"}
    path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


def _plant_journal(project: Path, listed_as: str, preimage: bytes = PLANTED) -> None:
    """Schema-valid Journal (state `FILES_WRITTEN`) listing `src/tokens.ts` as created or replaced."""
    pre = project / TX_DIR_REL / f"pre-{TX_ID}"
    pre.mkdir(parents=True)
    preimages: dict[str, str] = {}
    if listed_as == "replaced":
        (pre / TS_REL).parent.mkdir(parents=True, exist_ok=True)
        (pre / TS_REL).write_bytes(preimage)
        preimages[TS_REL] = _sha(preimage)
    (pre / ".complete").write_text(json.dumps({"txId": TX_ID, "preimages": preimages}), encoding="utf-8")
    created = {TS_REL: _sha((project / TS_REL).read_bytes())} if listed_as == "created" else {}
    (project / JOURNAL_REL).write_text(json.dumps({
        "schemaVersion": 2, "txId": TX_ID, "kind": "tokens-export", "state": "FILES_WRITTEN",
        "startedAt": "2026-12-13T00:00:00Z", "createdFiles": sorted(created), "createdHashes": created,
        "replacedFiles": sorted(preimages), "createdDirectories": [], "runtime": {"action": "none", "hadPrior": False}}),
        encoding="utf-8")


def _user_file(project: Path, data: bytes = USER_TS) -> None:
    (project / TS_REL).parent.mkdir(parents=True, exist_ok=True)
    (project / TS_REL).write_bytes(data)


def _rebuilt_ts(project: Path) -> bytes:
    rt = open_runtime(project, bundled_trust_catalog())
    return export_files(token_set_from_runtime(rt), "ts", "src")[TS_REL].encode("utf-8")


@pytest.mark.parametrize("listed_as", ["created", "replaced"])
def test_story_6_8_followup_forged_journal_and_manifest_keep_user_tokens_ts(listed_as: str, project: Path) -> None:
    _user_file(project)
    _forge_manifest_entry(project, USER_TS)
    _plant_journal(project, listed_as, preimage=USER_TS + PLANTED)
    proc = run_cli("repair", "--project", project, "--apply", "--json")
    env = envelope(proc)
    assert (project / TS_REL).read_bytes() == USER_TS, env
    assert proc.returncode == 0, env
    assert TS_REL in env["recovery"]["kept"], env["recovery"]
    assert TS_REL not in env["recovery"]["removed"] + env["recovery"]["restored"], env["recovery"]


def test_story_6_8_followup_created_export_with_rebuilt_bytes_is_removed(project: Path) -> None:
    """Positive control: bytes equal to the export rebuilt from the Lock-pinned Runtime prove the Framework wrote them."""
    _user_file(project, _rebuilt_ts(project))
    _plant_journal(project, "created")
    env = ok(run_cli("repair", "--project", project, "--apply", "--json"))
    assert not (project / TS_REL).exists(), env
    assert TS_REL in env["recovery"]["removed"], env["recovery"]


def test_story_6_8_followup_forged_preimage_never_overwrites_a_rebuilt_export(project: Path) -> None:
    """The file on disk is a rebuilt export, but the planted preimage is not: nothing is written."""
    rebuilt = _rebuilt_ts(project)
    _user_file(project, rebuilt)
    _plant_journal(project, "replaced", preimage=USER_TS)
    _forge_manifest_entry(project, USER_TS)
    env = ok(run_cli("repair", "--project", project, "--apply", "--json"))
    assert (project / TS_REL).read_bytes() == rebuilt, env
    assert TS_REL in env["recovery"]["kept"], env["recovery"]


def test_story_6_8_followup_repair_rebuild_keeps_forged_manifest_entry(project: Path) -> None:
    """Damaged Journal: `repair` rebuilds from a preimage set whose Lock preimage equals the Lock. A file the newer
    manifest records and the preimage manifest does not is removed only on proof; a forged entry is not proof."""
    old_manifest = (project / MANIFEST_REL).read_bytes()
    _user_file(project)
    _forge_manifest_entry(project, USER_TS)
    pre = project / TX_DIR_REL / f"pre-{TX_ID}"
    for rel, data in ((LOCK_REL, (project / LOCK_REL).read_bytes()), (MANIFEST_REL, old_manifest)):
        (pre / rel).parent.mkdir(parents=True, exist_ok=True)
        (pre / rel).write_bytes(data)
    (project / JOURNAL_REL).write_bytes(b'{"schemaVersion": 2, "txId": "dead')  # damaged: content ignored
    proc = run_cli("repair", "--project", project, "--apply", "--json")
    env = envelope(proc)
    assert (project / TS_REL).read_bytes() == USER_TS, env
    assert TS_REL in env["repair"]["kept"] and TS_REL not in env["repair"]["removed"], env
