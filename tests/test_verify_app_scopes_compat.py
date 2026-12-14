"""Story 5.4 (FR-53; AD-5, AD-9): per-App-scope verify keeps R1 results and runs on a Story 5.3 seed.

- Both Reference consumers (alpha.1 configs: one implicit App scope, `sourceRoots ["src"]`, `generatedRoots
  ["vendor"]`, `adapters ["css-html"]`) keep their status; the Envelope only gains the Story 5.4 fields (the R1
  Envelopes of 2a4c6ad were compared field by field when this story landed).
- A `.tsx`-only app seeded by `init` (root `adapters: []`, its App scope `inScope: false`) is no longer
  `CONFIG_INVALID`: nothing is checked (`NOT_RUN` / `NO_SUPPORTED_FILES`, exit 3) and every File UI is counted in
  `uncoveredUiFileCount`.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tests.app_scope_repos import ROOT, scope_excluded, verify
from tests.regression import build_fixtures
from uxui_cli.cli import main

STORY_5_4_FIELDS = ("appScope", "appScopes", "outOfScopeAppScopes", "uncoveredUiFileCount", "detectedProfiles",
                    "profileDetection")
IMPLICIT_APP_SCOPE = "default"


@pytest.fixture(scope="module")
def fixtures(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return build_fixtures(ROOT, tmp_path_factory.mktemp("app-scopes-compat"))[1]


@pytest.mark.parametrize("consumer", ["enterprise", "marketing"])
@pytest.mark.parametrize("scope", [[], ["--scope", "full"]])
def test_ac_reference_consumers_keep_their_status(
        fixtures: Path, capsys: pytest.CaptureFixture[str], consumer: str, scope: list[str]) -> None:
    code, env = verify(capsys, fixtures / consumer, *scope)
    assert (code, env["status"], env["reasonCode"], env["conformanceGaps"]) == (0, "PASS", None, []), env
    assert all(k in env for k in STORY_5_4_FIELDS)
    assert (env["appScope"], env["outOfScopeAppScopes"], env["uncoveredUiFileCount"]) == (None, [], 0)
    [(name, app)] = env["appScopes"].items()
    assert (name, app["status"], app["inheritedFromRun"]) == (IMPLICIT_APP_SCOPE, "PASS", False)
    # Story 6.3: the JSX/TSX Source adapter also reads the consumers' `.js` files.
    assert sorted(app["checkedFiles"]) == sorted({"src/app.css", "src/index.html",
                                                  *[f for f in env["checkedFiles"] if f.endswith(".js")]})


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _seeded_shop(tmp_path: Path, ext: str) -> Path:
    repo = tmp_path / "shop"
    _write(repo / "package.json", json.dumps({"name": "shop", "dependencies": {"next": "^16.0.0", "react": "^19.2.3"}}))
    _write(repo / f"src/app/page{ext}", "export default function Page() { return <main /> }\n")
    _write(repo / f"src/components/Card{ext}", "export const Card = () => <div />\n")
    return repo


def test_story_6_2_tsx_only_seeded_repo_is_checked_by_the_jsx_source_adapter(
        tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _seeded_shop(tmp_path, ".tsx")
    assert main(["init", "--project", str(repo), "--agents", "claude", "--json", "--apply"]) == 0
    capsys.readouterr()
    cfg: dict[str, Any] = json.loads((repo / "design.config.json").read_text(encoding="utf-8"))
    [scope] = cfg["scopes"]
    assert cfg["adapters"] == ["jsx"] and scope.get("inScope", True)
    code, env = verify(capsys, repo)
    assert sorted(env["filesByAdapter"]["jsx"]) == ["src/app/page.tsx", "src/components/Card.tsx"], env
    assert env["unsupportedFiles"] == [] and env["uncoveredUiFileCount"] == 0 and env["status"] != "NOT_RUN"


def test_ac_vue_only_seeded_repo_runs_and_counts_every_file_ui(
        tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _seeded_shop(tmp_path, ".vue")  # Story 6.2: `.tsx` has a Source adapter now; `.vue` has none
    assert main(["init", "--project", str(repo), "--agents", "claude", "--json", "--apply"]) == 0
    capsys.readouterr()
    cfg: dict[str, Any] = json.loads((repo / "design.config.json").read_text(encoding="utf-8"))
    [scope] = cfg["scopes"]
    assert cfg["adapters"] == [] and scope["inScope"] is False
    code, env = verify(capsys, repo)
    assert (code, env["status"], env["reasonCode"]) == (3, "NOT_RUN", "NO_SUPPORTED_FILES"), env
    assert env["outOfScopeAppScopes"] == [scope["name"]] and env["appScopes"] == {}
    # A run decided before the engine keeps the R1 shape (no `conformanceGaps`); the count is still reported.
    assert env["uncoveredUiFileCount"] == 2 and scope_excluded(env) == []
