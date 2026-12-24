"""Story 3.1 AC 4 (FR-10, AD-2): consumer verify never starts `node`; JS syntax is never an Issue.

A staged Reference consumer `enterprise` (one `src/app.js`) and a copy with `src/broken.js` (`const = ;`)
are verified through the service (`verify.verify_consumer`), through `uxui verify` (`verify.run_verify`) and
through the installed CLI in a child process (`uxui verify --json`; Story 3.2 removed the Runtime's
`tools/verify.py` shell): once with a fake `node` first on PATH that records every call, once with no `node`
on PATH at all. Story 6.3 (AD-11): the JSX/TSX Source adapter now parses JS files in-process with `tree-sitter`, so
`JS_SYNTAX_NOT_CHECKED` is no longer cited and `broken.js` makes the run `PARTIAL` (`PARSE_ERROR_RECOVERED`, exit 0)
while the original consumer stays `PASS`.
"""
from __future__ import annotations

import json
import os
import shutil
import stat
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from tests.ledger.cli import run_cli
from tests.regression import build_fixtures
from uxui_cli import verify
from uxui_cli.kernel import Level, read_text, reason

ROOT = Path(__file__).resolve().parents[1]
NODE_MARKER_ENV = "UXUI_TEST_NODE_MARKER"
BROKEN_JS = "const = ;\n"
CODE = "JS_SYNTAX_NOT_CHECKED"
# Built from parts so this file is not itself a hit of the search it asserts on.
REMOVED_NEEDLES = ("JS" + "-SYNTAX", "--" + "check")
SEARCHED_DIRS = ("uxui_cli", "tools", "tests")
# Bound for one `uxui verify` child run (alpha.1 used the same 90 s for the verifier subprocess).
TOOL_TIMEOUT_SEC = 90
needs_posix_shell = pytest.mark.skipif(sys.platform == "win32", reason="fake `node` is a POSIX shell script")


@pytest.fixture(scope="module")
def consumers(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Path]:
    _dist, fixtures = build_fixtures(ROOT, tmp_path_factory.mktemp("s31"))
    original = fixtures / "enterprise"
    broken = fixtures / "enterprise-broken"
    shutil.copytree(original, broken)
    (broken / "src" / "broken.js").write_text(BROKEN_JS, encoding="utf-8", newline="\n")
    return {"original": original, "broken": broken}


def _path_env(tmp_path: Path, with_node: bool) -> tuple[str, Path]:
    """PATH value and the marker file a fake `node` would append to; no PATH entry holds any other `node`."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    marker = tmp_path / "node-calls.txt"
    if with_node:
        node = bin_dir / "node"
        node.write_text(f'#!/bin/sh\necho "$@" >> "${NODE_MARKER_ENV}"\nexit 1\n', encoding="utf-8", newline="\n")
        node.chmod(node.stat().st_mode | stat.S_IXUSR)
    return str(bin_dir), marker


def _no_node_subprocess(monkeypatch: pytest.MonkeyPatch) -> list[list[str]]:
    calls: list[list[str]] = []
    real = subprocess.Popen

    def spy(args: Any, *a: Any, **kw: Any) -> Any:
        argv = [str(x) for x in (args if isinstance(args, (list, tuple)) else [args])]
        calls.append(argv)
        return real(args, *a, **kw)

    monkeypatch.setattr(subprocess, "Popen", spy)
    return calls


# Story 6.3: status of each consumer; `broken.js` is parsed with a recovered error (file and run `PARTIAL`).
EXPECTED_STATUS = {"original": "PASS", "broken": "PARTIAL"}
PARSE_ERROR_RECOVERED = "PARSE_ERROR_RECOVERED"


def _expect(report: dict[str, Any], name: str, status: str) -> None:
    assert report["status"] == status, report
    assert not [i for i in report["issues"] if i.get("ruleId") == REMOVED_NEEDLES[0]]
    assert report["warnings"] == []  # Story 6.3: `JS_SYNTAX_NOT_CHECKED` is no longer cited
    partial = [p["file"] for p in report["partialFiles"]]
    assert partial == ([] if name == "original" else ["src/broken.js"])


@pytest.mark.parametrize("with_node", [pytest.param(True, marks=needs_posix_shell), False], ids=["node-on-path", "no-node"])
def test_story_3_1_service_and_run_verify_never_start_node(consumers: dict[str, Path], tmp_path: Path,
                                                          monkeypatch: pytest.MonkeyPatch, with_node: bool) -> None:
    path, marker = _path_env(tmp_path, with_node)
    monkeypatch.setenv("PATH", path)
    monkeypatch.setenv(NODE_MARKER_ENV, str(marker))
    assert (shutil.which("node") is not None) is with_node
    calls = _no_node_subprocess(monkeypatch)
    for name in ("original", "broken"):
        root = consumers[name]
        before = len(calls)
        report = verify.verify_consumer(root, framework_root=root / "vendor" / "rulebook")
        # The service report's status is its Issues' verdict; the engine of `run_verify` makes the run PARTIAL.
        _expect(report, name, "PASS")
        # The service starts no process on `node` or on any Consumer repo file (stdlib `platform` may run `uname`).
        assert not [c for c in calls[before:] if Path(c[0]).name == "node" or any(str(root) in x for x in c)], calls
        env, code = verify.run_verify(root)
        assert code == 0 and env["status"] == EXPECTED_STATUS[name] and env["issues"] == [], env
        assert env["warnings"] == []
        assert env["reasonCodes"] == ([] if name == "original" else [PARSE_ERROR_RECOVERED])
        # added after every alpha.1 field (AD-5); Story 3.4a appends `reasonCode` and `unsupportedFiles` after it,
        # Story 3.4b `reasonCodes` and `conformanceGaps`, Story 3.6 the seven fields that describe the run, Story 3.3
        # `runtimeTrust`, Story 5.4 its six App scope fields, Story 6.3 its four file fields, Story 6.2 one field, Story
        # 6.4 two fields, Story 6.7 two fields, Story 6.9 two fields, Story 6.9b `sweptFileCount`, Story 6.10a
        # `tsFilesPrefiltered`, Story 6.2 follow-up `svgAssetCount`, Story 7.6a its three fields, A6-T1 `contrastDiagnostics`, Story 5.7
        # `configPath` and `configSource` last
        assert list(env)[-13:] == ["sweptFileCount", "tsFilesPrefiltered", "svgAssetCount", "cache",
                                   "contrastPairsByTheme", "fileReasonCodeSources", "consistencySignals",
                                   "unusedExceptions", "missingTicketExceptions", "contrastDiagnostics",
                                   "browserChecks",
                                   "configPath", "configSource"]
        env = dict(list(env.items())[:-13])
        assert list(env)[-2:] == ["exceptionsApplied", "invalidException"]
        env = dict(list(env.items())[:-2])
        assert list(env)[-4:] == ["unresolvedTailwindClasses", "tsFilesScanned", "tailwindConfigPaths",
                                  "tailwindUnresolved"]
        env = dict(list(env.items())[:-4])
        assert list(env)[-1] == "excludedFileCount"
        keys = list(env)[:-11]
        # Story 7.1a: `tokenBridgeInUse` right after the Story 3.6 fields; Story 7.3a its four contrast fields next,
        # Story 7.3b `classContrastNotEvaluated` after them.
        assert keys[-19:-14] == ["warnings", "reasonCode", "unsupportedFiles", "reasonCodes", "conformanceGaps"]
        assert keys[-14] == "filesByAdapter"
        assert keys[-8:] == ["rulesNotStaticallyChecked", "tokenBridgeInUse", "contrastPairsEvaluated",
                             "contrastPairsNotEvaluated", "contrastIssueCount", "tokenContrast",
                             "classContrastNotEvaluated", "runtimeTrust"]
        assert list(env)[-11:-5] == ["appScope", "appScopes", "outOfScopeAppScopes", "uncoveredUiFileCount",
                                     "detectedProfiles", "profileDetection"]
        assert list(env)[-5:-1] == ["partiallyCheckedFiles", "unanalyzedClassExpressions", "partialFiles", "notRunFiles"]
    assert not any(Path(a[0]).name == "node" for a in calls), calls  # Story 3.2: run_verify starts no verifier process
    assert not marker.exists(), read_text(marker)


@pytest.mark.parametrize("with_node", [pytest.param(True, marks=needs_posix_shell), False], ids=["node-on-path", "no-node"])
def test_story_3_1_tools_verify_shell_never_starts_node(consumers: dict[str, Path], tmp_path: Path, with_node: bool) -> None:
    # Story 3.2: the out-of-process entry is the installed CLI (`uxui verify --json`), not a Runtime script.
    path, marker = _path_env(tmp_path, with_node)
    env = {"PATH": path, "PYTHONPATH": str(ROOT), NODE_MARKER_ENV: str(marker)}
    for name in ("original", "broken"):
        root = consumers[name]
        proc = run_cli("verify", "--project", root, "--json", env=env, timeout=TOOL_TIMEOUT_SEC)
        envelope = json.loads(proc.stdout)
        assert proc.returncode == 0, proc.stdout + proc.stderr
        _expect(envelope, name, EXPECTED_STATUS[name])
    assert not marker.exists(), read_text(marker)


def test_story_3_1_js_syntax_not_checked_is_a_warning_code() -> None:
    # Kept in the code table (released in alpha.2); Story 6.3 no longer cites it.
    code = reason(CODE)
    assert code.level is Level.WARNING and code.status is None and code.exit_code is None
    assert verify.JS_SYNTAX_NOT_CHECKED == CODE


def test_story_3_1_no_js_syntax_issue_or_node_check_left_in_code_and_tests() -> None:
    hits = []
    for top in SEARCHED_DIRS:
        for p in (ROOT / top).rglob("*"):
            rel = p.relative_to(ROOT).as_posix()
            if not p.is_file() or "__pycache__" in rel or rel.startswith("uxui_cli/_data/"):
                continue
            try:
                text = p.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            hits += [(rel, n) for n in REMOVED_NEEDLES if n in text]
    assert hits == []


def test_story_3_1_changelog_records_the_removal() -> None:
    head = read_text(ROOT / "CHANGELOG.md").split("\n## 4.0.0-alpha.1 ", 1)[0]
    assert REMOVED_NEEDLES[0] in head and CODE in head and "NOT_RUN" in head
