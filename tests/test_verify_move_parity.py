"""Story 3.1 AC 2-3 (FR-10, AD-25): consumer verify gives the same results before and after the move.

Each side is the code of one commit: the last commit before Story 3.1 (a clone, with its own payload) and
this checkout. Each side builds its own consumer distribution and stages both Reference consumers the way
CI does (`tools/release.py`, `tools/stage_consumers.py`), then runs `uxui verify --json` and the Runtime's
`tools/verify.py --mode consumer` on them, with `node` on PATH (the pre-move code needs it to PASS).

Compared: every `uxui verify` Envelope field in the same order, except `runId`, `timestamp` (volatile) and
the `warnings` field the story adds; for the shell, exit code, status and Issue list. Normalized besides:
absolute paths of each side, and `lockManifestSha256` (the Pin of each side's own Runtime, whose shell
files the story changed; asserted equal to that side's `MANIFEST.json` digest first; null on this checkout since
Story 2.12, where verify takes the Pin from the Lock only). The first story that
changes consumer verify output on purpose moves `PRE_MOVE_COMMIT` forward or retires this test.

Story 3.2 (MV-01): the Runtime ships no `tools/verify.py`, so only the pre-move side runs the shell, and
`environment.os` is read without starting `uname`/`file` (a shorter label; `parse` normalizes it).
"""
from __future__ import annotations

import json
import os
import shutil
from pathlib import Path
from typing import Any

import pytest

from tests.frameworkdata.trust import own_payload_trust
from tests.generated.workspace import is_git_checkout
from tests.ledger.cli import run_cli
from tests.story_parity import code_root_at, code_version, mask_versions, parse, run_python
from uxui_cli.kernel import sha256_file

ROOT = Path(__file__).resolve().parents[1]
PRE_MOVE_COMMIT = "a7517e5be0794d373c29a49ec507c254dd8407c0"  # Story 2.6b, last commit before Story 3.1
CONSUMERS = ("enterprise", "marketing")
# Story 3.1; Story 3.4a adds `reasonCode`, `unsupportedFiles`; Story 3.4b adds `reasonCodes`, `conformanceGaps`.
ADDED_FIELDS = ("warnings", "reasonCode", "unsupportedFiles", "reasonCodes", "conformanceGaps")
# Story 3.6: the fields that describe the run.
ADDED_FIELDS += ("filesByAdapter", "checksRun", "checksDisabled", "checksNotApplicable", "baselinedIssueCount",
                 "bridgedTokenUsageCount", "rulesNotStaticallyChecked")
ADDED_FIELDS += ("tokenBridgeInUse",)  # Story 7.1a (AD-14): the selected App scopes using the Token bridge
ADDED_FIELDS += ("contrastPairsEvaluated", "contrastPairsNotEvaluated", "contrastIssueCount", "tokenContrast")  # 7.3a
ADDED_FIELDS += ("classContrastNotEvaluated",)  # Story 7.3b: per-use contrast places not evaluated
ADDED_FIELDS += ("runtimeTrust",)  # Story 3.3 (AD-4): the trust level of the Runtime read
# Story 5.4 (FR-53; AD-5, AD-9): the App scope fields.
ADDED_FIELDS += ("appScope", "appScopes", "outOfScopeAppScopes", "uncoveredUiFileCount", "detectedProfiles", "profileDetection")
# Story 6.3 (AD-11): files checked in part or not run; `support` says JSX/TSX is read (key added, alpha.1 key's value).
ADDED_FIELDS += ("partiallyCheckedFiles", "unanalyzedClassExpressions", "partialFiles", "notRunFiles")
ADDED_FIELDS += ("excludedFileCount",)  # Story 6.2 (AD-9): File UI left out of the run
ADDED_FIELDS += ("unresolvedTailwindClasses", "tsFilesScanned")  # Story 6.4 (AD-11): class strings
ADDED_FIELDS += ("tailwindConfigPaths", "tailwindUnresolved")  # Story 6.7 (AD-11): Tailwind config, last
JSX_SUPPORT_KEY, ALPHA1_JSX_SUPPORT_KEY = "jsx-tsx", "jsx-tsx-vue-css-in-js"
ADDED_FIELDS += ("configPath", "configSource")  # Story 5.7 (FR-55, AD-9): the config file read and its source
ADDED_FIELDS += ("exceptionsApplied", "invalidException")  # Story 6.9 (FR-25): the exception register
ADDED_FIELDS += ("sweptFileCount",)  # Story 6.9b (AD-10): files `raw-literal-sweep` read, by suffix
ADDED_FIELDS += ("tsFilesPrefiltered",)  # Story 6.10a (AD-24): `.ts` files the class-string pre-filter skipped
ADDED_FIELDS += ("svgAssetCount",)  # Story 6.2 follow-up (PRD §3): standalone `.svg` assets
ADDED_FIELDS += ("cache", "contrastPairsByTheme", "fileReasonCodeSources")  # Story 7.6a: the run measures itself
ADDED_FIELDS += ("consistencySignals", "unusedExceptions", "missingTicketExceptions")  # G-01/G-04e/G-05 signals
ADDED_FIELDS += ("contrastDiagnostics",)  # A6-T1: where contrast was not evaluated, and why
ADDED_FIELDS += ("browserChecks",)  # alpha.11: Rules only a browser checks, `NOT_RUN`
PIN_FIELD = "lockManifestSha256"
# Story 3.5 (AD-5) changes `projectRoot` on purpose: the project root relative to the git root, null without git
# (the staged consumers are in no git repository); alpha.1 printed the absolute path.
PROJECT_ROOT_FIELD = "projectRoot"
PIN_TOKEN = "<own-runtime-pin>"
RUNTIME_TOKEN = "<runtime-root>"

pytestmark = [
    pytest.mark.skipif(not is_git_checkout(), reason="needs a git checkout of the Framework with its history"),
    pytest.mark.skipif(shutil.which("node") is None, reason="the pre-move code runs `node` and is NOT_RUN without it"),
]


def _side(code: Path, run: Path) -> dict[str, Any]:
    for args, cwd in ((["tools/release.py", "--out", str(run / "dist")], code),
                      (["tools/stage_consumers.py", "--dist", str(run / "dist" / "consumer"), "--out", str(run / "staged")], code)):
        r = run_python(code, args, cwd=cwd)
        assert r.returncode == 0, r.stdout + r.stderr
    out: dict[str, Any] = {}
    for name in CONSUMERS:
        root = run / "staged" / name
        cli = run_cli("verify", "--project", str(root), "--json", cwd=run, code_root=code, env={"PYTHONDONTWRITEBYTECODE": "1"})
        # R1 release prep: each side stages and prints its own VERSION; compared as one token.
        env = mask_versions(parse(cli.stdout, code, run), (code_version(code),))
        # Story 2.12 (AD-9): the pre side pins through the config, this checkout through a staged Lock; same Pin.
        assert env[PIN_FIELD] == sha256_file(root / "vendor/rulebook/MANIFEST.json")
        env[PIN_FIELD] = PIN_TOKEN
        # An absolute path field is in the OS spelling (backslashes on Windows); its tail is compared in POSIX form.
        assert env["runtimeRoot"].replace(os.sep, "/").endswith("vendor/rulebook"), env["runtimeRoot"]
        env["runtimeRoot"] = RUNTIME_TOKEN
        env["environment"]["cwd"] = "<RUN>"
        shell = root / "vendor/rulebook/tools/verify.py"
        if not shell.exists():
            out[name] = {"cli": (cli.returncode, env), "tool": None}
            continue
        tool = run_python(code, [str(shell), "--mode", "consumer", "--root", str(root)], cwd=run)
        report = parse(tool.stdout, code, run)
        out[name] = {"cli": (cli.returncode, env), "tool": (tool.returncode, report["status"], report.get("issues"))}
    return out


@pytest.fixture(scope="module")
def sides(tmp_path_factory: pytest.TempPathFactory) -> dict[str, dict[str, Any]]:
    pre_code = code_root_at(PRE_MOVE_COMMIT, tmp_path_factory.mktemp("s31-pre-code"), payload=True)
    return {"pre": _side(pre_code, tmp_path_factory.mktemp("s31-pre")),
            "post": _side(ROOT, tmp_path_factory.mktemp("s31-post"))}


@pytest.mark.parametrize("name", CONSUMERS)
@pytest.mark.history_parity
def test_story_3_1_uxui_verify_envelope_same_as_before_the_move(sides: dict[str, dict[str, Any]], name: str) -> None:
    pre_code, pre_env = sides["pre"][name]["cli"]
    post_code, post_env = sides["post"][name]["cli"]
    assert pre_env["status"] == "PASS" and pre_code == 0, json.dumps(pre_env)[:2000]
    assert not set(ADDED_FIELDS) & set(pre_env)
    assert set(ADDED_FIELDS) <= set(post_env)  # the CLI prints sorted keys (`kernel.jsonio`)
    # The pre-story `projectRoot` is an absolute path in the OS spelling (backslashes on Windows).
    assert pre_env[PROJECT_ROOT_FIELD].replace(os.sep, "/") == f"<RUN>/staged/{name}" and post_env[PROJECT_ROOT_FIELD] is None
    pre_env = {**pre_env, PROJECT_ROOT_FIELD: None}
    # Story 2.12: the staged consumers carry a Lock pinning `vendor/rulebook` (both sides read it, `_side` checks);
    # Story 3.3 (AD-4): that Runtime is this CLI's own payload, so its trust level is `local-dev` (`catalog` on a
    # release commit, whose Trust catalog lists the payload digest).
    assert post_env["runtimeTrust"] == own_payload_trust()
    assert pre_env["runtimeRoot"] == post_env["runtimeRoot"] == RUNTIME_TOKEN
    trimmed = {k: v for k, v in post_env.items() if k not in ADDED_FIELDS}
    support = dict(trimmed["support"])
    assert support.pop(JSX_SUPPORT_KEY) == "supported" and pre_env["support"][ALPHA1_JSX_SUPPORT_KEY] == "UNSUPPORTED"
    trimmed["support"] = {**support, ALPHA1_JSX_SUPPORT_KEY: "UNSUPPORTED"}
    assert post_code == pre_code
    assert list(trimmed) == list(pre_env)
    assert trimmed == pre_env


@pytest.mark.parametrize("name", CONSUMERS)
@pytest.mark.history_parity
def test_story_3_1_tools_verify_consumer_same_exit_code_and_issues(sides: dict[str, dict[str, Any]], name: str) -> None:
    # Story 3.2: the shell PASSed before the move; the Runtime no longer ships it, so it cannot run any more.
    assert sides["pre"][name]["tool"][0] == 0
    assert sides["post"][name]["tool"] is None
