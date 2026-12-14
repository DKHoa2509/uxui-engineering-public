"""Story 2.7 guard on alpha.1 Journals (no `schemaVersion`; AD-7, AD-8; Story 2.8 owns repair).

An alpha.1 Journal lacks the `schemaVersion` 2 safeguards, so recovery trusts it less: a path outside the fixed
Framework zone is refused (`UNTRUSTED_JOURNAL`, nothing touched); `PREPARED` restores only the Runtime alpha.1 may
have moved; a listed file without a preimage is deleted only when its bytes equal the hash the Framework recorded in
the Ownership manifest, otherwise it is kept and reported.
"""
from __future__ import annotations

import hashlib
import shutil
from pathlib import Path

import pytest

from tests.conftest import _make_sample_web_repo
from uxui_cli.frameworkdata import OPEN_JOURNAL_REL, has_open_journal
from uxui_cli.kernel import UxuiError, load_json, write_json
from uxui_cli.lifecycle import init_project, recover_incomplete_transaction
from tests.frameworkdata.trust import trusting
from tests.fixtures.init_inputs import stack_inputs

TX_DIR_REL = ".uxui/transactions"
TX_ID = "0123456789ab"
VENDOR_REL = "vendor/rulebook"


def _init(tmp_path: Path, rel: dict) -> Path:
    repo = _make_sample_web_repo(tmp_path)
    init_project(repo, **stack_inputs(repo), hosts=["claude"], artifact_zip=Path(rel["r1"]["consumerZip"]), trust_catalog=trusting(Path(rel["r1"]["consumerZip"])),
                 artifact_sha256=rel["r1"]["consumerZipSha256"], apply=True)
    return repo


def _legacy(repo: Path, state: str, touched: list[str]) -> None:
    write_json(repo / OPEN_JOURNAL_REL, {"txId": TX_ID, "kind": "update", "state": state, "startedAt": "t",
                                         "touchedFiles": touched, "hadPriorVendor": True, "vendorTouched": True})


def _runtime_digest(repo: Path) -> str:
    h = hashlib.sha256()
    for p in sorted((repo / VENDOR_REL).rglob("*")):
        if p.is_file():
            h.update(p.relative_to(repo).as_posix().encode() + p.read_bytes())
    return h.hexdigest()


def test_story_2_7_legacy_journal_listing_a_customer_file_is_refused(tmp_path: Path, two_releases: dict) -> None:
    repo = _init(tmp_path, two_releases)
    app = repo / "src/app.ts"
    app.write_bytes(b"export {};\n")
    _legacy(repo, "VENDOR_SWAPPED", ["src/app.ts"])
    with pytest.raises(UxuiError) as caught:
        recover_incomplete_transaction(repo)
    assert caught.value.reason_code == "UNTRUSTED_JOURNAL" and caught.value.paths == ["src/app.ts"]
    assert app.read_bytes() == b"export {};\n" and has_open_journal(repo)


def test_story_2_7_legacy_prepared_journal_restores_only_the_runtime(tmp_path: Path, two_releases: dict) -> None:
    repo = _init(tmp_path, two_releases)
    runtime = _runtime_digest(repo)
    claude_md = repo / "CLAUDE.md"
    current = claude_md.read_bytes()
    pre = repo / TX_DIR_REL / f"pre-{TX_ID}"
    pre.mkdir(parents=True)
    (pre / "CLAUDE.md").write_bytes(b"older bytes\n")
    shutil.move(str(repo / VENDOR_REL), str(repo / TX_DIR_REL / f"vendor-pre-{TX_ID}"))  # alpha.1 moved it, then died
    _legacy(repo, "PREPARED", ["CLAUDE.md"])
    report = recover_incomplete_transaction(repo)
    assert report is not None and report["restored"] == [VENDOR_REL] and report["removed"] == []
    assert claude_md.read_bytes() == current, "alpha.1 wrote no file before VENDOR_SWAPPED: nothing to restore"
    assert _runtime_digest(repo) == runtime and not has_open_journal(repo)


def test_story_2_7_legacy_file_without_preimage_is_deleted_only_when_the_framework_wrote_it(
    tmp_path: Path, two_releases: dict
) -> None:
    repo = _init(tmp_path, two_releases)
    files = load_json(repo / ".uxui/managed-files.json")["files"]
    skill = next(rel for rel in sorted(files) if rel.startswith(".claude/skills/"))
    agents = repo / "AGENTS.md"  # in the zone, never recorded for this repo (Host claude only)
    agents.write_bytes(b"# my agents notes\n")
    _legacy(repo, "VENDOR_SWAPPED", [skill, "AGENTS.md"])
    (repo / TX_DIR_REL / f"pre-{TX_ID}").mkdir(parents=True)
    report = recover_incomplete_transaction(repo)
    assert report is not None and report["removed"] == [skill] and report["kept"] == ["AGENTS.md"]
    assert not (repo / skill).exists() and agents.read_bytes() == b"# my agents notes\n"


def test_story_2_7_legacy_symlinked_runtime_backup_is_refused(tmp_path: Path, two_releases: dict) -> None:
    repo = _init(tmp_path / "p", two_releases)
    outside = tmp_path / "outside"
    outside.mkdir()
    try:
        (repo / TX_DIR_REL).mkdir(parents=True, exist_ok=True)
        (repo / TX_DIR_REL / f"vendor-pre-{TX_ID}").symlink_to(outside, target_is_directory=True)
    except (OSError, NotImplementedError) as e:
        pytest.skip(f"symlinks unavailable here: {e}")
    runtime = _runtime_digest(repo)
    _legacy(repo, "VENDOR_SWAPPED", [])
    with pytest.raises(UxuiError) as caught:
        recover_incomplete_transaction(repo)
    assert caught.value.reason_code == "UNTRUSTED_JOURNAL"
    assert _runtime_digest(repo) == runtime and outside.is_dir()
