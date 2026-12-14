"""Story 1.6b: every Framework data read goes through `frameworkdata`; missing data is `FRAMEWORK_DATA_MISSING`.

Covers FR-19; AD-1, AD-3, AD-4; audit TP-01 (the ledger entry is closed by Story 1.7).
"""
from __future__ import annotations

import json
import shutil
import zipfile
from pathlib import Path

import pytest

from tests.architecture.import_rules import TEMP_EDGES
from tests.conftest import _make_sample_web_repo
from tests.frameworkdata.data_reads import framework_root_uses, repo_framework_root_uses
from tests.generated.workspace import copy_tracked, is_git_checkout
from tests.ledger.cli import install_copy, run_cli
from tests.lifecycle_parity import lifecycle_text
from uxui_cli import frameworkdata as fd
from uxui_cli import release
from uxui_cli.kernel import VERSION, InvalidError, Level, Status, reason
from uxui_cli.lifecycle import init_project
from tests.frameworkdata.trust import trusting
from tests.fixtures.init_inputs import stack_inputs

ROOT = Path(__file__).resolve().parents[1]
# Exit code of a `run` code with status NOT_RUN (PRD §3).
EXIT_NOT_RUN = 3
VENDOR_REL = "vendor/rulebook"

needs_git = pytest.mark.skipif(not is_git_checkout(), reason="needs a git checkout of the Framework")


def _tree_bytes(root: Path) -> dict[str, bytes]:
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()}


# --- AC 1: every data read calls `frameworkdata`; a test fails on a `FRAMEWORK_ROOT` data read --------

def test_story_1_6b_no_module_outside_frameworkdata_uses_framework_root() -> None:
    assert repo_framework_root_uses(ROOT) == []


@pytest.mark.parametrize("snippet", [
    "from uxui_cli.kernel import FRAMEWORK_ROOT\nx = FRAMEWORK_ROOT / 'skills'\n",
    "from .kernel import FRAMEWORK_ROOT as R\nopen(R / 'RULEBOOK.md')\n",
    "import uxui_cli.kernel as k\nk.FRAMEWORK_ROOT.joinpath('rule-index.json').read_text()\n",
    "from .constants import FRAMEWORK_ROOT\n",
])
def test_story_1_6b_framework_root_scan_catches_data_reads(snippet: str) -> None:
    assert framework_root_uses(snippet, "uxui_cli/example.py")


def test_story_1_6b_framework_root_scan_ignores_prose() -> None:
    assert framework_root_uses('"""Mentions FRAMEWORK_ROOT in a docstring."""\n', "uxui_cli/example.py") == []


# --- AC 2: `init` without `--artifact` installs the payload, never calls `release` ------------------

def test_story_1_6b_lifecycle_has_no_temp_edge_to_release() -> None:
    assert not [e for e in TEMP_EDGES if e[0].startswith("uxui_cli/lifecycle") and "release" in e[1]]
    src = lifecycle_text()  # Story 2.1c: every file of the `lifecycle` package
    assert "release_builder" not in src and "populate_distribution" not in src and "uxui_cli.release" not in src


def test_story_1_6b_init_apply_from_payload_equals_runtime_from_consumer_zip(tmp_path: Path) -> None:
    bundle = release.build_release_bundle(fd.framework_source_root(), tmp_path / "rel", version=VERSION)
    from_zip = _make_sample_web_repo(tmp_path / "zip")
    init_project(from_zip, **stack_inputs(from_zip), hosts=["claude"], artifact_zip=Path(bundle["consumerZip"]), trust_catalog=trusting(Path(bundle["consumerZip"])),
                 artifact_sha256=bundle["consumerZipSha256"], apply=True)
    from_payload = _make_sample_web_repo(tmp_path / "payload")
    res = init_project(from_payload, **stack_inputs(from_payload), hosts=["claude"], apply=True)

    zip_tree, payload_tree = _tree_bytes(from_zip / VENDOR_REL), _tree_bytes(from_payload / VENDOR_REL)
    assert payload_tree == zip_tree
    assert _tree_bytes(fd.bundled_runtime_dir()) == payload_tree
    with zipfile.ZipFile(bundle["consumerZip"]) as zf:
        manifest = json.loads(zf.read(f"{Path(bundle['consumerZip']).stem}/MANIFEST.json"))
    assert res["lock"]["manifestSha256"] == json.loads((from_zip / ".uxui/lock.json").read_text())["manifestSha256"]
    assert manifest["version"] == res["runtimeVersion"] == VERSION


def test_story_1_6b_init_without_artifact_refuses_other_version(tmp_path: Path) -> None:
    repo = _make_sample_web_repo(tmp_path)
    # Story 2.10a (FR-4, LC-13): an input error (exit 2), checked before the payload is staged.
    with pytest.raises(InvalidError) as e:
        init_project(repo, **stack_inputs(repo), hosts=["claude"], target_version="9.9.9", apply=False)
    assert e.value.reason_code == "INVALID_INPUT" and "--artifact" in str(e.value)


# --- AC 3: missing or empty `_data/runtime` stops every data command with FRAMEWORK_DATA_MISSING -----

def test_story_1_6b_framework_data_missing_is_a_run_code_not_run_exit_3() -> None:
    rc = reason("FRAMEWORK_DATA_MISSING")
    assert (rc.level, rc.status, rc.exit_code) == (Level.RUN, Status.NOT_RUN, EXIT_NOT_RUN)


@pytest.fixture(scope="module")
def copy_without_payload(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Tracked files only: `_data` holds just its `__init__.py`, as before the generator runs."""
    return copy_tracked(tmp_path_factory.mktemp("no-payload") / "framework")


DATA_COMMANDS = (
    ("verify", "--package"),
    ("init", "--dry-run"),
    ("skills", "list"),
    ("rules",),
    ("context",),
    ("verify",),
)


@needs_git
@pytest.mark.parametrize("state", ["missing", "empty"])
@pytest.mark.parametrize("command", DATA_COMMANDS, ids=lambda c: " ".join(c))
def test_story_1_6b_missing_payload_stops_with_framework_data_missing(
    copy_without_payload: Path, tmp_path: Path, state: str, command: tuple[str, ...]
) -> None:
    runtime = copy_without_payload / fd.DATA_DIR_REL / fd.RUNTIME_DIR_NAME
    if runtime.exists():
        shutil.rmtree(runtime)
    if state == "empty":
        runtime.mkdir()
    project = _make_sample_web_repo(tmp_path)
    if command == ("verify",):
        # Consumer verify needs a config before it resolves the Runtime it runs.
        (project / "design.config.json").write_text(
            json.dumps({"schemaVersion": 2, "platform": "web"}), encoding="utf-8")
    project_args = () if command[1:] == ("--package",) else ("--project", str(project))
    proc = run_cli(*command, *project_args, "--json", code_root=copy_without_payload, cwd=copy_without_payload)
    assert proc.returncode == EXIT_NOT_RUN, proc.stdout + proc.stderr
    env = json.loads(proc.stdout)
    assert env["reasonCode"] == "FRAMEWORK_DATA_MISSING" and env["exitCode"] == EXIT_NOT_RUN
    error = env["error"] if "error" in env else env["result"]["error"]  # Verify gói keeps alpha.1 `result`
    assert fd.REBUILD_COMMAND in error


@pytest.mark.parametrize("state", ["no-skills-dir", "empty-skills-dir"])
def test_story_1_6b_skills_list_without_skills_in_payload_is_framework_data_missing(tmp_path: Path, state: str) -> None:
    # Epic 1 review M12: a payload lacking `skills/` must not list zero Skills with exit 0.
    site = install_copy(tmp_path / "install")
    skills = site / fd.DATA_DIR_REL / fd.RUNTIME_DIR_NAME / "skills"
    shutil.rmtree(skills)
    if state == "empty-skills-dir":
        skills.mkdir()
    project = _make_sample_web_repo(tmp_path)
    proc = run_cli("skills", "list", "--project", str(project), "--json", code_root=site, cwd=tmp_path)
    assert proc.returncode == EXIT_NOT_RUN, proc.stdout + proc.stderr
    env = json.loads(proc.stdout)
    assert env["reasonCode"] == "FRAMEWORK_DATA_MISSING" and "skills" in env["error"], env
