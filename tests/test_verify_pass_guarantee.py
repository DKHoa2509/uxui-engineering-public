"""`PASS` / `certifiesFullRepo` only when every File UI was checked and nothing was self-declared (AD-5, owner rule).

Review fixes of Epic 2-4 (feat/r1 @ 9d853c3): C-1 (a live exception register entry that matches no Issue is still the
gap `EXCEPTIONS_ACTIVE`) and H-3 (File UI with a suffix no Source adapter reads, File UI outside `sourceRoots`, a
`--config` other than the root `design.config.json`, `platform: no-ui` with File UI). Each case runs the staged
Reference consumer `enterprise` in process through `uxui_cli.main`, at a git root with an approved config and a Lock,
so `--release` could certify the whole repo.
"""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest

from tests.exception_fixtures import live_expires  # Story 6.9: at most 365 days ahead
from tests.regression import build_fixtures
from uxui_cli.frameworkdata import build_init_lock, installed_runtime_digest, lock_file, manifest_sha256, write_lock
from uxui_cli.main import main

ROOT = Path(__file__).resolve().parents[1]
# A live entry of the alpha.1 register on a file of `sourceRoots` whose declaration does not exist: no Issue matches it.
UNMATCHED_ENTRY = {"id": "EX-UNUSED", "ruleId": "FND-001", "file": "src/app.css", "property": "padding", "value": "13px",
                   "reason": "Fixture", "owner": "A", "reviewer": "B", "expires": live_expires(), "mitigation": "Fixture"}
RAW_COLOR_CSS = ".x { color: #ff0000; }\n"
CLEAN_CSS = ".x { margin: 0; }\n"  # Story 6.9b: an excluded file without a raw value (the sweep reads every file)
RAW_COLOR_HTML = '<!doctype html><html lang="en"><head><title>x</title></head><body style="color:#ff0000"></body></html>\n'


@pytest.fixture(scope="module")
def enterprise(tmp_path_factory: pytest.TempPathFactory) -> Path:
    _dist, fixtures = build_fixtures(ROOT, tmp_path_factory.mktemp("pass-guarantee"))
    return fixtures / "enterprise"


def _config(repo: Path) -> dict[str, Any]:
    cfg: dict[str, Any] = json.loads((repo / "design.config.json").read_text(encoding="utf-8"))
    return cfg


def _edit_config(repo: Path, name: str = "design.config.json", **changes: Any) -> None:
    (repo / name).write_text(json.dumps({**_config(repo), **changes}, indent=2) + "\n", encoding="utf-8")


def _release_repo(enterprise: Path, dest: Path) -> Path:
    """A copy of `enterprise` that `verify --release` certifies: git root, approved config, Lock of its Runtime."""
    repo = Path(shutil.copytree(enterprise, dest))
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True, capture_output=True)
    _edit_config(repo, status="approved")
    vendor = repo / "vendor" / "rulebook"
    version = json.loads((vendor / "MANIFEST.json").read_text(encoding="utf-8"))["version"]
    write_lock(lock_file(repo), build_init_lock(version, hosts=[], asset_name="verify-fixture", asset_sha256=None,
                                                manifest_sha256=manifest_sha256(vendor),
                                                runtime_digest=installed_runtime_digest(vendor)))
    return repo


def _verify(capsys: pytest.CaptureFixture[str], repo: Path, *argv: str) -> tuple[int, dict[str, Any]]:
    code = main(["verify", "--project", str(repo), *argv, "--json"])
    env: dict[str, Any] = json.loads(capsys.readouterr().out)
    assert env["exitCode"] == code
    return code, env


def test_baseline_repo_still_certifies(enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, env = _verify(capsys, _release_repo(enterprise, tmp_path / "clean"), "--release")
    assert (code, env["status"], env["conformanceGaps"], env["certifiesFullRepo"]) == (0, "PASS", [], True), env


# --- C-1: a live register entry that matches no Issue ------------------------------------------------------------


@pytest.mark.parametrize("release", [False, True])
def test_c1_unmatched_live_exception_is_exceptions_active(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], release: bool) -> None:
    repo = _release_repo(enterprise, tmp_path / "unmatched")
    (repo / _config(repo)["exceptionRegisterRef"]).write_text(json.dumps([UNMATCHED_ENTRY]) + "\n", encoding="utf-8")
    code, env = _verify(capsys, repo, *(["--release"] if release else []))
    assert env["acceptedRisks"] == [] and env["issues"] == []
    assert (env["status"], env["reasonCode"]) == ("NO_NEW_ISSUES", "EXCEPTIONS_ACTIVE"), env
    assert env["conformanceGaps"] == [{"code": "EXCEPTIONS_ACTIVE", "count": 1, "detail": "EX-UNUSED"}]
    assert code == 0 and env["certifiesFullRepo"] is False  # Rule EXC-003: sole gap EXCEPTIONS_ACTIVE exits 0


# --- H-3 (a): File UI with a suffix of the Framework list that no Source adapter reads -----------------------------


@pytest.mark.parametrize("name", ["card.astro", "doc.mdx", "theme.pcss", "theme.postcss", "theme.stylus"])
def test_h3a_ui_suffix_without_adapter_is_unsupported(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], name: str) -> None:
    repo = _release_repo(enterprise, tmp_path / "suffix")
    (repo / "src" / name).write_text(RAW_COLOR_HTML, encoding="utf-8")
    code, env = _verify(capsys, repo, "--release")
    # Story 6.9b: `raw-literal-sweep` reads the markup of `.astro`/`.mdx` (FAIL), never makes them checked File UI
    assert env["status"] in ("PARTIAL", "NOT_RUN", "FAIL") and code != 0 and env["certifiesFullRepo"] is False, env
    assert [u["file"] for u in env["unsupportedFiles"]] == [f"src/{name}"]
    assert env["unsupportedFiles"][0]["status"] == "UNSUPPORTED"


@pytest.mark.parametrize("name", ["page.htm", "Page.HTM"])
def test_story_6_2_htm_is_read_by_the_html_source_adapter(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], name: str) -> None:
    # Story 6.2 (AD-9): the suffix table gives `.htm` to the HTML Source adapter (was UNSUPPORTED in R1, review H-3).
    repo = _release_repo(enterprise, tmp_path / "htm")
    (repo / "src" / name).write_text(RAW_COLOR_HTML, encoding="utf-8")
    code, env = _verify(capsys, repo, "--release")
    assert (code, env["status"], env["unsupportedFiles"]) == (1, "FAIL", []), env
    assert f"src/{name}" in env["filesByAdapter"]["html"] and any(i["file"] == f"src/{name}" for i in env["issues"])


def test_h3a_standalone_svg_stays_an_asset(enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _release_repo(enterprise, tmp_path / "svg")
    (repo / "src" / "icon.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" fill="#ff0000"/>\n', encoding="utf-8")
    (repo / "assets").mkdir()
    (repo / "assets" / "logo.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg"/>\n', encoding="utf-8")
    code, env = _verify(capsys, repo, "--release")
    assert (code, env["status"], env["certifiesFullRepo"]) == (0, "PASS", True), env


# --- H-3 (b): File UI outside every `sourceRoots` ---------------------------------------------------------------


@pytest.mark.parametrize(("rel", "detail"), [("legacy/raw.css", "outside-source-roots"),
                                             ("pages/index.html", "outside-source-roots"),
                                             ("vendor/theme.css", "generated-root")])
def test_h3b_ui_file_outside_source_roots_is_scope_excluded(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], rel: str, detail: str) -> None:
    repo = _release_repo(enterprise, tmp_path / "outside")
    (repo / rel).parent.mkdir(parents=True, exist_ok=True)
    (repo / rel).write_text(RAW_COLOR_CSS, encoding="utf-8")
    code, env = _verify(capsys, repo, "--release")
    if rel.endswith(".css"):  # Story 6.9b: the sweep reads the raw colour wherever it is, the gap stays
        assert env["status"] == "FAIL" and [i["file"] for i in env["issues"]] == [rel], env
        assert env["conformanceGaps"] == [{"code": "SCOPE_EXCLUDED", "count": 1, "detail": detail}]
        (repo / rel).write_text(CLEAN_CSS, encoding="utf-8")
        code, env = _verify(capsys, repo, "--release")
    assert (env["status"], env["reasonCode"]) == ("NO_NEW_ISSUES", "SCOPE_EXCLUDED"), env
    assert env["conformanceGaps"] == [{"code": "SCOPE_EXCLUDED", "count": 1, "detail": detail}]
    assert code == 1 and env["certifiesFullRepo"] is False
    assert _verify(capsys, repo)[0] == 0  # without --release NO_NEW_ISSUES exits 0


def test_h3b_files_ignored_by_gitignore_are_not_file_ui(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _release_repo(enterprise, tmp_path / "ignored")
    (repo / ".gitignore").write_text("node_modules/\n", encoding="utf-8")
    (repo / "node_modules" / "lib").mkdir(parents=True)
    (repo / "node_modules" / "lib" / "lib.css").write_text(RAW_COLOR_CSS, encoding="utf-8")
    code, env = _verify(capsys, repo, "--release")
    assert (code, env["status"], env["certifiesFullRepo"]) == (0, "PASS", True), env


def test_h3b_runtime_dir_counts_without_a_lock(enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _release_repo(enterprise, tmp_path / "no-lock")
    lock_file(repo).unlink()
    code, env = _verify(capsys, repo)
    # Story 6.9b: without a trusted Lock the Runtime directory is swept (its token values are raw literals)
    assert env["status"] == "FAIL" and all(i["file"].startswith("vendor/rulebook/") for i in env["issues"]), env
    assert env["conformanceGaps"] == [{"code": "SCOPE_EXCLUDED", "detail": "runtime-dir-without-lock",
                                       "count": len(list((repo / "vendor" / "rulebook").rglob("*.css")))}]


# --- H-3 (c): a `--config` other than `<project root>/design.config.json` --------------------------------------


@pytest.mark.parametrize("narrow", [False, True])
def test_h3c_other_config_file_is_external_config(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], narrow: bool) -> None:
    repo = _release_repo(enterprise, tmp_path / "lax")
    (repo / "legacy").mkdir()
    (repo / "legacy" / "raw.css").write_text(RAW_COLOR_CSS, encoding="utf-8")
    _edit_config(repo, "lax.json")
    if narrow:  # the root config sees the file and fails; the in-repo `lax.json` leaves it out
        _edit_config(repo, sourceRoots=["src", "legacy"])
        assert _verify(capsys, repo, "--release")[1]["status"] == "FAIL"
    code, env = _verify(capsys, repo, "--release", "--config", "lax.json")
    assert env["status"] == "FAIL", env  # Story 6.9b: a config leaving `legacy/` out does not hide its raw colour
    (repo / "legacy" / "raw.css").write_text(CLEAN_CSS, encoding="utf-8")
    code, env = _verify(capsys, repo, "--release", "--config", "lax.json")
    assert env["status"] == "NO_NEW_ISSUES" and env["reasonCode"] == "EXTERNAL_CONFIG", env
    # Story 5.7: `detail` is the resolved path of the config used.
    assert {"code": "EXTERNAL_CONFIG", "count": 1, "detail": str((repo / "lax.json").resolve())} in env["conformanceGaps"]
    assert code == 1 and env["certifiesFullRepo"] is False


def test_h3c_root_config_named_explicitly_is_not_external(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _release_repo(enterprise, tmp_path / "explicit")
    code, env = _verify(capsys, repo, "--release", "--config", "./design.config.json")
    assert (code, env["status"], env["certifiesFullRepo"]) == (0, "PASS", True), env


# --- H-3 (d): `platform: no-ui` with File UI ------------------------------------------------------------------


NO_UI = {"platform": "no-ui", "profiles": [], "sourceRoots": [], "adapters": [],
         "accessibility": {"target": "not-applicable", "scope": ["no-ui-backend-only"]}}


@pytest.mark.parametrize("release", [False, True])
def test_h3d_no_ui_with_file_ui_is_config_invalid(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], release: bool) -> None:
    repo = _release_repo(enterprise, tmp_path / "no-ui")
    _edit_config(repo, **NO_UI)
    code, env = _verify(capsys, repo, *(["--release"] if release else []))
    assert (code, env["status"], env["reasonCode"]) == (2, "ERROR", "CONFIG_INVALID"), env


def test_h3d_no_ui_without_file_ui_is_na(enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _release_repo(enterprise, tmp_path / "backend")
    _edit_config(repo, **NO_UI)
    for f in sorted((repo / "src").iterdir()):
        f.unlink()
    (repo / "src" / "server.py").write_text("print('ok')\n", encoding="utf-8")
    code, env = _verify(capsys, repo)
    assert (code, env["status"]) == (0, "N/A"), env
