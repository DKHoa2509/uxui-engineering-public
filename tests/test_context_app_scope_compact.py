"""Story 9.4 AC 5 (FR-27; AD-1, AD-5, AD-9): `config` / `detectedStack` / `appScopeProfiles` cut per App scope.

Fixture (`tests.app_scope_repos.monorepo_app_scope_repo`): a monorepo with the 9 UI apps of the target repo, one
workspace and one App scope each, Profile `saas-erp-crm`. For every Skill default Task hint, with and without
`--app-scope`: the Envelope is <= 8 KB; every field and every key of `config` / `detectedStack` stays in place, only
the values listing something per App scope are cut: with `--app-scope` to that App scope's entries; without it
`config.scopes` keeps name, Profiles and `uiFileCount` per App scope, the other per App scope lists keep names, the
source root lists are emptied. `uiFileCount` is `config.select_ui_files`, the selection `verify` applies. `--full`
gives everything whole; an alpha.1 config (no `scopes`) gets it unchanged by default.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

import uxui_cli.main as cli_main
from tests.app_scope_repos import MONOREPO_APPS, enterprise_fixture, monorepo_app_scope_repo, read_config, release_repo
from tests.rules import quality
from uxui_cli.config import select_ui_files
from uxui_cli.context import detect_stack

ROOT = Path(__file__).resolve().parents[1]
CONTRACT_FILE = ROOT / "workflows/workflow-contracts.json"
PROFILE = "saas-erp-crm"
MAX_ENVELOPE_BYTES = 8 * 1024  # [ASSUMPTION: 8 KB] of the story, UTF-8 bytes of one Envelope
PATH_ROOM = 256  # bytes left for a project path longer than this machine's temp directory (macOS runners have long ones)
MIN_APP_SCOPES = 9  # the 9 UI apps of the target repo (research/target-repo.md 2.2)
# Keys whose values list something per App scope (cut by default); every other key keeps its value.
CUT_CONFIG_KEYS = ("scopes", "sourceRoots")
CUT_STACK_KEYS = ("appScopes", "unsupportedExtensions", "workspaces", "suggestedSourceRoots")
HINTS = sorted({d.task_hint for d in quality.skill_defaults(quality.load_json(CONTRACT_FILE))})


@pytest.fixture(scope="module")
def enterprise(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return enterprise_fixture(tmp_path_factory)


@pytest.fixture(scope="module")
def monorepo(enterprise: Path, tmp_path_factory: pytest.TempPathFactory) -> Path:
    return monorepo_app_scope_repo(enterprise, tmp_path_factory.mktemp("mono") / "repo", profiles=(PROFILE,))


def _context(capsys: pytest.CaptureFixture[str], repo: Path, *argv: str) -> tuple[bytes, dict[str, Any]]:
    code = cli_main.main(["context", "--project", str(repo), *argv, "--json"])
    out = capsys.readouterr().out
    assert code == 0, out
    env: dict[str, Any] = json.loads(out)
    return out.encode("utf-8"), env


def _expected_counts(repo: Path) -> dict[str, int]:
    paths = [p.relative_to(repo).as_posix() for p in repo.rglob("*") if p.is_file() and ".git" not in p.parts]
    sel = select_ui_files(paths, read_config(repo), trusted_lock=True)
    return {s.scope.name: len(s.files) for s in sel.scopes}


def test_story_9_4_fixture_has_nine_app_scopes(monorepo: Path) -> None:
    names = [s["name"] for s in read_config(monorepo)["scopes"]]
    assert len(names) >= MIN_APP_SCOPES and names == list(MONOREPO_APPS)
    assert [s["name"] for s in detect_stack(monorepo)["appScopes"]] == sorted(MONOREPO_APPS)


def _runs() -> list[tuple[str, ...]]:
    return [("--task", t) if a is None else ("--task", t, "--app-scope", a) for t in HINTS for a in (None, *MONOREPO_APPS)]


def test_story_9_4_app_scope_context_fits_8_kb_and_cuts_per_app_scope_values(
    monorepo: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    _, full = _context(capsys, monorepo, "--full")
    cfg, stack = full["config"], full["detectedStack"]
    assert cfg == read_config(monorepo) and stack == detect_stack(monorepo)
    counts = _expected_counts(monorepo)
    assert len(counts) == MIN_APP_SCOPES and all(n > 0 for n in counts.values()), counts
    over: list[str] = []
    sizes: list[int] = []
    for extra in _runs():
        app_scope = extra[3] if len(extra) > 2 else None
        raw, env = _context(capsys, monorepo, *extra)
        sizes.append(len(raw))
        if len(raw) + PATH_ROOM > MAX_ENVELOPE_BYTES:
            over.append(f"{extra}: {len(raw)} bytes")
        assert [k for k in env if k in full] == [k for k in full if k in env] == list(full), extra  # keys keep place
        assert list(env["config"]) == list(cfg) and list(env["detectedStack"]) == list(stack), extra
        assert {k: v for k, v in env["config"].items() if k not in CUT_CONFIG_KEYS} == \
            {k: v for k, v in cfg.items() if k not in CUT_CONFIG_KEYS}, extra
        assert {k: v for k, v in env["detectedStack"].items() if k not in CUT_STACK_KEYS} == \
            {k: v for k, v in stack.items() if k not in CUT_STACK_KEYS}, extra
        if app_scope is None:
            assert env["appScopeDetail"] == "summary"
            assert env["config"]["scopes"] == [
                {"name": n, "profiles": [PROFILE], "uiFileCount": counts[n]} for n in MONOREPO_APPS]
            assert env["config"]["sourceRoots"] == [] and env["detectedStack"]["suggestedSourceRoots"] == []
            assert env["detectedStack"]["appScopes"] == [s["name"] for s in stack["appScopes"]]
            assert env["detectedStack"]["workspaces"] == [w["name"] for w in stack["workspaces"]]
            assert env["appScopeProfiles"] == [r["name"] for r in full["appScopeProfiles"]]
            assert env["detectedStack"]["unsupportedExtensions"] == stack["unsupportedExtensions"]
        else:
            roots = [f"apps/{app_scope}/src"]
            assert env["appScopeDetail"] == "app-scope"
            assert env["config"]["scopes"] == [s for s in cfg["scopes"] if s["name"] == app_scope]
            assert env["config"]["sourceRoots"] == roots == env["detectedStack"]["suggestedSourceRoots"]
            assert env["detectedStack"]["appScopes"] == [s for s in stack["appScopes"] if s["name"] == app_scope]
            assert env["detectedStack"]["workspaces"] == [{"name": app_scope, "path": f"apps/{app_scope}"}]
            assert env["appScopeProfiles"] == [r for r in full["appScopeProfiles"] if r["name"] == app_scope]
            assert set(env["detectedStack"]["unsupportedExtensions"]) <= {app_scope}
    print(f"9-App-scope Envelope bytes: min {min(sizes)}, max {max(sizes)}")
    assert over == [], f"Envelopes over {MAX_ENVELOPE_BYTES} bytes: {over}"


def test_story_9_4_full_flag_keeps_config_and_stack_whole_with_app_scope(
    monorepo: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    _, env = _context(capsys, monorepo, "--app-scope", MONOREPO_APPS[0], "--full")
    assert env["config"] == read_config(monorepo) and env["detectedStack"] == detect_stack(monorepo)
    assert "appScopeDetail" not in env and all(isinstance(r, dict) for r in env["appScopeProfiles"])


def test_story_9_4_alpha1_single_scope_config_and_stack_unchanged_by_default(
    enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    repo = release_repo(enterprise, tmp_path / "single")
    assert "scopes" not in read_config(repo)
    _, summary = _context(capsys, repo, "--task", "table")
    _, full = _context(capsys, repo, "--task", "table", "--full")
    assert summary["config"] == full["config"] == read_config(repo)
    assert summary["detectedStack"] == full["detectedStack"] == detect_stack(repo)


def test_story_9_4_context_counts_ui_files_without_importing_verify() -> None:
    source = (ROOT / "uxui_cli/context/scope_trim.py").read_text(encoding="utf-8")
    assert "select_ui_files" in source and "verify" not in [
        line.split()[1].lstrip(".").split(".")[0] for line in source.splitlines() if line.startswith("from ")]
