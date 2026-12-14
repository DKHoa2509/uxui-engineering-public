"""Story 1.6a: one generator in `release` builds the Runtime for the consumer ZIP and for `uxui_cli/_data`.

Covers FR-19; AD-3, AD-15, AD-20; audit TP-01 (the ledger entry is closed by Story 1.7).
"""
from __future__ import annotations

import json
import zipfile
from pathlib import Path

import pytest

from tests.generated.workspace import copy_tracked, git, is_git_checkout, run_python
from tests.ledger.cli import run_cli
from tests.regression.suites import run_tool
from uxui_cli import frameworkdata as fd
from uxui_cli import release
from uxui_cli.kernel import VERSION

ROOT = Path(__file__).resolve().parents[1]
GENERATOR = "tools/build_runtime_payload.py"
PARITY_TOOL = "tools/check_runtime_payload.py"
WORKFLOW = ROOT / ".github/workflows/verify.yml"
# Exit codes of tools/check_runtime_payload.py and `uxui verify --package` FAIL.
PARITY_EQUAL, VERIFY_FAIL = 0, 1

needs_git = pytest.mark.skipif(not is_git_checkout(), reason="needs a git checkout of the Framework")


def _copy_with_payload(tmp_path: Path) -> Path:
    """Tracked files of this checkout plus a payload built by the copy's own generator."""
    copy = copy_tracked(tmp_path / "framework")
    r = run_python(copy, GENERATOR)
    assert r.returncode == 0, r.stdout + r.stderr
    return copy


# --- AC 1: the generator builds `_data/runtime` and its Artifact manifest -----------------------

def test_story_1_6a_generator_builds_runtime_tree_and_artifact_manifest(tmp_path: Path) -> None:
    data = tmp_path / "data"
    data.mkdir()
    out = release.build_runtime_payload(ROOT, version=VERSION, data_dir=data)
    runtime = data / fd.RUNTIME_DIR_NAME
    manifest = fd.load_artifact_manifest((data / fd.ARTIFACT_MANIFEST_NAME).read_text(encoding="utf-8"))
    fd.check_runtime_tree(runtime, manifest)
    assert out["runtimeDigest"] == fd.runtime_digest(manifest) == fd.tree_digest(runtime, version=VERSION)
    assert (runtime / "MANIFEST.json").is_file() and (runtime / "RULEBOOK.md").is_file()
    # The consumer tree of the release bundle is the same generator's output.
    assert out["runtimeDigest"] == release.generated_runtime_digest(ROOT, version=VERSION)
    # A rebuild replaces the tree and leaves no staging directory behind.
    again = release.build_runtime_payload(ROOT, version=VERSION, data_dir=data)
    assert again["runtimeDigest"] == out["runtimeDigest"]
    assert sorted(p.name for p in data.iterdir()) == sorted([fd.RUNTIME_DIR_NAME, fd.ARTIFACT_MANIFEST_NAME])


def test_story_1_6a_bundled_payload_matches_generator_output() -> None:
    assert fd.bundled_runtime_digest() == release.generated_runtime_digest(ROOT, version=VERSION)
    assert fd.check_bundled_payload()["version"] == VERSION


@needs_git
def test_story_1_6a_gitignore_keeps_only_data_init_tracked() -> None:
    assert git(ROOT, "ls-files", "uxui_cli/_data").stdout.split() == ["uxui_cli/_data/__init__.py"]
    ignored = git(ROOT, "check-ignore", "--no-index", "uxui_cli/_data/runtime/README.md",
                  "uxui_cli/_data/artifact-manifest.json", check=False).stdout.split()
    assert ignored == ["uxui_cli/_data/runtime/README.md", "uxui_cli/_data/artifact-manifest.json"]
    kept = git(ROOT, "check-ignore", "--no-index", "uxui_cli/_data/__init__.py", check=False)
    assert kept.returncode == 1, kept.stdout


def test_story_1_6a_source_distribution_leaves_out_built_payload(tmp_path: Path) -> None:
    tree = release.populate_distribution(ROOT, tmp_path / "source", kind="source", version=VERSION)
    assert (tree / "uxui_cli/_data/__init__.py").is_file()
    assert not (tree / "uxui_cli/_data/runtime").exists()
    assert not (tree / "uxui_cli/_data/artifact-manifest.json").exists()


def test_story_1_6a_release_tool_consumer_tree_is_the_runtime_tree(tmp_path: Path) -> None:
    r = run_tool(ROOT, "tools/release.py", "--out", str(tmp_path / "dist"))
    assert r.returncode == 0, r.stdout + r.stderr
    assert fd.tree_digest(tmp_path / "dist" / "consumer", version=VERSION) == fd.bundled_runtime_digest()


# --- AC 4: Verify gói fails when `_data/runtime` was edited after the build ---------------------

@needs_git
def test_story_1_6a_verify_package_fails_when_data_runtime_byte_edited(tmp_path: Path) -> None:
    copy = _copy_with_payload(tmp_path)
    ok = run_cli("verify", "--package", "--json", code_root=copy, cwd=copy)
    assert ok.returncode == 0, ok.stdout + ok.stderr
    target = copy / fd.DATA_DIR_REL / fd.RUNTIME_DIR_NAME / "RULEBOOK.md"
    data = bytearray(target.read_bytes())
    data[0] ^= 0x01  # one byte
    target.write_bytes(bytes(data))

    proc = run_cli("verify", "--package", "--json", code_root=copy, cwd=copy)
    assert proc.returncode == VERIFY_FAIL, proc.stdout + proc.stderr
    env = json.loads(proc.stdout)
    assert env["status"] == "FAIL" and env["exitCode"] == VERIFY_FAIL
    error = env["result"]["error"]
    assert "generator output digest" in error and "_data digest" in error
    gen, dat = error.split("generator output digest ")[1].split(" != _data digest ")
    dat = dat.split(";")[0]
    assert len(gen) == len(dat) == 64 and gen != dat


# --- AC 5: CI compares the extracted consumer ZIP with `_data/runtime` --------------------------

@needs_git
def test_story_1_6a_parity_tool_equal_digests_on_clean_tree(tmp_path: Path) -> None:
    copy = _copy_with_payload(tmp_path)
    r = run_python(copy, PARITY_TOOL)
    assert r.returncode == PARITY_EQUAL, r.stdout + r.stderr
    digests = json.loads(r.stdout[: r.stdout.rindex("}") + 1])
    assert digests["zipDigest"] == digests["dataDigest"]


@needs_git
def test_story_1_6a_parity_tool_fails_when_zip_and_data_differ(tmp_path: Path) -> None:
    copy = _copy_with_payload(tmp_path)
    readme = copy / "README.md"  # a consumer file: the ZIP built now differs from the payload built before
    readme.write_text(readme.read_text(encoding="utf-8") + "\nedit\n", encoding="utf-8")
    r = run_python(copy, PARITY_TOOL)
    assert r.returncode == 1, r.stdout + r.stderr
    assert "FAIL" in r.stderr


def test_story_1_6a_parity_digest_of_extracted_zip_uses_frameworkdata(tmp_path: Path) -> None:
    bundle = release.build_release_bundle(ROOT, tmp_path / "rel", version=VERSION)
    con_zip = Path(bundle["consumerZip"])
    with zipfile.ZipFile(con_zip) as zf:
        zf.extractall(tmp_path / "x")
    assert fd.tree_digest(tmp_path / "x" / con_zip.stem, version=VERSION) == fd.bundled_runtime_digest()


def test_story_1_6a_ci_builds_payload_before_tests_and_checks_parity() -> None:
    text = WORKFLOW.read_text(encoding="utf-8")
    job = text.split("\n  verify:\n", 1)[1].split("\n  browser-and-negative:\n", 1)[0]
    build = job.index(f"python {GENERATOR}")
    assert build < job.index(f"python {PARITY_TOOL}") < job.index("uxui verify --package --json")
    assert build < job.index("python -m pytest")
    release_yml = (ROOT / ".github/workflows/release.yml").read_text(encoding="utf-8")
    assert release_yml.index(f"python {GENERATOR}") < release_yml.index("uxui verify --package --json")
