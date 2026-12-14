"""Story 8.5 (FR-31; AD-1, AD-3, AD-4, AD-20, AD-23): the consumer package holds Runtime data only.

AC 1: the one payload generator lays out the consumer ZIP and `uxui_cli/_data/runtime` without `adapters/` and
without `tokens/tokens.bundle.json`, and the AD-20 tree check (every file in the Artifact manifest, no skip list)
passes. AC 2: no `uxui_cli` code opens the bundle file; `uxui_tokens` reads `open_runtime` and resolves the modes in
`tokens`, its arguments checked against `TokensRequest`. AC 3: the regression tools resolve modes through the
`tokens` barrel. AC 5 (NFR-8): the consumer package of this version is < 1 MiB compressed.
"""
from __future__ import annotations

import ast
import zipfile
from pathlib import Path

import pytest

from uxui_cli.frameworkdata import (
    ARTIFACT_MANIFEST_NAME,
    RUNTIME_DIR_NAME,
    bundled_artifact_manifest,
    check_runtime_tree,
    open_runtime,
)
from uxui_cli.frameworkdata import TrustCatalog
from uxui_cli.kernel import VERSION, load_json
from uxui_cli.mcp import TOOL_HANDLERS
from uxui_cli.release import SOURCE_ONLY_FILES, build_release_bundle, build_runtime_payload, package_report
from uxui_cli.tokens import BUNDLE_FILE, TokensRequest, resolved_bundle, tokens_summary

ROOT = Path(__file__).resolve().parents[1]
BUNDLE_REL = f"tokens/{BUNDLE_FILE}"
ADAPTERS_PREFIX = "adapters/"
# NFR-8: the compressed consumer package stays under 1 MiB.
NFR8_MAX_ZIP_BYTES = 1024 * 1024
# The one file of `uxui_cli` that may name the bundle: the generator output name of `tokens/css.py`.
BUNDLE_NAME_OWNER = "uxui_cli/tokens/css.py"
REGRESSION_TOOLS = ("tools/browser_smoke.py", "tools/mutation_tests.py")


def _excluded(paths: list[str]) -> list[str]:
    return [p for p in paths if p.startswith(ADAPTERS_PREFIX) or p == BUNDLE_REL]


@pytest.fixture(scope="module")
def release(tmp_path_factory: pytest.TempPathFactory) -> dict:
    return build_release_bundle(ROOT, tmp_path_factory.mktemp("release") / "out", version=VERSION, commit_sha="abcdef1")


def test_payload_generator_leaves_out_adapters_and_the_token_bundle(tmp_path: Path) -> None:
    info = build_runtime_payload(ROOT, data_dir=tmp_path)
    runtime = tmp_path / RUNTIME_DIR_NAME
    manifest = load_json(tmp_path / ARTIFACT_MANIFEST_NAME)
    on_disk = sorted(p.relative_to(runtime).as_posix() for p in runtime.rglob("*") if p.is_file())
    assert _excluded(list(manifest["files"])) == [] and _excluded(on_disk) == []
    assert not (runtime / "adapters").exists() and SOURCE_ONLY_FILES == {BUNDLE_REL}
    check_runtime_tree(runtime, manifest)  # AD-20: every file listed, no skip list
    assert info["files"] == len(manifest["files"])


def test_bundled_payload_of_this_checkout_is_slim() -> None:
    assert _excluded(list(bundled_artifact_manifest()["files"])) == []


def test_consumer_zip_leaves_out_adapters_and_the_token_bundle(release: dict) -> None:
    with zipfile.ZipFile(release["consumerZip"]) as zf:
        names = [n.split("/", 1)[1] for n in zf.namelist() if "/" in n]
    assert names and _excluded(names) == []


def test_nfr8_consumer_package_is_under_one_mib(release: dict) -> None:
    size = Path(release["consumerZip"]).stat().st_size
    assert size < NFR8_MAX_ZIP_BYTES, size


def test_source_tree_keeps_the_bundle_and_package_verify_passes_on_the_runtime(tmp_path: Path) -> None:
    assert (ROOT / BUNDLE_REL).is_file()  # still a generated source-tree output (later stories build on it)
    build_runtime_payload(ROOT, data_dir=tmp_path)
    runtime = tmp_path / RUNTIME_DIR_NAME
    assert package_report(runtime, version=VERSION)["status"] == "PASS"
    (runtime / BUNDLE_REL).write_text("{}", encoding="utf-8")
    report = package_report(runtime, version=VERSION)
    assert report["status"] == "FAIL" and BUNDLE_REL in report["error"]


def test_no_uxui_cli_code_opens_the_bundle_file() -> None:
    owners = sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / "uxui_cli").rglob("*.py")
                    if "_data" not in p.parts and BUNDLE_FILE in p.read_text(encoding="utf-8"))
    assert owners == [BUNDLE_NAME_OWNER]
    tree = ast.parse((ROOT / BUNDLE_NAME_OWNER).read_text(encoding="utf-8"))
    calls = {n.func.id for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
    assert "open" not in calls


def test_uxui_tokens_derives_bundle_keys_from_resolved_modes() -> None:
    runtime = open_runtime(ROOT / "consumers/enterprise", TrustCatalog(()))
    assert not runtime.has(BUNDLE_REL)
    summary = tokens_summary(runtime)
    with runtime.materialized("tokens/") as snap:
        bundle = resolved_bundle(snap / "tokens", version=runtime.version)
    assert summary["bundleKeys"] == sorted(bundle) == ["axes", "format", "modes", "version"]
    assert set(bundle["modes"]) == set(load_json(ROOT / BUNDLE_REL)["modes"])


def test_uxui_tokens_arguments_are_checked_against_the_tokens_request() -> None:
    handler = TOOL_HANDLERS["uxui_tokens"]
    assert handler.__globals__["run_tokens"].__module__ == "uxui_cli.tokens.summary"
    assert handler.__globals__["TokensRequest"] is TokensRequest


@pytest.mark.parametrize("rel", REGRESSION_TOOLS)
def test_regression_tools_resolve_modes_through_the_tokens_barrel(rel: str) -> None:
    text = (ROOT / rel).read_text(encoding="utf-8")
    assert BUNDLE_FILE not in text and "resolved_bundle(" in text
