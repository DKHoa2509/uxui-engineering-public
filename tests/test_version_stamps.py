"""Story 1.5 (FR-17, AD-15): version declared once in `kernel`, stamped everywhere by generators."""
from __future__ import annotations

import ast
import fnmatch
import importlib.metadata
import io
import json
import subprocess
import tarfile
import tomllib
from pathlib import Path

import pytest

from tests.generated import CATALOG_REL, ROOT, copy_tracked, files_written_by, is_git_checkout, run_generators
from tests.ledger.cli import run_cli
from tests.ledger.constants import BASELINE_COMMIT, GIT_TIMEOUT_SEC
from tests.version import entries, load_checklist, pep440, scan_files, scan_tree, tree_files
from uxui_cli.kernel import VERSION, Level, ReasonCode, Status, pep440_version

STAMPER = "tools/stamp_version.py"
# AC list of hand-written files the stamp generator owns (tokens/README.md line 1 was `v3 RC`).
AC_STAMPED = {"package.json", "RELEASE.md", "RULEBOOK.md", "tokens/README.md", "governance/rule-baseline.json",
              "tokens/coverage-contract.json", "consumers/enterprise/src/index.html", "consumers/marketing/src/index.html",
              "docs/upgrade.md"}
AC_GENERATED = {"rule-index.json", "tokens/tokens.bundle.json", "skills/*/SKILL.md"}
NEW_VERSION = "4.0.0-alpha.99"
needs_git = pytest.mark.skipif(not is_git_checkout(), reason="needs a git checkout of the Framework")


def _catalog() -> dict:
    return json.loads((ROOT / CATALOG_REL).read_text(encoding="utf-8"))


def test_story_1_5_pyproject_reads_version_statically_from_kernel_literal() -> None:
    cfg = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert "version" not in cfg["project"] and cfg["project"]["dynamic"] == ["version"]
    assert cfg["tool"]["setuptools"]["dynamic"]["version"] == {"attr": "uxui_cli.kernel.version.VERSION"}
    body = ast.parse((ROOT / "uxui_cli/kernel/version.py").read_text(encoding="utf-8")).body
    assert len(body) == 1 and isinstance(body[0], ast.Assign), "version.py holds one assignment only"
    assert [t.id for t in body[0].targets if isinstance(t, ast.Name)] == ["VERSION"]
    assert isinstance(body[0].value, ast.Constant) and body[0].value.value == VERSION


def test_story_1_5_tools_common_declares_no_version_of_its_own() -> None:
    tree = ast.parse((ROOT / "tools/common.py").read_text(encoding="utf-8"))
    assigned = {t.id for n in ast.walk(tree) if isinstance(n, ast.Assign) for t in n.targets if isinstance(t, ast.Name)}
    assert "VERSION" not in assigned
    assert any(isinstance(n, ast.ImportFrom) and n.module == "uxui_cli.kernel" and any(a.name == "VERSION" for a in n.names)
               for n in tree.body)


def test_story_1_5_wheel_metadata_carries_pep440_form() -> None:
    assert pep440_version("4.0.0-alpha.1") == "4.0.0a1" == pep440("4.0.0-alpha.1")
    assert pep440_version("4.0.0-beta.2") == "4.0.0b2" and pep440_version("4.1.0") == "4.1.0"
    assert pep440_version("4.0.0-rc.3") == pep440("4.0.0-rc.3") == "4.0.0rc3"
    # The installed build (pip install -e . in CI) took its version from the kernel literal.
    assert importlib.metadata.version("uxui-engineering") == pep440_version(VERSION)


def test_story_1_5_checklist_lists_ac_files_and_one_generator_per_path() -> None:
    checklist = load_checklist()
    stamped = {e["path"] for e in checklist["stamped"]}
    generated = {e["path"] for e in checklist["generated"]}
    assert stamped == AC_STAMPED and AC_GENERATED <= generated
    assert any(p.startswith("adapters/") and "SKILL.md" not in p for p in generated), "Host adapter manifests"
    every = stamped | generated
    assert "governance/audit-register.md" not in every and "CHANGELOG.md" not in every
    assert not any(p.endswith(".py") for p in every), "generator source code is not in the list"
    files = _catalog()["files"]
    assert {p for p, e in files.items() if e["generator"] == STAMPER} == stamped
    assert all(files[p]["marker"] == "none-stamped" for p in stamped)
    listed = tree_files(ROOT, checklist)
    for entry in checklist["generated"]:
        hits = [rel for rel in listed if fnmatch.fnmatchcase(rel, entry["path"])]
        assert hits, entry["path"]
        assert all(rel in files and files[rel]["generator"] != STAMPER for rel in hits), entry["path"]


def test_story_1_5_rulebook_line_one_still_carries_the_version() -> None:
    assert (ROOT / "RULEBOOK.md").read_text(encoding="utf-8").splitlines()[0].endswith(f"v{VERSION}")


def test_story_1_5_every_listed_file_carries_the_declared_version() -> None:
    assert scan_tree(ROOT, load_checklist(), VERSION) == []


def test_story_1_5_scanner_lists_every_mismatch_as_file_line() -> None:
    checklist = load_checklist()
    files = {e["path"].replace("*", "x"): (f'  "version": "{VERSION}"\n  "adapterVersion": "{VERSION}"\n'
                                                f'  version: "{VERSION}"\n- **Version:** `{VERSION}` v{VERSION}\n')
             for e in entries(checklist)}
    assert scan_files(files, checklist, VERSION) == []
    files["package.json"] = '{\n  "name": "x",\n  "version": "3.0.0-rc.1"\n}\n'
    files["tokens/README.md"] = "# Token contract — v3 RC\n\nv2 history stays.\n"
    files["consumers/marketing/src/index.html"] = f"<p>{VERSION}</p>\n<footer>Rulebook 3.0 RC</footer>\n"
    # A PEP 440 spelling of another version (major 3: never VERSION's).
    files["rule-index.json"] = '{\n  "criteria": "4.1.2",\n  "version": "3.9.0a2"\n}\n'
    got = scan_files(files, checklist, VERSION)
    assert sorted(g.split(": ", 1)[0] for g in got) == sorted([
        "package.json:3", "tokens/README.md:1", "consumers/marketing/src/index.html:2", "rule-index.json:3"])
    del files["RELEASE.md"]
    assert "RELEASE.md: no file matches this stamped entry" in scan_files(files, checklist, VERSION)


@needs_git
@pytest.mark.history_parity
def test_story_1_5_current_checklist_fails_on_baseline_copy(tmp_path: Path) -> None:
    tar = subprocess.run(["git", "-C", str(ROOT), "archive", "--format=tar", BASELINE_COMMIT],
                         capture_output=True, timeout=GIT_TIMEOUT_SEC, check=False)
    assert tar.returncode == 0, "baseline commit missing: CI checkout needs fetch-depth: 0"
    with tarfile.open(fileobj=io.BytesIO(tar.stdout)) as tf:
        tf.extractall(tmp_path, filter="data")
    got = [p.split(": ", 1)[0] for p in scan_tree(tmp_path, load_checklist(), VERSION)]
    assert {"package.json:3", "RULEBOOK.md:1"} <= set(got), got


@needs_git
def test_story_1_5_new_version_reaches_every_listed_file(tmp_path: Path) -> None:
    root = copy_tracked(tmp_path / "fw")
    version_py = root / "uxui_cli/kernel/version.py"
    text = version_py.read_text(encoding="utf-8")
    version_py.write_text(text.replace(f'"{VERSION}"', f'"{NEW_VERSION}"'), encoding="utf-8")
    checklist = load_checklist()
    assert files_written_by(root, [STAMPER]) == {e["path"] for e in checklist["stamped"]}
    run_generators(root, _catalog()["generators"])
    assert scan_tree(root, checklist, NEW_VERSION) == []
    assert NEW_VERSION in (root / "rule-index.json").read_text(encoding="utf-8")


def test_TP_04_story_1_5_release_build_with_other_version_stops_before_writing(tmp_path: Path) -> None:
    rc = ReasonCode.RELEASE_VERSION_MISMATCH
    assert (rc.level, rc.status, rc.exit_code) == (Level.RUN, Status.ERROR, 2)
    assert ReasonCode.VERSION_MISMATCH.exit_code == 4
    out = tmp_path / "out"
    r = run_cli("release", "build", "--version", "9.9.9", "--out", str(out), "--json")
    assert r.returncode == 2, r.stdout + r.stderr
    payload = json.loads(r.stdout)
    assert (payload["status"], payload["reasonCode"]) == ("ERROR", "RELEASE_VERSION_MISMATCH")
    assert not out.exists()


def test_story_1_5_failed_build_removes_staging(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from uxui_cli.release import build_release_bundle

    out = tmp_path / "out"

    def boom(*_args: object, **_kwargs: object) -> str:
        assert (out / "_staging").is_dir(), "fault injected after _staging is built"
        raise OSError("injected failure after staging")

    monkeypatch.setattr("uxui_cli.release.bundle.zip_deterministic", boom)
    with pytest.raises(OSError, match="injected failure"):
        build_release_bundle(ROOT, out, version=VERSION, commit_sha="1234567")
    # Epic 1 review L13: the whole output directory the build created goes, not only `_staging`.
    assert not out.exists()
