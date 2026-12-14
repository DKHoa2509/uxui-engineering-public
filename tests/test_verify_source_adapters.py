"""Story 6.2 (FR-21; AD-5, AD-9, AD-10): each File UI goes to a Source adapter by suffix; unsupported files are listed.

Each case runs a copy of the staged Reference consumer `enterprise` in process through `uxui_cli.main`, at a git root
with an approved config and a Lock (`tests/app_scope_repos.py`), so a `--release` run could certify the whole repo.
"""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

import pytest

from tests.app_scope_repos import (RAW_COLOR_CSS, WEB, app_scope_repo, enterprise_fixture, read_config, release_repo,
                                   verify, write_config)
from uxui_cli.config import SOURCE_ADAPTER_SUFFIXES, UI_FILE_SUFFIXES, svg_asset_count
from uxui_cli.frameworkdata import TrustCatalog, bundled_trust_catalog, installed_runtime_digest
from uxui_cli.main import main

UNSUPPORTED = "UNSUPPORTED_SOURCE_FILE"
# 100 File UI in all: the consumer's `src/app.css` and `src/index.html`, 97 clean CSS files and one `.vue` file.
CLEAN_CSS_COUNT = 97
VUE_TEXT = "<template><p>Page</p></template>\n"
SVG_RED = '<svg xmlns="http://www.w3.org/2000/svg" fill="#f00"/>\n'  # Story 6.2 AC: an asset, never swept
TSX_TEXT = "export const Button = () => <button type=\"button\">OK</button>;\n"


@pytest.fixture(scope="module")
def enterprise(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return enterprise_fixture(tmp_path_factory)


def _write(repo: Path, rel: str, text: str) -> None:
    (repo / rel).parent.mkdir(parents=True, exist_ok=True)
    (repo / rel).write_text(text, encoding="utf-8")


def _unsupported(env: dict[str, object]) -> list[str]:
    files = env["unsupportedFiles"]
    assert isinstance(files, list)
    return [u["file"] for u in files]


def test_story_6_2_vue_next_to_failing_css_is_fail_with_the_vue_file_listed(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = release_repo(enterprise, tmp_path / "r")
    _write(repo, "src/Page.vue", VUE_TEXT)
    _write(repo, "src/bad.css", RAW_COLOR_CSS)
    code, env = verify(capsys, repo, "--scope", "full")
    assert (code, env["status"]) == (1, "FAIL"), env
    assert {(i["ruleId"], i["file"]) for i in env["issues"]} == {("FND-001", "src/bad.css")}
    assert env["unsupportedFiles"] == [{"file": "src/Page.vue", "status": "UNSUPPORTED", "reasonCode": UNSUPPORTED}]
    assert sorted(env["filesByAdapter"]["css"]) == ["src/app.css", "src/bad.css"]  # files checked per Source adapter
    assert env["appScopes"]["default"]["unsupportedFiles"] == ["src/Page.vue"]


def test_story_6_2_one_unsupported_file_in_100_is_partial_no_ratio_threshold(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = release_repo(enterprise, tmp_path / "r")
    for i in range(CLEAN_CSS_COUNT):
        _write(repo, f"src/parts/p{i:02d}.css", f".p{i} {{ }}\n")
    _write(repo, "src/Page.vue", VUE_TEXT)
    code, env = verify(capsys, repo)
    assert len(env["checkedFiles"]) - 1 + len(env["unsupportedFiles"]) == CLEAN_CSS_COUNT + 3  # minus `src/app.js`
    assert (code, env["status"], env["reasonCode"], _unsupported(env)) == (0, "PARTIAL", UNSUPPORTED, ["src/Page.vue"])
    code, env = verify(capsys, repo, "--release")
    assert (code, env["status"], env["reasonCode"], env["certifiesFullRepo"]) == (3, "PARTIAL", UNSUPPORTED, False)


@pytest.mark.parametrize("verify_cfg", [{"unsupportedRatioMax": 0.5}, {"anyUnknownKey": True}])
def test_story_6_2_unsupported_ratio_key_is_config_invalid(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], verify_cfg: dict[str, object]) -> None:
    repo = app_scope_repo(enterprise, tmp_path / "r", legacy=False)
    write_config(repo, {**read_config(repo), "verify": verify_cfg})
    code, env = verify(capsys, repo)
    assert (code, env["status"], env["reasonCode"]) == (2, "ERROR", "CONFIG_INVALID"), env


@pytest.mark.parametrize("name", ["Button.tsx", "Button.TSX"])
def test_story_6_2_dropping_jsx_from_the_app_scope_makes_its_tsx_unsupported(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], name: str) -> None:
    repo = app_scope_repo(enterprise, tmp_path / "r", legacy=False)
    _write(repo, f"src/{name}", TSX_TEXT)
    cfg = read_config(repo)
    web = next(s for s in cfg["scopes"] if s["name"] == WEB)
    web["adapters"] = ["css-html", "jsx"]
    write_config(repo, cfg)
    _code, env = verify(capsys, repo)
    assert f"src/{name}" in env["filesByAdapter"]["jsx"] and _unsupported(env) == [], env
    web["adapters"] = ["css-html"]
    write_config(repo, cfg)
    code, env = verify(capsys, repo)
    assert (code, env["status"], env["reasonCode"], _unsupported(env)) == (0, "PARTIAL", UNSUPPORTED, [f"src/{name}"])
    assert env["appScopes"][WEB]["unsupportedFiles"] == [f"src/{name}"]


def test_story_6_2_every_framework_ui_suffix_is_read_or_unsupported_in_any_case(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = app_scope_repo(enterprise, tmp_path / "r", legacy=False)
    cfg = read_config(repo)
    for scope in cfg["scopes"]:
        scope["adapters"] = list(SOURCE_ADAPTER_SUFFIXES)  # every Source adapter of the table enabled
    write_config(repo, cfg)
    read = {s for suffixes in SOURCE_ADAPTER_SUFFIXES.values() for s in suffixes}
    written: dict[str, bool] = {}
    for i, suffix in enumerate(sorted(UI_FILE_SUFFIXES)):  # the defaults module's list, never copied by hand
        for rel in (f"src/kinds/k{i}{suffix}", f"src/kinds/U{i}{suffix.upper()}"):
            _write(repo, rel, "")
            written[rel] = suffix in read
    # Not File UI, never unsupported; Story 6.4: read for its class strings where the JSX adapter is enabled.
    _write(repo, "src/kinds/plain.ts", "export const one = 1;\n")
    _code, env = verify(capsys, repo)
    unsupported = set(_unsupported(env))
    for rel, has_adapter in written.items():
        assert (rel in env["checkedFiles"], rel in unsupported) == (has_adapter, not has_adapter), (rel, env)
    # Story 6.10a: no class-merge function name in it, so the class-string step is skipped (pre-filter), still counted.
    assert "src/kinds/plain.ts" not in unsupported and (env["tsFilesScanned"], env["tsFilesPrefiltered"]) == (0, 1)


def test_story_6_2_astro_and_mdx_next_to_clean_css_are_partial(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = release_repo(enterprise, tmp_path / "r")
    _write(repo, "src/card.astro", "---\n---\n<div />\n")
    _write(repo, "src/doc.mdx", "# Doc\n")
    code, env = verify(capsys, repo, "--release")
    assert (code, env["status"], sorted(_unsupported(env))) == (3, "PARTIAL", ["src/card.astro", "src/doc.mdx"])


def test_story_6_2_ts_file_is_not_in_the_file_ui_denominator(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = release_repo(enterprise, tmp_path / "r")
    _code, before = verify(capsys, repo)
    _write(repo, "src/test.ts", "export {};\n")
    code, env = verify(capsys, repo, "--release")
    assert (code, env["status"], env["unsupportedFiles"]) == (0, "PASS", []), env
    assert env["checkedFiles"] == before["checkedFiles"] and env["uncoveredUiFileCount"] == 0


def test_story_6_2_exclude_globs_covering_every_file_is_not_run_no_supported_files(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = app_scope_repo(enterprise, tmp_path / "r", legacy=False)
    write_config(repo, {**read_config(repo), "excludeGlobs": ["**/*"]})
    code, env = verify(capsys, repo)
    assert (code, env["status"], env["reasonCode"]) == (3, "NOT_RUN", "NO_SUPPORTED_FILES"), env
    assert env["status"] != "PASS" and env["excludedFileCount"] == env["uncoveredUiFileCount"] > 0


def test_story_6_2_excluded_file_count_per_app_scope_and_at_the_root(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = app_scope_repo(enterprise, tmp_path / "r", legacy=False)
    write_config(repo, {**read_config(repo), "excludeGlobs": ["src/skip/**"]})
    _write(repo, "src/skip/a.css", RAW_COLOR_CSS)
    # Framework default glob, imported by no product file: not File UI, not read, counted, no gap (import graph wired).
    _write(repo, "admin/Button.test.css", RAW_COLOR_CSS)
    code, env = verify(capsys, repo)
    assert env["excludedFileCount"] == 2 and env["status"] != "PASS", env
    assert "admin/Button.test.css" not in env["checkedFiles"]
    assert {n: a["excludedFileCount"] for n, a in env["appScopes"].items()} == {WEB: 1, "admin": 1}
    assert [g["detail"] for g in env["conformanceGaps"] if g["code"] == "SCOPE_EXCLUDED"] == ["exclude-glob"]


def test_story_6_2_standalone_svg_is_an_asset_counted_in_svg_asset_count(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    # AC: `src/icon.svg` with `fill="#f00"` next to a clean CSS file is `PASS` with `svgAssetCount` 1 (the Runtime's
    # own images under `vendor/rulebook/` are not project files: the project has a trusted Lock).
    repo, catalog = _release_repo_with_runtime_svg(enterprise, tmp_path)
    assert list((repo / "vendor" / "rulebook").rglob("*.svg")), "fixture: the Runtime ships SVG images"
    _write(repo, "src/icon.svg", SVG_RED)
    code, env = _verify_trusting(capsys, catalog, repo, "--release")
    assert (code, env["status"]) == (0, "PASS"), env
    assert (env["certifiesFullRepo"], env["svgAssetCount"]) == (True, 1), env
    assert "src/icon.svg" not in env["checkedFiles"] and "src/icon.svg" not in _unsupported(env)
    # Counted on the whole project, whatever the scope keys say, in every scope; the suffix is case-insensitive.
    _write(repo, "assets/Logo.SVG", SVG_RED)
    code, env = _verify_trusting(capsys, catalog, repo)
    assert (env["status"], env["svgAssetCount"], env["uncoveredUiFileCount"]) == ("PASS", 2, 0), env
    code, env = _verify_trusting(capsys, catalog, repo, "--scope", "changed")
    assert env["svgAssetCount"] == 2 and env["status"] != "PASS", env


def _release_repo_with_runtime_svg(enterprise: Path, tmp_path: Path) -> tuple[Path, TrustCatalog]:
    """`release_repo` whose Runtime also ships an SVG image, listed in its MANIFEST.json, plus a Trust catalog that
    trusts that Runtime. The release Runtime ships no SVG while the v1.2 illustrations are withheld, so the fixture
    adds one to keep the case "the Runtime's own images are not project files" covered."""
    staged = Path(shutil.copytree(enterprise, tmp_path / "staged"))
    vendor = staged / "vendor" / "rulebook"
    # The manifest pins bytes. Default Windows text writes would turn the hashed LF into CRLF.
    svg = SVG_RED.encode("utf-8")
    (vendor / "images").mkdir(exist_ok=True)
    (vendor / "images/fixture.svg").write_bytes(svg)
    manifest = json.loads((vendor / "MANIFEST.json").read_text(encoding="utf-8"))
    files = {**manifest["files"], "images/fixture.svg": hashlib.sha256(svg).hexdigest()}
    manifest["files"] = dict(sorted(files.items()))
    (vendor / "MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n")
    repo = release_repo(staged, tmp_path / "r")
    digest = installed_runtime_digest(repo / "vendor" / "rulebook")
    return repo, bundled_trust_catalog().extended({digest: str(manifest["version"])})


def _verify_trusting(capsys: pytest.CaptureFixture[str], catalog: TrustCatalog, repo: Path,
                     *argv: str) -> tuple[int, dict[str, object]]:
    code = main(["verify", "--project", str(repo), *argv, "--json"], trust_catalog=catalog)
    env: dict[str, object] = json.loads(capsys.readouterr().out)
    assert env["exitCode"] == code
    return code, env


def test_story_6_2_svg_asset_count_leaves_out_the_runtime_only_with_a_trusted_lock() -> None:
    paths = ["src/a.svg", "src/b.SVG", "src/c.css", "vendor/rulebook/images/x.svg", "src/svg.tsx"]
    assert svg_asset_count(paths, trusted_lock=True) == 2
    assert svg_asset_count(paths, trusted_lock=False) == 3
