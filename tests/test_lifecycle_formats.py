"""Story 2.3: Lock `schemaVersion` 2 (JSON Schema, AD-20 Pin) and Ownership manifest `schemaVersion` 2
(JSON Schema, `source` per managed file, `seeded` paths, Framework-created `directories`).

Covers FR-5, FR-8; AD-8, AD-20, AD-22.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path, PurePosixPath

import pytest

from tests.conftest import _make_sample_web_repo
from uxui_cli import frameworkdata as fd
from uxui_cli.kernel import UxuiError, sha256_bytes
from uxui_cli.lifecycle import (
    ALPHA1_SEEDED_PATHS,
    SEEDED,
    SOURCE_RUNTIME,
    UNMANAGED,
    classify,
    init_project,
    managed_manifest_errors,
    seeded_paths,
    update_project,
)
from tests.frameworkdata.trust import trusting
from tests.fixtures.init_inputs import stack_inputs
from uxui_cli.context import seed_config

LOCK_REL = ".uxui/lock.json"
MANIFEST_REL = ".uxui/managed-files.json"
SHA_A, SHA_B, SHA_M = "a" * 64, "b" * 64, "c" * 64
SEEDED_FILES = ["design.config.json", "governance/exceptions.json", "testing/performance-budget.json",
                "testing/support-matrix.json"]


def _lock(commit: str) -> dict:
    return fd.build_init_lock("4.0.0-alpha.1", hosts=["claude"], asset_name="a.zip", asset_sha256=SHA_A,
                              manifest_sha256=SHA_M, runtime_digest=SHA_B, commit_sha=commit)


def _zip(rel: dict, key: str) -> tuple[Path, str, str]:
    r = rel[key]
    return Path(r["consumerZip"]), r["consumerZipSha256"], r["version"]


def _read(repo: Path, rel: str) -> dict:
    return json.loads((repo / rel).read_text(encoding="utf-8"))


# --- AC 1: Lock schema and Pin ---------------------------------------------------------------------

def test_story_2_3_lock_has_schema_version_and_json_schema() -> None:
    lock = _lock("1234567")
    assert lock["schemaVersion"] == fd.LOCK_SCHEMA_VERSION == 2 and fd.lock_pin(lock) == SHA_B
    assert fd.lock_errors(lock) == []
    assert fd.lock_schema()["properties"]["schemaVersion"] == {"const": 2}
    assert fd.lock_errors({**lock, "runtimeDigest": "nope"}) and fd.lock_errors({k: v for k, v in lock.items() if k != "runtimeDigest"})
    with pytest.raises(UxuiError):
        fd.write_lock(Path("/nonexistent-uxui/lock.json"), {**lock, "extra": 1})


def test_story_2_3_legacy_lock_pin_is_manifest_sha256() -> None:
    legacy = {k: v for k, v in _lock("1234567").items() if k != "runtimeDigest"} | {"schemaVersion": 1}
    assert fd.is_legacy_lock(legacy) and fd.lock_pin(legacy) == SHA_M
    up = fd.upgrade_lock(legacy, SHA_B)
    assert fd.lock_errors(up) == [] and up["runtimeDigest"] == SHA_B and up["manifestSha256"] == SHA_M
    assert fd.legacy_pin_holds(legacy, SHA_M) and not fd.legacy_pin_holds(legacy, SHA_A) and not fd.legacy_pin_holds(legacy, None)


def test_story_2_3_pin_is_the_ad20_runtime_digest_of_the_installed_tree(tmp_path: Path, two_releases: dict) -> None:
    repo = _make_sample_web_repo(tmp_path)
    z1, s1, _ = _zip(two_releases, "r1")
    init_project(repo, hosts=["claude"], **stack_inputs(repo), artifact_zip=z1, trust_catalog=trusting(z1), artifact_sha256=s1, apply=True)
    lock = _read(repo, LOCK_REL)
    vendor = repo / "vendor/rulebook"
    descriptor = json.loads((vendor / fd.DESCRIPTOR_NAME).read_text(encoding="utf-8"))
    expected = fd.runtime_digest(fd.artifact_manifest_from_legacy(descriptor))
    assert lock["runtimeDigest"] == expected == fd.tree_digest(vendor, version=descriptor["version"])
    assert fd.lock_errors(lock) == [] and fd.verify_locked_runtime(vendor, lock) == (True, None)


def test_story_2_3_same_version_installed_twice_gives_the_same_pin(tmp_path: Path, two_releases: dict) -> None:
    z1, s1, _ = _zip(two_releases, "r1")
    pins = []
    for side in ("first", "second"):
        repo = _make_sample_web_repo(tmp_path / side)
        init_project(repo, hosts=["claude"], **stack_inputs(repo), artifact_zip=z1, trust_catalog=trusting(z1), artifact_sha256=s1, apply=True)
        pins.append(_read(repo, LOCK_REL)["runtimeDigest"])
    assert pins[0] == pins[1]
    # Time and commit never enter the Pin.
    assert _lock("1111111")["runtimeDigest"] == _lock("2222222")["runtimeDigest"]


def test_story_2_3_tampered_runtime_fails_the_v2_pin(tmp_path: Path, two_releases: dict) -> None:
    repo = _make_sample_web_repo(tmp_path)
    z1, s1, _ = _zip(two_releases, "r1")
    init_project(repo, hosts=["claude"], **stack_inputs(repo), artifact_zip=z1, trust_catalog=trusting(z1), artifact_sha256=s1, apply=True)
    vendor = repo / "vendor/rulebook"
    ok, err = fd.verify_locked_runtime(vendor, {**_read(repo, LOCK_REL), "runtimeDigest": SHA_A})
    assert not ok and "Runtime digest mismatch" in (err or "")
    target = vendor / "RULEBOOK.md"
    target.write_bytes(target.read_bytes() + b"\ntampered\n")
    assert fd.verify_locked_runtime(vendor, _read(repo, LOCK_REL))[0] is False


# --- AC 2: Ownership manifest -----------------------------------------------------------------------

def test_story_2_3_init_writes_manifest_v2_with_source_seeded_and_directories(tmp_path: Path, two_releases: dict) -> None:
    repo = _make_sample_web_repo(tmp_path)
    shutil.rmtree(repo / "src")  # `init` creates the source root itself
    z1, s1, _ = _zip(two_releases, "r1")
    stack = {"hasUi": True, "suggestedProfile": "saas-erp-crm"}
    init_project(repo, hosts=["claude"], detected_stack=stack, config_seed=seed_config(stack),
                 profile="saas-erp-crm", artifact_zip=z1, trust_catalog=trusting(z1), artifact_sha256=s1, apply=True)
    m = _read(repo, MANIFEST_REL)
    assert managed_manifest_errors(m) == [] and m["schemaVersion"] == 2
    assert m["files"] and all(meta["source"] == SOURCE_RUNTIME for meta in m["files"].values())
    assert m["seeded"] == SEEDED_FILES  # paths only, no hash
    for rel in SEEDED_FILES:
        assert (repo / rel).is_file()
    skill_dirs = {PurePosixPath(rel).parent.as_posix() for rel in m["files"]}  # manifest paths are POSIX
    assert {".claude", ".claude/skills", ".uxui", "governance", "testing", "vendor", "vendor/rulebook", "src"} <= set(m["directories"])
    assert skill_dirs <= set(m["directories"])
    for d in m["directories"]:
        assert (repo / d).is_dir(), d


def test_story_2_3_existing_directories_are_not_recorded_as_framework_created(tmp_path: Path, two_releases: dict) -> None:
    repo = _make_sample_web_repo(tmp_path)
    (repo / ".claude").mkdir()
    (repo / "testing").mkdir()
    z1, s1, _ = _zip(two_releases, "r1")
    init_project(repo, hosts=["claude"], **stack_inputs(repo), artifact_zip=z1, trust_catalog=trusting(z1), artifact_sha256=s1, apply=True)
    dirs = set(_read(repo, MANIFEST_REL)["directories"])
    assert ".claude" not in dirs and "testing" not in dirs and "src" not in dirs
    assert ".claude/skills" in dirs and "governance" in dirs


def test_story_2_3_update_keeps_seeded_and_directories(tmp_path: Path, two_releases: dict) -> None:
    repo = _make_sample_web_repo(tmp_path)
    z1, s1, _ = _zip(two_releases, "r1")
    z2, s2, v2 = _zip(two_releases, "r2")
    init_project(repo, hosts=["claude"], **stack_inputs(repo), artifact_zip=z1, trust_catalog=trusting(z1), artifact_sha256=s1, apply=True)
    before = _read(repo, MANIFEST_REL)
    update_project(repo, artifact_zip=z2, trust_catalog=trusting(z2), artifact_sha256=s2, target_version=v2, apply=True)
    after = _read(repo, MANIFEST_REL)
    assert managed_manifest_errors(after) == [] and after["seeded"] == before["seeded"]
    assert set(before["directories"]) <= set(after["directories"])
    assert fd.lock_errors(_read(repo, LOCK_REL)) == []


def test_story_2_3_classify_takes_seeded_from_the_manifest() -> None:
    v2 = {"schemaVersion": 2, "files": {}, "seeded": ["custom/budget.json"]}
    legacy = {"schemaVersion": 1, "files": {}}
    assert seeded_paths(v2) == ("custom/budget.json",)
    assert seeded_paths(legacy) == ALPHA1_SEEDED_PATHS
    sha = sha256_bytes(b"{}")
    assert classify("custom/budget.json", sha, v2, seeded_paths(v2)) == SEEDED
    assert classify("design.config.json", sha, v2, seeded_paths(v2)) == UNMANAGED
    assert classify("design.config.json", sha, legacy, seeded_paths(legacy)) == SEEDED


def test_story_2_3_manifest_schema_rejects_hashed_seeded_and_missing_source() -> None:
    good = {"schemaVersion": 2, "adapterMode": "project", "files": {"a/SKILL.md": {"sha256": SHA_A, "owner": "framework", "source": "runtime"}},
            "managedBlocks": {}, "seeded": ["design.config.json"], "directories": ["a"]}
    assert managed_manifest_errors(good) == []
    assert managed_manifest_errors({**good, "seeded": [{"path": "design.config.json", "sha256": SHA_A}]})
    assert managed_manifest_errors({**good, "files": {"a/SKILL.md": {"sha256": SHA_A, "owner": "framework"}}})
    assert managed_manifest_errors({**good, "directories": ["../outside"]})


@pytest.mark.parametrize("shipped, owned", [
    ("schemas/lock.schema.json", "uxui_cli/frameworkdata/lock.schema.json"),
    ("schemas/managed-files.schema.json", "uxui_cli/lifecycle/managed-files.schema.json"),
])
def test_story_2_3_runtime_schema_copy_equals_the_owning_package_schema(shipped: str, owned: str) -> None:
    """AD-22: one JSON Schema per file. The Runtime ships a byte copy of the owning package's schema."""
    root = Path(__file__).resolve().parents[1]
    assert (root / shipped).read_bytes() == (root / owned).read_bytes()
