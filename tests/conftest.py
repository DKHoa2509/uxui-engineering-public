"""Shared v4 suite fixtures.

Helpers are imported inside the fixture, not at module level, and the fixture imports nothing from
`uxui_cli`: baseline-cli tests must not depend on `uxui_cli` internals (Story 1.1).
"""
from __future__ import annotations

import importlib
import os
import shutil
import sys
import tempfile
from collections.abc import Iterator
from pathlib import Path

import pytest

from tests import exec_guard, home_guard, network_guard

# Story 3.2 AC 3: test modules of `verify` run under the exec guard (AD-2).
VERIFY_TEST_MODULE_PREFIX = "test_verify"
TMPDIR_ENV = "TMPDIR"
PRIVATE_TEMP_PREFIX = "uxt"
_PRIVATE_TEMPS: list[str] = []  # Story 6.10a: each test's own temp directory (short: AF_UNIX path limit)


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line(
        "markers", f"{network_guard.ALLOW_MARKER}: a check-update test that may reach the network (Story 3.2, NFR-2)"
    )


@pytest.fixture(autouse=True)
def _no_network(request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch) -> None:
    """Story 3.2 AC 6 (NFR-2): network addresses raise in every test but check-update's opt-out."""
    if not network_guard.exempt(request.node):
        network_guard.install(monkeypatch)


@pytest.fixture(autouse=True)
def _temporary_home(monkeypatch: pytest.MonkeyPatch, tmp_path_factory: pytest.TempPathFactory) -> None:
    """Story 8.11 (NFR-3): an empty temporary home in every test; no test reads the user's Host profiles."""
    home_guard.isolate_home(monkeypatch, tmp_path_factory.mktemp("home"))


@pytest.fixture(autouse=True)
def _private_verify_cache(tmp_path_factory: pytest.TempPathFactory) -> Iterator[None]:
    """Story 6.10a (AD-21): a temp directory of its own in every test, so the verify cache (under the user's temp
    directory) starts cold and never mixes tests; `TMPDIR` too, for CLI child processes. Short, next to the system
    temp directory (an `AF_UNIX` socket path under it must stay within the OS limit). Removed at the end of the
    session (`_remove_private_temps`): at a test's teardown its `monkeypatch` may still hold a patched `os`."""
    tmp_path_factory.getbasetemp()  # pytest's own base, fixed before the temp directory changes
    saved_dir, saved_env = tempfile.tempdir, os.environ.get(TMPDIR_ENV)
    folder = tempfile.mkdtemp(prefix=PRIVATE_TEMP_PREFIX, dir=tempfile.gettempdir())
    tempfile.tempdir = folder
    os.environ[TMPDIR_ENV] = folder
    try:
        yield None
    finally:
        tempfile.tempdir = saved_dir
        if saved_env is None:
            os.environ.pop(TMPDIR_ENV, None)
        else:
            os.environ[TMPDIR_ENV] = saved_env
        _PRIVATE_TEMPS.append(folder)


@pytest.fixture(autouse=True, scope="session")
def _remove_private_temps() -> Iterator[None]:
    yield None
    for folder in _PRIVATE_TEMPS:
        shutil.rmtree(folder, ignore_errors=True)  # a test's own directory; a file still open is left to the OS


# Story 7.5b: the module every consumer verify Envelope is built in (`run._run_verify`), once a test imported it.
VERIFY_RUN_MODULE = "uxui_cli.verify.run"
UXUI_PACKAGE = "uxui_cli"
PACKAGE_MODE = "package"


@pytest.fixture(autouse=True)
def _pass_means_conformance(monkeypatch: pytest.MonkeyPatch) -> None:
    """Story 7.5b (AD-5): every consumer verify Envelope of the suite is checked by `tests.pass_invariant`; a `PASS`
    breaking one condition (or an App scope `PASS` in a run that is not) fails the test that built it."""
    run = sys.modules.get(VERIFY_RUN_MODULE)
    if run is None and UXUI_PACKAGE in sys.modules:  # the test reaches `verify` later, e.g. through `main`
        run = importlib.import_module(VERIFY_RUN_MODULE)
    if run is None:  # the test never loaded `uxui_cli` (nothing to check)
        return
    from tests.pass_invariant import pass_violations

    original = run._run_verify

    def checked(*args: object, **kwargs: object) -> tuple[dict[str, object], int]:
        env, code = original(*args, **kwargs)
        found = [] if env.get("mode") == PACKAGE_MODE else pass_violations(env)
        if found:
            pytest.fail(f"Story 7.5b: verify Envelope {env.get('status')} breaks the PASS meaning: {found}")
        return env, code

    monkeypatch.setattr(run, "_run_verify", checked)


@pytest.fixture(autouse=True)
def _verify_exec_guard(request: pytest.FixtureRequest):
    """Story 3.2 AC 3: in `verify` tests, `uxui_cli` starts only `git` via `kernel.git` and loads no outside code."""
    if not Path(str(request.node.fspath)).name.startswith(VERIFY_TEST_MODULE_PREFIX):
        yield None
        return
    record = exec_guard.start()
    try:
        yield record
    finally:
        exec_guard.stop()
    found = exec_guard.violations(record)
    assert found == [], f"Story 3.2 AC 3: uxui_cli started a process or loaded code it may not: {found}"


def _make_sample_web_repo(base: Path) -> Path:
    repo = base / "web-app"
    (repo / "src").mkdir(parents=True)
    (repo / "src/index.html").write_text(
        '<!doctype html><html lang="vi" data-brand="default" data-theme="light" data-density="comfortable">'
        '<head><meta charset="utf-8"><title>Demo</title>'
        '<link rel="stylesheet" href="../vendor/rulebook/tokens/tokens.css">'
        '<link rel="stylesheet" href="../vendor/rulebook/tokens/runtime.css">'
        '<link rel="stylesheet" href="app.css"></head>'
        '<body><main><h1>Demo</h1><button type="button" class="btn">OK</button></main></body></html>\n',
        encoding="utf-8",
        newline="\n",
    )
    (repo / "src/app.css").write_text(
        ".btn { background: var(--ds-component-button-primary-bg); color: var(--ds-component-button-primary-fg); "
        "min-height: var(--ds-component-button-height); padding-inline: var(--ds-component-button-padding-x); }\n",
        encoding="utf-8",
        newline="\n",
    )
    return repo


# Versions of the release fixture (Story 1.8): alpha.1 (the baseline's version), alpha.2, a later major. Since R1
# (VERSION 4.0.0-alpha.2) r1 is an older rebuild and r2 the committed tree; the literals stay (tests name them).
# r3 is a fixture-only version (no real release uses it) that the fixture itself adds to the Trust catalog, so it
# stays catalog-trusted for the CLI of r5 on every commit and trust tests never depend on a real release's line;
# tests needing "release X is catalog level" use r3 as X.
FIXTURE_RELEASES = {"r1": "4.0.0-alpha.1", "r2": "4.0.0-alpha.2", "r3": "4.99.0", "r5": "5.0.0"}
VERSION_FILE = "uxui_cli/kernel/version.py"
STAMPER = "tools/stamp_version.py"
# Story 2.10b (AD-4): release step adding the version's Runtime digest to the Trust catalog before the release commit.
TRUST_CATALOG_TOOL = "tools/trust_catalog.py"
TRUST_CATALOG_REL = "uxui_cli/frameworkdata/trust-catalog.json"


def _catalog_versions(clone: Path) -> set[str]:
    import json

    catalog = json.loads((clone / TRUST_CATALOG_REL).read_text(encoding="utf-8"))
    return {entry["version"] for entry in catalog["runtimes"]}


@pytest.fixture(scope="session")
def two_releases(tmp_path_factory: pytest.TempPathFactory) -> dict:
    """Release bundles built once per session from commits of a temporary Framework clone (AD-18, TP-15).

    For each version: set `VERSION`, run the stamp generator, add the version to the Trust catalog (Story 2.10b,
    the release step), commit, then `uxui release build` with the clone's own CLI, which packs that commit. A version
    the catalog already lists (alpha.1, alpha.2) keeps its line: r1 and r2 are rebuilds, not catalog-trusted (tests
    trust them with `trusting` / `trust_zips`; tests needing a catalog-trusted release use r3). A version equal to the
    clone's VERSION is built without a commit. Each entry gains `frameworkClone` and `frameworkCommit` (the clone and
    its HEAD after that release). Uses `kernel.VERSION` and the stamp generator, which alpha.1 does not have, so no
    `baseline-cli` test may use this fixture. Tests only read the bundles.
    """
    import importlib.util
    import json
    import re

    from tests.generated.workspace import commit_all, git, run_python
    from tests.ledger.cli import clone_framework, run_cli

    base = tmp_path_factory.mktemp("releases")
    clone = clone_framework(base / "framework")
    out: dict = {}
    for key, version in FIXTURE_RELEASES.items():
        version_py = clone / VERSION_FILE
        text = version_py.read_text(encoding="utf-8")
        new = re.sub(r'^VERSION = "[^"]*"$', f'VERSION = "{version}"', text, flags=re.M)
        if new != text:
            version_py.write_text(new, encoding="utf-8", newline="\n")
            # The previous build cached version.py bytecode; an edit of the same size within the same
            # mtime second passes CPython's pyc check, so the child would read the old VERSION.
            Path(importlib.util.cache_from_source(str(version_py))).unlink(missing_ok=True)
            stamped = run_python(clone, STAMPER)
            assert stamped.returncode == 0, stamped.stdout + stamped.stderr
            # A version the clone's catalog already lists was released for real (alpha.1 at `a1e18fb`, alpha.2 in R1):
            # its line is never changed (append only), so the fixture bundle of it is trusted only where a test says so.
            if version not in _catalog_versions(clone):
                added = run_python(clone, TRUST_CATALOG_TOOL, "add", f"--version={version}")
                assert added.returncode == 0, added.stdout + added.stderr
            commit_all(clone, f"release fixture {version}")
        built = run_cli("release", "build", "--out", str(base / key), "--json", code_root=clone, cwd=base)
        assert built.returncode == 0, built.stdout + built.stderr
        out[key] = json.loads(built.stdout)
        assert out[key]["version"] == version, out[key]
        out[key]["frameworkClone"] = str(clone)
        out[key]["frameworkCommit"] = git(clone, "rev-parse", "HEAD").stdout.strip()
    return out
