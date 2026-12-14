"""Story 2.7 (FR-5; AD-7, AD-8, AD-22): Journal `schemaVersion` 2, atomic writes, trust check, Framework zone.

In-process through the barrels; `os.replace` is wrapped to watch every atomic write (temp file renamed over the
target), so the test sees each Journal state and the Lock as they land on disk. Untrusted-Journal cases run the CLI
(`tests.ledger.cli.run_cli`) and are the post-fix tests (`fixTests`) of ledger entry LC-05.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any

import pytest

from tests.conftest import _make_sample_web_repo
from tests.ledger.cli import run_cli
from uxui_cli.frameworkdata import OPEN_JOURNAL_REL, has_open_journal
from uxui_cli.kernel import load_json, write_json
from uxui_cli.lifecycle import (
    JOURNAL_SCHEMA_VERSION,
    JOURNAL_STATES,
    SEEDED_ALLOWLIST,
    framework_zone,
    init_project,
    journal_errors,
    update_project,
)
from tests.frameworkdata.trust import trusting
from tests.fixtures.init_inputs import stack_inputs

LOCK_REL = ".uxui/lock.json"
TX_DIR_REL = ".uxui/transactions"


def _init(tmp_path: Path, rel: dict, hosts: list[str] | None = None) -> Path:
    repo = _make_sample_web_repo(tmp_path)
    init_project(repo, **stack_inputs(repo), hosts=hosts or ["claude"],
                 artifact_zip=Path(rel["r1"]["consumerZip"]), trust_catalog=trusting(Path(rel["r1"]["consumerZip"])), artifact_sha256=rel["r1"]["consumerZipSha256"], apply=True)
    return repo


def _update(repo: Path, rel: dict, **kw: Any) -> dict[str, Any]:
    return update_project(repo, artifact_zip=Path(rel["r2"]["consumerZip"]), trust_catalog=trusting(Path(rel["r2"]["consumerZip"])), artifact_sha256=rel["r2"]["consumerZipSha256"],
                          target_version="4.0.0-alpha.2", apply=True, **kw)


@pytest.fixture
def atomic_writes(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, Any, bool]]:
    """Every `os.replace(tmp, target)`: (target name, parsed JSON of the temp file or None, `.complete` present)."""
    seen: list[tuple[str, Any, bool]] = []
    real = os.replace

    def spy(src: Any, dst: Any, *a: Any, **k: Any) -> None:
        s, d = Path(src), Path(dst)
        doc = None
        if s.is_file() and s.name.endswith(".tmp") and d.suffix == ".json":  # Story 2.8: the ignore file is text
            doc = json.loads(s.read_text(encoding="utf-8"))
        marker = bool(isinstance(doc, dict) and doc.get("txId")
                      and (d.parent / f"pre-{doc['txId']}" / ".complete").is_file())
        seen.append((d.as_posix(), doc, marker))
        real(src, dst, *a, **k)

    monkeypatch.setattr(os, "replace", spy)
    return seen


# --- AC 1: versioned Journal matching the lifecycle schema, the six states in order, created vs replaced --------

def test_story_2_7_journal_passes_the_six_states_in_order_and_matches_its_schema(
    tmp_path: Path, two_releases: dict, atomic_writes: list[tuple[str, Any, bool]]
) -> None:
    repo = _init(tmp_path, two_releases)
    files_before = {p.relative_to(repo).as_posix() for p in repo.rglob("*") if p.is_file()}
    atomic_writes.clear()
    env = _update(repo, two_releases)
    journals = [doc for target, doc, _ in atomic_writes if target.endswith("/" + OPEN_JOURNAL_REL)]
    assert [j["state"] for j in journals] == list(JOURNAL_STATES)
    for j in journals:
        assert j["schemaVersion"] == JOURNAL_SCHEMA_VERSION and journal_errors(j) == [], j
    first = journals[0]
    assert set(first["replacedFiles"]) <= files_before, "a replaced file must have existed before"
    assert not set(first["createdFiles"]) & files_before, "a created file must not have existed before"
    assert {LOCK_REL, ".uxui/managed-files.json"} <= set(first["replacedFiles"])
    assert "design.config.json" not in first["replacedFiles"]  # Story 2.12: `update` never writes the config
    assert first["runtime"] == {"action": "replace", "hadPrior": True}
    assert env["transaction"]["state"] == "COMMITTED"


def test_story_2_7_init_on_a_fresh_repo_lists_created_files(tmp_path: Path, two_releases: dict,
                                                           atomic_writes: list[tuple[str, Any, bool]]) -> None:
    repo = _init(tmp_path, two_releases)
    first = next(doc for target, doc, _ in atomic_writes if target.endswith("/" + OPEN_JOURNAL_REL))
    assert first["replacedFiles"] == [] and first["runtime"] == {"action": "install", "hadPrior": False}
    assert {LOCK_REL, "design.config.json", "CLAUDE.md"} <= set(first["createdFiles"])
    assert "vendor" in first["createdDirectories"]
    assert first["createdHashes"][LOCK_REL] == hashlib.sha256((repo / LOCK_REL).read_bytes()).hexdigest()
    assert first["createdHashes"]["CLAUDE.md"] == hashlib.sha256((repo / "CLAUDE.md").read_bytes()).hexdigest()
    assert set(first["createdHashes"]) == set(first["createdFiles"])


def test_story_2_7_schema_rejects_an_unversioned_or_misshaped_journal() -> None:
    good = {"schemaVersion": 2, "txId": "0123456789ab", "kind": "update", "state": "PREPARED", "startedAt": "t",
            "createdFiles": [], "createdHashes": {}, "replacedFiles": ["CLAUDE.md"], "createdDirectories": [],
            "runtime": {"action": "none", "hadPrior": True}}
    assert journal_errors(good) == []
    for bad in ({**good, "schemaVersion": 3}, {**good, "state": "VENDOR_SWAPPED"}, {**good, "txId": "../x"},
                {**good, "replacedFiles": "CLAUDE.md"}, {**good, "createdFiles": ["../README.md"]},
                {k: v for k, v in good.items() if k != "createdDirectories"},
                {k: v for k, v in good.items() if k != "createdHashes"}, {**good, "createdHashes": {"CLAUDE.md": "x"}}):
        assert journal_errors(bad), bad


# --- AC 1: Journal and Lock go through the kernel atomic write; an interrupted write never truncates ------------

def test_story_2_7_journal_and_lock_are_written_by_temp_file_and_rename(
    tmp_path: Path, two_releases: dict, atomic_writes: list[tuple[str, Any, bool]]
) -> None:
    repo = _init(tmp_path, two_releases)
    atomic_writes.clear()
    _update(repo, two_releases)
    targets = [t for t, _, _ in atomic_writes]
    assert sum(t.endswith("/" + OPEN_JOURNAL_REL) for t in targets) == len(JOURNAL_STATES)
    assert sum(t.endswith("/" + LOCK_REL) for t in targets) == 1


@pytest.mark.parametrize("fail_at", ["write", "fsync", "replace"])
def test_story_2_7_interrupted_atomic_write_leaves_the_old_json_whole(
    fail_at: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    target = tmp_path / ".uxui/transactions/active.json"
    old = {"state": "PREPARED", "txId": "0123456789ab"}
    write_json(target, old)

    class Killed(BaseException):
        pass

    def die(*_a: Any, **_k: Any) -> Any:
        raise Killed(fail_at)

    if fail_at == "write":
        real_open = Path.open

        def half_open(self: Path, *a: Any, **k: Any) -> Any:
            f = real_open(self, *a, **k)
            if self.name.endswith(".tmp"):
                f.write('{"state": "PREIMA')
                f.close()
                raise Killed("write")
            return f

        monkeypatch.setattr(Path, "open", half_open)
    else:
        monkeypatch.setattr(os, fail_at, die)
    with pytest.raises(Killed):
        write_json(target, {"state": "PREIMAGES_SAVED", "txId": "0123456789ab", "pad": "x" * 4096})
    monkeypatch.undo()
    assert load_json(target) == old
    assert [p.name for p in target.parent.iterdir()] == ["active.json"], "temp file left behind"


# --- AC 1: the open Journal exists only until the Transaction commits or is recovered -----------------------

def test_story_2_7_open_journal_is_gone_after_success_and_after_recovery(tmp_path: Path, two_releases: dict) -> None:
    repo = _init(tmp_path, two_releases)
    assert not has_open_journal(repo)
    with pytest.raises(RuntimeError, match="Injected crash"):
        _update(repo, two_releases, inject_crash_stage="FILES_WRITTEN")
    assert has_open_journal(repo) and (repo / OPEN_JOURNAL_REL).is_file()
    env = _update(repo, two_releases)
    assert env["recovery"]["direction"] == "backward" and env["transaction"]["state"] == "COMMITTED"
    assert not has_open_journal(repo)
    assert not any(p.name.startswith(("pre-", "runtime-")) for p in (repo / TX_DIR_REL).iterdir())


# --- AC 2: `.complete` is written atomically before PREIMAGES_SAVED --------------------------------------------

def test_story_2_7_complete_marker_exists_before_the_journal_reaches_preimages_saved(
    tmp_path: Path, two_releases: dict, atomic_writes: list[tuple[str, Any, bool]]
) -> None:
    repo = _init(tmp_path, two_releases)
    atomic_writes.clear()
    _update(repo, two_releases)
    by_state = {doc["state"]: (i, marker) for i, (t, doc, marker) in enumerate(atomic_writes)
                if t.endswith("/" + OPEN_JOURNAL_REL)}
    marker_write = next(i for i, (t, _, _) in enumerate(atomic_writes) if t.endswith("/.complete"))
    assert by_state["PREPARED"][0] < marker_write < by_state["PREIMAGES_SAVED"][0]
    assert by_state["PREIMAGES_SAVED"][1], ".complete missing when the Journal said PREIMAGES_SAVED"


# --- AC 2: the Framework zone is fixed in code (built-in paths, the Host table, the seeded allow-list) ---------

def test_story_2_7_framework_zone_covers_framework_paths_only() -> None:
    zone = framework_zone()
    inside = ["vendor/rulebook/MANIFEST.json", ".uxui/lock.json", ".claude/skills/uxui-a/SKILL.md", "CLAUDE.md",
              "AGENTS.md", "GEMINI.md", ".agents/skills/x/SKILL.md", "design.config.json",
              "governance/exceptions.json", "testing/support-matrix.json", "testing/performance-budget.json"]
    outside = ["README.md", "src/app.ts", "gov/exc.json", ".uxui/transactions/pre-x/CLAUDE.md", "vendor/other.js", "../CLAUDE.md",
               "/CLAUDE.md", "./CLAUDE.md", "docs/CLAUDE.md", ".claude/settings.json", "package.json"]
    assert [p for p in inside if not zone.contains(p)] == []
    assert [p for p in outside if zone.contains(p)] == []
    assert set(SEEDED_ALLOWLIST) <= zone.files and zone.contains(3) is False


# --- AC 2: forged or incomplete Journals are refused, README.md stays (CLI; LC-05 fixTests) -------------------

def _forge(repo: Path, *, created: list[str], replaced: list[str], state: str, fake_preimage: bool,
           marker: bool = True) -> None:
    tx_id = "abcdef012345"
    pre = repo / TX_DIR_REL / f"pre-{tx_id}"
    pre.mkdir(parents=True)
    hashes = {}
    for rel in replaced:
        data = (repo / rel).read_bytes() if not fake_preimage else b"forged\n"
        (pre / rel).parent.mkdir(parents=True, exist_ok=True)
        (pre / rel).write_bytes(data)
        hashes[rel] = hashlib.sha256(data).hexdigest()
    if marker:
        write_json(pre / ".complete", {"txId": tx_id, "preimages": hashes})
    write_json(repo / OPEN_JOURNAL_REL, {
        "schemaVersion": 2, "txId": tx_id, "kind": "update", "state": state, "startedAt": "t",
        "createdFiles": created, "replacedFiles": replaced, "createdDirectories": [],
        "createdHashes": {rel: hashlib.sha256((repo / rel).read_bytes()).hexdigest() for rel in created},
        "runtime": {"action": "none", "hadPrior": True}})


def _tree(repo: Path) -> dict[str, str]:
    return {p.relative_to(repo).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(repo.rglob("*")) if p.is_file() and TX_DIR_REL not in p.relative_to(repo).as_posix()}


@pytest.mark.parametrize("case", ["replaced-readme", "created-readme", "missing-complete", "legacy-readme"])
def test_LC_05_untrusted_journal_is_refused_and_readme_kept(case: str, tmp_path: Path, two_releases: dict) -> None:
    repo = _init(tmp_path, two_releases)
    (repo / "README.md").write_bytes(b"# mine\n")
    if case == "replaced-readme":
        _forge(repo, created=[], replaced=["README.md"], state="FILES_WRITTEN", fake_preimage=True)
    elif case == "created-readme":
        _forge(repo, created=["README.md"], replaced=[], state="RUNTIME_SWAPPED", fake_preimage=False)
    elif case == "missing-complete":
        _forge(repo, created=[], replaced=["CLAUDE.md"], state="PREIMAGES_SAVED", fake_preimage=False, marker=False)
    else:
        write_json(repo / OPEN_JOURNAL_REL, {"txId": "abcdef012345", "state": "PREPARED", "touchedFiles": ["README.md"],
                                             "hadPriorVendor": True, "vendorTouched": False})
    before = _tree(repo)
    r2 = two_releases["r2"]
    proc = run_cli("update", "--project", repo, "--to", "4.0.0-alpha.2", "--artifact", r2["consumerZip"],
                   "--sha256", r2["consumerZipSha256"], "--apply", "--json")
    env = json.loads(proc.stdout)
    assert (proc.returncode, env["status"], env["reasonCode"]) == (4, "ERROR", "UNTRUSTED_JOURNAL"), env
    assert _tree(repo) == before and (repo / "README.md").read_bytes() == b"# mine\n"
    assert has_open_journal(repo), "an untrusted Journal is left for the user to inspect"
