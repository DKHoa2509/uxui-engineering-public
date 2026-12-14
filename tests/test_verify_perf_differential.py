"""perf/r2-changed-scope: the verify caches and memos never change a result (differential, `full`/`changed`/`staged`).

The same tree is verified with the private verify cache off (a shared cache directory, Story 6.10a AC 5: nothing is
read from or written to it, every file is parsed, the Baseline is checked, blobs come from git), cold (empty cache)
and warm (the run before filled it: specifier store, resolved graph, Baseline verdict, index blobs). Every Envelope
is the same apart from `runId`/`timestamp`; `changed`/`staged` are never `PASS`. The graph a verify run builds through
the store is the graph of the uncached builder (`build_import_graph`) on the work tree and on the index; parsing in
worker processes gives the graph of parsing in the main process; a file rewritten with the same size and `mtime`
after its stat signature was kept is read again (its `ctime` moved). Merged into feat/r2: the same holds for
`svgAssetCount` (Story 6.2 follow-up) and for a Token bridge whose App scope reads a shared package's tokens through
`scopes[i].tokenSources` (Story 7.2 follow-up), the shared file read from disk or, staged, from the index.
"""
from __future__ import annotations

import json
import os
import tempfile
import time
from pathlib import Path
from typing import Any

import pytest

from tests.baseline_filter_fixtures import baseline
from tests.scope_git_repos import commit_all, git
from tests.sweep_repos import sweep_repo, verify, write
from tests.test_verify_jsx_run import enterprise  # noqa: F401  (module fixture)
from tests.test_verify_shared_token_package import PAIRS_PER_SCOPE, SHARED_CSS, _monorepo
from uxui_cli.verify import (CACHE_DIR_PREFIX, build_import_graph, open_cache, open_specifiers, project_import_graph,
                             project_reader, staged_index_view)

VOLATILE = ("runId", "timestamp")
CACHE = "cache"  # Story 7.6a: the one field cache off / cold / warm may change (state, hits, misses)
SHARED = 0o755  # a cache directory others can read: the cache is off (Story 6.10a AC 5)
LATER_NS = 3_600 * 10**9  # a clock one hour ahead: every signature of the fixture is old enough to keep
GIT_TIMEOUT = 15.0
RAW_PAGE = "export const Page = () => <div style={{ color: '#123456' }} />;\n"
FILES = {
    "tsconfig.base.json": json.dumps({"compilerOptions": {"baseUrl": ".", "paths": {"@/*": ["src/*"]}}}),
    "tsconfig.json": json.dumps({"extends": "./tsconfig.base.json"}),
    "src/App.tsx": ("import { Page } from '@/__tests__/Page';\nimport { Card } from './Card.stories';\n"
                    "export const App = () => <Page />;\nexport const Other = Card;\n"),
    "src/__tests__/Page.tsx": RAW_PAGE,
    "src/__tests__/index.ts": "export * from './Page';\n",
    "src/Card.stories.tsx": "export const Card = () => <p style={{ color: '#654321' }} />;\n",
    "src/__tests__/Only.test.tsx": RAW_PAGE,
    "src/look.css": ".x { color: #abcdef; }\n",
    "src/icon.svg": "<svg xmlns='http://www.w3.org/2000/svg'/>\n",  # Story 6.2 follow-up: assets, `svgAssetCount`
    "assets/logo.svg": "<svg xmlns='http://www.w3.org/2000/svg'/>\n",
}
SVG_ASSETS = 2
EDITS = {
    "src/App.tsx": FILES["src/App.tsx"] + "export const More = () => <b style={{ color: '#111111' }} />;\n",
    "src/__tests__/Page.tsx": RAW_PAGE + "export const Two = () => <i style={{ color: '#222222' }} />;\n",
}


def _stable(env: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in env.items() if k not in (*VOLATILE, CACHE)}


def _paths(project: Path) -> list[str]:
    files = (p for p in project.rglob("*") if p.is_file() and ".git" not in p.parts)
    return sorted(p.relative_to(project).as_posix() for p in files)


def _fresh_temp() -> Path:
    tempfile.tempdir = tempfile.mkdtemp(prefix="perf", dir=tempfile.gettempdir())
    return Path(tempfile.tempdir)


def _cache_off() -> None:
    (_fresh_temp() / f"{CACHE_DIR_PREFIX}{os.getuid()}").mkdir(mode=SHARED)


@pytest.fixture
def repo(enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> tuple[Path, str]:  # noqa: F811
    project = sweep_repo(enterprise, tmp_path / "repo", FILES)
    git(project, "init", "-q")
    base = commit_all(project)
    assert baseline(capsys, project, "--apply")[0] == 0  # 144k entries on the target: the verdict cache matters
    base = commit_all(project, "baseline")
    write(project, EDITS)
    return project, base


def _three(project: Path, **kw: Any) -> list[dict[str, Any]]:
    _cache_off()
    off = verify(project, **kw)[0]
    _fresh_temp()
    return [off, verify(project, **kw)[0], verify(project, **kw)[0]]


needs_posix = pytest.mark.skipif(not hasattr(os, "getuid"), reason="POSIX owner and mode checks")


@needs_posix
@pytest.mark.parametrize("scope", ["full", "changed", "staged"])
def test_cache_off_cold_and_warm_give_one_envelope(repo: tuple[Path, str], scope: str) -> None:
    project, base = repo
    if scope == "staged":
        git(project, "add", *EDITS)
    off, cold, warm = _three(project, scope=scope, base=base if scope == "changed" else None)
    assert _stable(off) == _stable(cold) == _stable(warm)
    assert [e[CACHE]["state"] for e in (off, cold, warm)] == ["off", "cold", "warm"]  # Story 7.6a
    assert off["status"] == "FAIL"  # never PASS, whatever the scope
    assert off["svgAssetCount"] == SVG_ASSETS
    assert off["baselinedIssueCount"] > 0  # every scope checks `src/__tests__/Page.tsx` (recorded Issue)
    if scope == "full":
        assert {"src/__tests__/Page.tsx", "src/Card.stories.tsx"} <= set(off["checkedFiles"])


@needs_posix
def test_store_graph_is_the_uncached_graph_on_disk_and_index(repo: tuple[Path, str]) -> None:
    project, _ = repo
    git(project, "add", *EDITS)
    write(project, {"src/App.tsx": "export const App = 1;\n"})  # work tree and index now differ
    paths = _paths(project)
    view = staged_index_view(project, GIT_TIMEOUT)
    for source in (None, view):
        reference = build_import_graph(paths, project_reader(project, paths, source))
        for _ in range(2):  # cold, then warm
            built = project_import_graph(project, paths, source, lambda rel: True, open_cache(), 1)
            assert built == reference and list(built.graph) == list(reference.graph)
    assert view.read_blob(view.entries["src/App.tsx"]) != (project / "src/App.tsx").read_bytes()


@needs_posix
def test_parse_in_worker_processes_gives_the_main_process_graph(repo: tuple[Path, str],
                                                                 monkeypatch: pytest.MonkeyPatch) -> None:
    project, _ = repo
    paths = _paths(project)
    reference = build_import_graph(paths, project_reader(project, paths, None))
    monkeypatch.setattr("uxui_cli.verify.import_parse.PARSE_FILES_PER_WORKER", 1)
    _cache_off()
    assert project_import_graph(project, paths, None, lambda rel: True, open_cache(), 2) == reference


@needs_posix
def test_same_size_same_mtime_rewrite_is_read_again(repo: tuple[Path, str], monkeypatch: pytest.MonkeyPatch) -> None:
    project, _ = repo
    real = time.time_ns
    monkeypatch.setattr("uxui_cli.verify.import_specs.run_start_ns", lambda: real() + LATER_NS)  # keep signatures
    _fresh_temp()
    first = verify(project)[0]
    assert "src/App.tsx" in open_specifiers(open_cache(), project.resolve(), "disk").stats  # the signature was kept
    app = project / "src/App.tsx"
    before = app.stat()
    app.write_text(app.read_text(encoding="utf-8").replace("./Card.stories", "./Card.storieX"), encoding="utf-8")
    os.utime(app, ns=(before.st_atime_ns, before.st_mtime_ns))
    assert app.stat().st_size == before.st_size and app.stat().st_mtime_ns == before.st_mtime_ns
    warm = verify(project)[0]
    _cache_off()
    assert _stable(warm) == _stable(verify(project)[0])
    assert "src/Card.stories.tsx" in first["checkedFiles"] and "src/Card.stories.tsx" not in warm["checkedFiles"]


WEB_APP = "apps/web/src/a.tsx"
SHARED_EDIT = "\n/* edited */\n"


@needs_posix
@pytest.mark.parametrize("scope", ["full", "changed", "staged"])
def test_shared_token_sources_give_one_envelope(enterprise: Path, tmp_path: Path, scope: str) -> None:  # noqa: F811
    project = _monorepo(enterprise, tmp_path, {"name": "web", "mappings": {}, "tokenSources": [SHARED_CSS]})
    git(project, "init", "-q")
    base = commit_all(project)
    write(project, {SHARED_CSS: (project / SHARED_CSS).read_text(encoding="utf-8") + SHARED_EDIT,
                    WEB_APP: (project / WEB_APP).read_text(encoding="utf-8") + "export const B = 1;\n"})
    if scope == "staged":
        git(project, "add", SHARED_CSS, WEB_APP)
        write(project, {SHARED_CSS: ""})  # the work tree no longer defines a token: only the index does
    off, cold, warm = _three(project, scope=scope, base=base if scope == "changed" else None)
    assert _stable(off) == _stable(cold) == _stable(warm)
    assert off["status"] != "PASS" and "TOKEN_BRIDGE_ACTIVE" in {g["code"] for g in off["conformanceGaps"]}
    assert sorted(off["tokenBridgeInUse"]) == ["pkg-ui", "web"]
    assert off["contrastPairsNotEvaluated"] == 0 and "TOKEN_UNRESOLVED" not in off["reasonCodes"]
    assert off["contrastPairsEvaluated"] == 2 * PAIRS_PER_SCOPE  # staged: from the index, not the emptied work tree
