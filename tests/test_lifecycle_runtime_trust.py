"""Story 2.10b (FR-4, AD-4): the planner of `init`, `install`, `update` checks the Runtime it is about to install.

A Runtime not in the Trust catalog and not the CLI's own payload stops the command (exit 4, `UNTRUSTED_RUNTIME`,
nothing written); `--allow-untrusted-runtime` installs it and the Lock records the override. The CLI runs through
`tests.ledger.cli.run_cli` with its own catalog (`trust_artifacts=False`) or the catalog extended with the test's
artifacts. Then the release path: a Runtime installed from release X is `catalog` level for the CLI of release X+1
(`two_releases`, whose fixture adds each version to the catalog before its release commit).
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

from tests.generated.workspace import git
from tests.ledger.cli import run_cli
from tests.lifecycle_guards.consumer import HOSTS, Release, build_release, ok, refused, tree_state
from tests.ledger.fake_release import zip_runtime
from uxui_cli.frameworkdata import LOCK_TRUST_FIELD, LOCK_TRUST_OVERRIDDEN, TRUST_CATALOG

ALLOW = "--allow-untrusted-runtime"


def _project(tmp_path: Path, name: str) -> Path:
    project = tmp_path / name
    project.mkdir()
    (project / "index.html").write_text("<!doctype html><title>x</title>\n", encoding="utf-8", newline="\n")
    return project


def _install(project: Path, rel: Release, *extra: str, trust: bool) -> subprocess.CompletedProcess[str]:
    return run_cli("install", "--project", project, "--version", rel.version, "--agents", HOSTS, "--artifact",
                   rel.zip_path, "--sha256", rel.sha256, "--apply", "--json", *extra, trust_artifacts=trust)


def _init(project: Path, rel: Release, *extra: str, trust: bool) -> subprocess.CompletedProcess[str]:
    return run_cli("init", "--project", project, "--agents", HOSTS, "--artifact", rel.zip_path, "--sha256", rel.sha256,
                   "--apply", "--json", *extra, trust_artifacts=trust)


def _update(project: Path, rel: Release, *extra: str, trust: bool, apply: bool = True) -> subprocess.CompletedProcess[str]:
    return run_cli("update", "--project", project, "--to", rel.version, "--artifact", rel.zip_path, "--sha256",
                   rel.sha256, "--apply" if apply else "--dry-run", "--json", *extra, trust_artifacts=trust)


def _lock(project: Path) -> dict:
    return json.loads((project / ".uxui/lock.json").read_text(encoding="utf-8"))


def test_story_2_10b_init_and_install_refuse_an_untrusted_runtime_and_write_nothing(tmp_path: Path) -> None:
    rel = build_release(tmp_path / "rel", "4.0.0-alpha.1", new_skill=False)
    for name, run in (("init", _init), ("install", _install)):
        project = _project(tmp_path, name)
        before = tree_state(project)
        env = refused(run(project, rel, trust=False), "UNTRUSTED_RUNTIME")
        assert ALLOW in env["error"]
        assert tree_state(project) == before, name


def test_story_2_10b_allow_untrusted_runtime_installs_and_the_lock_records_it(tmp_path: Path) -> None:
    rel = build_release(tmp_path / "rel", "4.0.0-alpha.1", new_skill=False)
    for name, run in (("init", _init), ("install", _install)):
        project = _project(tmp_path, name)
        env = ok(run(project, rel, ALLOW, trust=False))
        assert env["lock"][LOCK_TRUST_FIELD] == LOCK_TRUST_OVERRIDDEN
        assert _lock(project)[LOCK_TRUST_FIELD] == LOCK_TRUST_OVERRIDDEN
    trusted = _project(tmp_path, "trusted")
    ok(_install(trusted, rel, trust=True))
    assert LOCK_TRUST_FIELD not in _lock(trusted)


def test_story_2_10b_update_refuses_an_untrusted_runtime_unless_allowed(tmp_path: Path) -> None:
    r1 = build_release(tmp_path / "r1", "4.0.0-alpha.1", new_skill=False)
    r2 = build_release(tmp_path / "r2", "4.0.0-alpha.2", new_skill=False)
    project = _project(tmp_path, "p")
    ok(_install(project, r1, trust=True))
    before = tree_state(project)
    for apply in (False, True):
        refused(_update(project, r2, trust=False, apply=apply), "UNTRUSTED_RUNTIME")
        assert tree_state(project) == before
    env = ok(_update(project, r2, ALLOW, trust=False))
    assert env["newLock"][LOCK_TRUST_FIELD] == LOCK_TRUST_OVERRIDDEN == _lock(project)[LOCK_TRUST_FIELD]
    # A later update to a trusted Runtime drops the override.
    r3 = build_release(tmp_path / "r3", "4.0.0-alpha.3", new_skill=False)
    ok(_update(project, r3, trust=True))
    assert LOCK_TRUST_FIELD not in _lock(project)


def _with_extra_member(rel: Release, member: str, dest: Path) -> Release:
    """`rel`'s ZIP plus one file the descriptor does not list (same descriptor, so the same claimed digest)."""
    dest.mkdir(parents=True)
    zip_path = dest / rel.zip_path.name
    shutil.copyfile(rel.zip_path, zip_path)
    with zipfile.ZipFile(zip_path, "a") as zf:
        top = zf.namelist()[0].split("/")[0]
        zf.writestr(f"{top}/{member}", b"not in the release\n")
    return Release(rel.version, zip_path, hashlib.sha256(zip_path.read_bytes()).hexdigest())


# Story 2.11 (LC-12): the package check has no skip list any more, so an unlisted file under an ignored directory is
# refused at extraction like any other (before Story 2.11 the trust check caught it: `UNTRUSTED_RUNTIME`).
@pytest.mark.parametrize(("member", "code"), [("__pycache__/x.cpython-313.pyc", "MANIFEST_MISMATCH"),
                                              ("rules/unlisted.md", "MANIFEST_MISMATCH")])
def test_story_2_10b_extra_file_beside_a_trusted_descriptor_is_refused_and_nothing_installed(
    tmp_path: Path, member: str, code: str
) -> None:
    """Trust binds to the staged bytes: the catalog vouches for the descriptor's digest (the runner trusts it via
    `zip_runtime`), but a file the descriptor does not list changes the tree, so the Runtime is untrusted."""
    rel = _with_extra_member(build_release(tmp_path / "rel", "4.0.0-alpha.1", new_skill=False), member, tmp_path / "bad")
    assert zip_runtime(rel.zip_path)[1] == zip_runtime(build_release(tmp_path / "ok", rel.version, new_skill=False).zip_path)[1]
    project = _project(tmp_path, "p")
    before = tree_state(project)
    refused(_install(project, rel, trust=True), code)
    assert tree_state(project) == before
    ok(_install(project, build_release(tmp_path / "r1", rel.version, new_skill=False), trust=True))
    before = tree_state(project)
    r2 = _with_extra_member(build_release(tmp_path / "rel2", "4.0.0-alpha.2", new_skill=False), member, tmp_path / "bad2")
    refused(_update(project, r2, trust=True), code)
    assert tree_state(project) == before


def test_story_2_10b_bundled_payload_init_is_trusted_as_local_dev(tmp_path: Path) -> None:
    project = _project(tmp_path, "p")
    proc = run_cli("init", "--project", project, "--agents", HOSTS, "--apply", "--json", trust_artifacts=False)
    assert LOCK_TRUST_FIELD not in ok(proc)["lock"]


def test_story_2_10b_runtime_of_release_x_is_catalog_level_in_the_cli_of_release_x_plus_1(
    tmp_path: Path, two_releases: dict
) -> None:
    x, x1 = two_releases["r3"], two_releases["r5"]  # r3: a version the fixture adds to the catalog (conftest)
    clone = Path(x1["frameworkClone"])
    assert git(clone, "rev-parse", "HEAD").stdout.strip() == x1["frameworkCommit"]  # the clone is the X+1 release commit
    project = _project(tmp_path, "p")
    ok(run_cli("install", "--project", project, "--version", x["version"], "--agents", HOSTS, "--artifact",
               x["consumerZip"], "--sha256", x["consumerZipSha256"], "--apply", "--json"))
    digest = _lock(project)["runtimeDigest"]
    # The trust function of X+1's CLI, with X+1's own catalog and, as its payload digest, X+1's consumer Runtime.
    payload = zip_runtime(Path(x1["consumerZip"]))[1]
    code = ("import sys, uxui_cli\nfrom uxui_cli.frameworkdata import bundled_trust_catalog, runtime_trust\n"
            "print(uxui_cli.__file__)\n"
            "print(runtime_trust(sys.argv[1], bundled_trust_catalog(), payload_digest=sys.argv[2]))\n")
    proc = subprocess.run([sys.executable, "-c", code, digest, payload], cwd=str(tmp_path), capture_output=True,
                          encoding="utf-8", env={"PYTHONPATH": str(clone), "PATH": "/usr/bin:/bin"}, timeout=60)
    assert proc.returncode == 0, proc.stderr
    module, level = proc.stdout.split()
    assert Path(module).resolve().is_relative_to(clone.resolve())
    assert level == TRUST_CATALOG
