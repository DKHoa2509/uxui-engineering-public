"""Story 7.5b (FR-51, FR-52, FR-57; AD-5, AD-14): a repo using the Token bridge never gets `PASS`, approved and with
every role mapped; the only way to `PASS` is to move to the Framework's `--ds-*` tokens.

Fixture: the «đủ vai trò» bridge of Story 7.3a (themes `light` `:root`, `dark` `.dark`, approved) on the Reference
consumer `enterprise` (App scope `web` = `src`), config at the project root, a git root and a Lock, and a Baseline
recorded then shrunk to empty after its Issue was fixed (`uxui baseline --apply`).
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tests.app_scope_repos import git_commit_all
from tests.baseline_filter_fixtures import baseline, entries, run
from tests.contrast_fixtures import THEMES, TOKEN_DIR, TOKENS_CSS
from tests.test_verify_jsx_run import _release_ready, enterprise  # noqa: F401  (module fixture)
from tests.token_bridge_fixtures import BRIDGE_REL, bridged_project, full_bridge_doc, tsx_each
from uxui_cli.tokens import bridge_digest, export_files, token_set_from_dir
from uxui_cli.verify import TOKEN_CONTRAST_CHECK_ID

FILES = {"src/a.tsx": tsx_each("bg-primary", "text-chart-1")}  # Story 7.3a: `--ring` is not used in File UI
PAIRS_PER_THEME = 103
RING = "--ring"
RING_PAIRS = 18  # pairs of the contrast-pairs file reading `--ring`'s roles, both themes
RAW_CSS = ".x { color: #ff0000; }\n"


def _bridged(enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> Path:  # noqa: F811
    repo = bridged_project(enterprise, tmp_path, {**FILES, "src/fix.css": RAW_CSS}, full_bridge_doc())
    _release_ready(repo)
    assert baseline(capsys, repo, "--apply")[0] == 0 and entries(repo)
    (repo / "src" / "fix.css").write_text(".x { margin: 0; }\n", encoding="utf-8")
    assert baseline(capsys, repo, "--apply")[0] == 0 and entries(repo) == []  # shrunk to empty
    return repo


def _bridge(repo: Path) -> dict[str, Any]:
    doc: dict[str, Any] = json.loads((repo / BRIDGE_REL).read_text(encoding="utf-8"))
    return doc


def _write(repo: Path, doc: dict[str, Any], *, approve: bool) -> None:
    if approve:
        doc = {**doc, "approvedDigest": bridge_digest(doc)}
    (repo / BRIDGE_REL).write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")


def _gaps(env: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {g["code"]: g for g in env["conformanceGaps"]}


def test_story_7_5b_ac1_approved_full_bridge_is_never_pass(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:  # noqa: F811
    repo = _bridged(enterprise, tmp_path, capsys)
    for argv, exit_code in ((("--scope", "full"), 0), (("--release",), 1)):
        code, env = run(capsys, repo, *argv)
        assert (env["status"], code, env["reasonCode"]) == ("NO_NEW_ISSUES", exit_code, "TOKEN_BRIDGE_ACTIVE"), env
        assert env["conformanceGaps"] == [{"code": "TOKEN_BRIDGE_ACTIVE", "count": env["bridgedTokenUsageCount"]}]
        assert env["bridgedTokenUsageCount"] > 0
        assert (env["contrastPairsEvaluated"], env["contrastPairsNotEvaluated"]) == (2 * PAIRS_PER_THEME, 0)
        assert env["classContrastNotEvaluated"] == 0 and env["issues"] == []
        assert isinstance(env["rulesNotStaticallyChecked"], int)


@pytest.mark.parametrize("variant", ["reviewer-equals-owner", "approval-stale", "ring-unmapped", "dark-undeclared"])
def test_story_7_5b_ac1_bridge_variants_are_never_pass(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], variant: str) -> None:  # noqa: F811
    repo = _bridged(enterprise, tmp_path, capsys)
    doc = _bridge(repo)
    if variant == "reviewer-equals-owner":
        _write(repo, {**doc, "reviewer": doc["owner"]}, approve=False)
    elif variant == "approval-stale":  # a variable the token source gives in both themes
        with (repo / TOKENS_CSS).open("a", encoding="utf-8") as css:
            css.write("".join(f"{sel} {{ --extra-ink: var(--foreground); }}\n" for sel in THEMES.values()))
        _write(repo, {**doc, "mappings": {**doc["mappings"], "--extra-ink": "semantic.color.text.primary"}},
               approve=False)
    elif variant == "ring-unmapped":
        _write(repo, {**doc, "mappings": {k: v for k, v in doc["mappings"].items() if k != RING}}, approve=True)
    else:
        _write(repo, {**doc, "themes": {k: v for k, v in doc["themes"].items() if k != "dark"}}, approve=True)
    code, env = run(capsys, repo)
    gaps = _gaps(env)
    if variant in ("reviewer-equals-owner", "approval-stale"):
        assert (env["status"], env["reasonCode"]) == ("NO_NEW_ISSUES", "TOKEN_BRIDGE_UNAPPROVED"), env
        assert gaps["TOKEN_BRIDGE_UNAPPROVED"] == {"code": "TOKEN_BRIDGE_UNAPPROVED", "count": 1, "detail": variant}
        assert set(gaps) == {"TOKEN_BRIDGE_UNAPPROVED", "TOKEN_BRIDGE_ACTIVE"}
        assert run(capsys, repo, "--release")[0] == 1
    elif variant == "ring-unmapped":
        assert env["status"] == "PARTIAL" and "TOKEN_ROLE_UNMAPPED" in env["reasonCodes"], env
        assert env["contrastPairsNotEvaluated"] == RING_PAIRS
    else:
        assert env["status"] == "PARTIAL" and "TOKEN_THEME_UNDECLARED" in env["reasonCodes"], env


def test_story_7_5b_ac1_only_framework_tokens_reach_pass(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:  # noqa: F811
    repo = _bridged(enterprise, tmp_path, capsys)
    # The Token bridge file stays but maps nothing; the repo's own token file goes with the move to `--ds-*`.
    _write(repo, {**_bridge(repo), "mappings": {}, "scopes": [], "tokenSources": []}, approve=True)
    (repo / TOKENS_CSS).unlink()
    [(preset_rel, preset_text)] = export_files(token_set_from_dir(TOKEN_DIR), "tailwind-v3", "src").items()
    (repo / preset_rel).write_text(preset_text, encoding="utf-8")
    (repo / "tailwind.config.js").write_text(f"module.exports = {{ presets: [require('./{preset_rel}')] }};\n",
                                             encoding="utf-8")
    (repo / "src" / "a.tsx").write_text(tsx_each("bg-action-primary-bg", "text-text-primary"), encoding="utf-8")
    for argv in (("--scope", "full"), ("--release",)):
        code, env = run(capsys, repo, *argv)
        assert (env["status"], code, env["conformanceGaps"]) == ("PASS", 0, []), env["issues"]
        assert (env["tokenBridgeInUse"], env["bridgedTokenUsageCount"]) == ([], 0)
        assert {"checkId": TOKEN_CONTRAST_CHECK_ID, "reason": "token-bridge-not-in-use"} in env["checksNotApplicable"]


def test_story_7_5b_ac2_changed_scope_without_bridged_use_is_still_bridge_active(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:  # noqa: F811
    repo = _bridged(enterprise, tmp_path, capsys)
    git_commit_all(repo)
    (repo / "src" / "fix.css").write_text(".x { margin: 0; padding: 0; }\n", encoding="utf-8")
    code, env = run(capsys, repo, "--scope", "changed")
    assert env["changedFiles"] == ["src/fix.css"] and env["status"] == "NO_NEW_ISSUES", env
    assert _gaps(env)["TOKEN_BRIDGE_ACTIVE"]["count"] == 1
