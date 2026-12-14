"""Story 2.7 security follow-up (AD-7, AD-8; LC-05): what recovery trusts besides the Journal schema.

- The Framework zone never comes from the repo-editable config: a `*Ref` key pointing at a customer file does not let
  a forged Journal reach it.
- A file listed as created is deleted only while it still holds the bytes the Transaction wrote (`createdHashes`).
- A preimage reached through a symlink (file or directory) is refused, for `schemaVersion` 2 and alpha.1 Journals.
"""
from __future__ import annotations

import hashlib
import os
from pathlib import Path

import pytest

from tests.conftest import _make_sample_web_repo
from uxui_cli.frameworkdata import OPEN_JOURNAL_REL, has_open_journal
from uxui_cli.kernel import UxuiError, load_json, write_json
from uxui_cli.lifecycle import init_project, recover_incomplete_transaction
from tests.frameworkdata.trust import trusting
from tests.fixtures.init_inputs import stack_inputs

TX_DIR_REL = ".uxui/transactions"
TX_ID = "abcdef012345"
CUSTOMER = b"# customer readme\n"
SECRET = b"secret outside the repo\n"


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _init(tmp_path: Path, rel: dict) -> Path:
    repo = _make_sample_web_repo(tmp_path)
    (repo / "README.md").write_bytes(CUSTOMER)
    init_project(repo, **stack_inputs(repo), hosts=["claude"], artifact_zip=Path(rel["r1"]["consumerZip"]), trust_catalog=trusting(Path(rel["r1"]["consumerZip"])),
                 artifact_sha256=rel["r1"]["consumerZipSha256"], apply=True)
    return repo


def _journal(created: dict[str, str], replaced: list[str], state: str = "FILES_WRITTEN") -> dict[str, object]:
    return {"schemaVersion": 2, "txId": TX_ID, "kind": "update", "state": state, "startedAt": "t",
            "createdFiles": sorted(created), "createdHashes": created, "replacedFiles": replaced,
            "createdDirectories": [], "runtime": {"action": "none", "hadPrior": True}}


def _symlink(link: Path, target: Path) -> None:
    link.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.symlink(target, link, target_is_directory=target.is_dir())
    except (OSError, NotImplementedError) as e:
        pytest.skip(f"symlinks unavailable here: {e}")


def _refused(repo: Path) -> UxuiError:
    with pytest.raises(UxuiError) as caught:
        recover_incomplete_transaction(repo)
    assert caught.value.reason_code == "UNTRUSTED_JOURNAL", caught.value
    assert has_open_journal(repo), "an untrusted Journal is left for the user to inspect"
    return caught.value


@pytest.mark.parametrize("listed_as", ["created", "replaced"])
def test_story_2_7_config_ref_to_a_customer_file_does_not_widen_the_zone(
    listed_as: str, tmp_path: Path, two_releases: dict
) -> None:
    repo = _init(tmp_path, two_releases)
    cfg = load_json(repo / "design.config.json")
    write_json(repo / "design.config.json", {**cfg, "exceptionRegisterRef": "README.md"})
    if listed_as == "created":  # the hash matches, so only the zone can refuse it
        write_json(repo / OPEN_JOURNAL_REL, _journal({"README.md": _sha(CUSTOMER)}, []))
    else:
        pre = repo / TX_DIR_REL / f"pre-{TX_ID}"
        pre.mkdir(parents=True)
        (pre / "README.md").write_bytes(b"attacker bytes\n")
        write_json(pre / ".complete", {"txId": TX_ID, "preimages": {"README.md": _sha(b"attacker bytes\n")}})
        write_json(repo / OPEN_JOURNAL_REL, _journal({}, ["README.md"]))
    err = _refused(repo)
    assert err.paths == ["README.md"]
    assert (repo / "README.md").read_bytes() == CUSTOMER


@pytest.mark.parametrize("listed_as", ["created", "replaced"])
def test_story_2_7_manifest_seeded_entry_does_not_widen_the_zone(
    listed_as: str, tmp_path: Path, two_releases: dict
) -> None:
    repo = _init(tmp_path, two_releases)
    app = repo / "src/app.tsx"
    app.write_bytes(b"export const App = 1;\n")
    manifest = load_json(repo / ".uxui/managed-files.json")
    write_json(repo / ".uxui/managed-files.json", {**manifest, "seeded": [*manifest["seeded"], "src/app.tsx"]})
    if listed_as == "created":
        write_json(repo / OPEN_JOURNAL_REL, _journal({"src/app.tsx": _sha(app.read_bytes())}, []))
    else:
        pre = repo / TX_DIR_REL / f"pre-{TX_ID}" / "src"
        pre.mkdir(parents=True)
        (pre / "app.tsx").write_bytes(b"attacker\n")
        write_json(pre.parent / ".complete", {"txId": TX_ID, "preimages": {"src/app.tsx": _sha(b"attacker\n")}})
        write_json(repo / OPEN_JOURNAL_REL, _journal({}, ["src/app.tsx"]))
    assert _refused(repo).paths == ["src/app.tsx"]
    assert app.read_bytes() == b"export const App = 1;\n"


def test_story_2_7_init_drafts_a_ref_outside_the_defaults_only_after_the_commit(tmp_path: Path, two_releases: dict) -> None:
    """Story 5.6 (FR-55, TR-19) replaced «never drafted»: a repo-declared path is drafted after the commit, never by
    the Transaction, so no Journal lists it and recovery cannot delete or overwrite it (AD-7 zone unchanged)."""
    cfg = load_json(_init(tmp_path / "a", two_releases) / "design.config.json")
    repo = _make_sample_web_repo(tmp_path / "b")
    write_json(repo / "design.config.json", {**cfg, "exceptionRegisterRef": "docs/exceptions.json"})
    zip_path = Path(two_releases["r1"]["consumerZip"])
    args = {"hosts": None, "artifact_zip": zip_path, "trust_catalog": trusting(zip_path),  # Story 2.12: config holds Hosts
            "artifact_sha256": two_releases["r1"]["consumerZipSha256"], "apply": True}
    with pytest.raises(RuntimeError, match="Injected crash"):
        init_project(repo, **stack_inputs(repo), **args, inject_crash_stage="FILES_WRITTEN")
    journal = load_json(repo / OPEN_JOURNAL_REL)
    assert "docs/exceptions.json" not in journal["createdFiles"] + journal["replacedFiles"]
    assert not (repo / "docs/exceptions.json").exists(), "a repo-declared draft was written inside the Transaction"
    env = init_project(repo, **stack_inputs(repo), **args)  # recovers the crash, then commits and drafts
    assert env["seededDrafts"]["created"] == ["docs/exceptions.json"]
    assert "docs/exceptions.json" in load_json(repo / ".uxui/managed-files.json")["seeded"]
    assert (repo / "testing/support-matrix.json").is_file(), "drafts at default paths are still written"


def test_story_2_7_created_file_changed_after_the_crash_is_kept(tmp_path: Path, two_releases: dict) -> None:
    repo = _make_sample_web_repo(tmp_path)
    with pytest.raises(RuntimeError, match="Injected crash"):
        init_project(repo, **stack_inputs(repo), hosts=["claude"],
                     artifact_zip=Path(two_releases["r1"]["consumerZip"]), trust_catalog=trusting(Path(two_releases["r1"]["consumerZip"])),
                     artifact_sha256=two_releases["r1"]["consumerZipSha256"], apply=True,
                     inject_crash_stage="FILES_WRITTEN")
    assert "CLAUDE.md" in load_json(repo / OPEN_JOURNAL_REL)["createdFiles"]
    mine = b"# my own notes, written after the crash\n"
    (repo / "CLAUDE.md").write_bytes(mine)
    # The catalog `init` was given (it trusts r1), passed to recovery as the console entry point does (AD-4).
    report = recover_incomplete_transaction(repo, digests=trusting(Path(two_releases["r1"]["consumerZip"])).digests)
    assert report is not None and report["direction"] == "backward"
    assert "CLAUDE.md" in report["kept"] and "CLAUDE.md" not in report["removed"]
    assert (repo / "CLAUDE.md").read_bytes() == mine
    skills = [rel for rel in report["removed"] if rel.startswith(".claude/skills/")]
    assert skills and not any((repo / rel).exists() for rel in skills), "an unchanged created file is still removed"
    assert not has_open_journal(repo)


@pytest.mark.parametrize("journal_format", ["v2", "alpha1"])
@pytest.mark.parametrize("link", ["file", "directory"])
def test_story_2_7_symlinked_preimage_is_refused(journal_format: str, link: str, tmp_path: Path,
                                                 two_releases: dict) -> None:
    repo = _init(tmp_path / "p", two_releases)
    claude_md = repo / "CLAUDE.md"
    before = claude_md.read_bytes()
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "CLAUDE.md").write_bytes(SECRET)
    pre = repo / TX_DIR_REL / f"pre-{TX_ID}"
    if link == "file":
        _symlink(pre / "CLAUDE.md", outside / "CLAUDE.md")
    else:
        _symlink(pre, outside)
    if journal_format == "v2":
        write_json(outside / ".complete", {"txId": TX_ID, "preimages": {"CLAUDE.md": _sha(SECRET)}})
        if link == "file":
            write_json(pre / ".complete", {"txId": TX_ID, "preimages": {"CLAUDE.md": _sha(SECRET)}})
        write_json(repo / OPEN_JOURNAL_REL, _journal({}, ["CLAUDE.md"]))
    else:
        write_json(repo / OPEN_JOURNAL_REL, {"txId": TX_ID, "state": "FILES_WRITTEN", "touchedFiles": ["CLAUDE.md"],
                                             "hadPriorVendor": True, "vendorTouched": False})
    _refused(repo)
    assert claude_md.read_bytes() == before and SECRET not in claude_md.read_bytes()
