"""Story 5.3 (FR-24, FR-53; AD-6, AD-8, AD-9): `init` seeds App scopes, Profiles and Source adapters from the stack."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tests.fixtures.stack_monorepo import build_monorepo
from uxui_cli.cli import main
from uxui_cli.config import SOURCE_ADAPTER_SUFFIXES, load_schemas, validate_design_config
from uxui_cli.context import detect_stack, seed_config

CONFIG = "design.config.json"
CSS_HTML = "css-html"
JSX = "jsx"  # Story 6.2: the JSX/TSX Source adapter (Story 6.3) is in the suffix table, so `init` seeds it
WARNING = "SOURCE_ADAPTER_MISSING"


def _init(capsys: pytest.CaptureFixture[str], repo: Path, *flags: str) -> dict[str, Any]:
    code = main(["init", "--project", str(repo), "--agents", "claude", "--json", *flags])
    env: dict[str, Any] = json.loads(capsys.readouterr().out)
    assert code == 0, env
    return env


def _planned_config(env: dict[str, Any]) -> dict[str, Any]:
    lines = [ln[1:] for ln in env["configDiff"].splitlines() if ln.startswith("+") and not ln.startswith("+++")]
    cfg: dict[str, Any] = json.loads("\n".join(lines))
    return cfg


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _next_app(root: Path, *, css: bool, ext: str = ".tsx") -> Path:
    _write(root / "package.json", json.dumps({"name": "shop", "dependencies": {"next": "^16.0.0", "react": "^19.2.3"}}))
    _write(root / f"src/app/page{ext}", "export default function Page() { return <main /> }\n")
    _write(root / f"src/components/Card{ext}", "export const Card = () => <div />\n")
    if css:
        _write(root / "src/app/globals.css", ".card { padding: 1rem; }\n")
    return root


def _scope(cfg: dict[str, Any], name: str) -> dict[str, Any]:
    return next(s for s in cfg["scopes"] if s["name"] == name)


def test_story_5_3_monorepo_plan_has_one_app_scope_per_ui_workspace_built_by_context(
        tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = build_monorepo(tmp_path / "mono")
    env = _init(capsys, repo, "--dry-run")
    cfg = _planned_config(env)
    assert not (repo / CONFIG).exists()
    assert cfg["scopes"] == seed_config(detect_stack(repo))["config"]["scopes"]  # the `context` pure function's
    assert sorted(s["name"] for s in cfg["scopes"]) == ["site", "ui", "web"]  # no utils, no vendor sample
    for scope in cfg["scopes"]:
        assert scope["sourceRoots"] and all(isinstance(r, str) for r in scope["sourceRoots"])
        assert isinstance(scope["profiles"], list) and len(scope["profiles"]) == 1
        assert isinstance(scope["adapters"], list) and set(scope["adapters"]) <= set(SOURCE_ADAPTER_SUFFIXES)
    assert _scope(cfg, "web")["sourceRoots"] == ["apps/web/src"] and _scope(cfg, "web")["adapters"] == [CSS_HTML, JSX]
    assert validate_design_config(cfg, schemas=load_schemas()) == []


def test_story_5_3_seed_config_is_pure_and_takes_only_the_stack() -> None:
    stack = {"hasUi": True, "suggestedProfile": "ecommerce", "appScopes": [
        {"name": "pos", "sourceRoots": ["apps/pos/src"], "uiExtensions": {".vue": 3}, "unsupportedExtensions": [".vue"],
         "profileSignals": [{"profile": "mobile-pos"}]},
        {"name": "admin", "sourceRoots": ["apps/admin/src"], "uiExtensions": {".css": 1, ".vue": 2},
         "unsupportedExtensions": [".vue"], "profileSignals": []}]}
    seed = seed_config(stack)
    pos, admin = seed["config"]["scopes"]
    assert pos["profiles"] == ["mobile-pos"] and admin["profiles"] == ["ecommerce"]  # per App scope (TR-03)
    assert pos["inScope"] is False and pos["outOfScopeReason"] and pos["adapters"] == []
    assert admin["adapters"] == [CSS_HTML] and "inScope" not in admin
    assert seed["config"]["adapters"] == [CSS_HTML]  # root: in-scope App scopes only
    assert [w["appScope"] for w in seed["warnings"]] == ["pos", "admin"]
    # A stack without `suggestedGeneratedRoots` (no generated root exists) seeds none: verify refuses a missing one.
    assert seed_config({"hasUi": False}) == {"config": {"platform": "no-ui", "generatedRoots": []}, "warnings": []}


def test_story_5_3_vue_and_css_app_gets_the_css_adapter_and_a_missing_adapter_warning(
        tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _next_app(tmp_path / "shop", css=True, ext=".vue")  # Story 6.2: `.tsx` has a Source adapter now
    env = _init(capsys, repo, "--dry-run")
    cfg = _planned_config(env)
    (scope,) = cfg["scopes"]
    assert scope["adapters"] == [CSS_HTML] and scope.get("inScope", True)
    assert env["detectedStack"]["unsupportedExtensions"] == {scope["name"]: [".vue"]}
    (warning,) = [w for w in env["warnings"] if w["code"] == WARNING]
    assert warning["appScope"] == scope["name"] and warning["extensions"] == [".vue"] and warning["count"] == 2
    assert ".vue" in warning["message"] and "Source adapter" in warning["message"]


def test_story_6_2_tsx_and_css_app_gets_both_source_adapters_and_no_warning(
        tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    env = _init(capsys, _next_app(tmp_path / "shop", css=True), "--dry-run")
    (scope,) = _planned_config(env)["scopes"]
    assert scope["adapters"] == [CSS_HTML, JSX] and scope.get("inScope", True)
    assert [w for w in env.get("warnings", []) if w["code"] == WARNING] == []


def test_story_5_3_vue_only_app_scope_is_written_out_of_scope_with_a_reason(
        tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _next_app(tmp_path / "shop", css=False, ext=".vue")
    env = _init(capsys, repo, "--apply")
    cfg = json.loads((repo / CONFIG).read_text(encoding="utf-8"))
    (scope,) = cfg["scopes"]
    assert CSS_HTML not in scope["adapters"] and CSS_HTML not in cfg["adapters"]
    assert scope["inScope"] is False and scope["outOfScopeReason"]
    assert env["outOfScopeAppScopes"] == [scope["name"]]


def test_story_5_3_rerun_never_rewrites_the_seeded_config(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = build_monorepo(tmp_path / "mono")
    _init(capsys, repo, "--apply")
    before = (repo / CONFIG).read_bytes()
    _write(repo / "apps/site/src/app/globals.css", "main { margin: 0; }\n")  # the stack now proposes another config
    code = main(["init", "--project", str(repo), "--json", "--apply"])
    env = json.loads(capsys.readouterr().out)
    assert code == 0, env
    assert (repo / CONFIG).read_bytes() == before
    assert env["configDiff"] == "" and "warnings" not in env
    # read from the config on disk; Story 6.2: the `.tsx`-only `site` and `ui` are in scope with the `jsx` adapter
    assert env["outOfScopeAppScopes"] == []


def test_story_5_3_profile_flag_sets_the_profile_of_every_app_scope(
        tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = build_monorepo(tmp_path / "mono")
    cfg = _planned_config(_init(capsys, repo, "--dry-run", "--profile", "mobile-pos"))
    assert cfg["profiles"] == ["mobile-pos"] and {tuple(s["profiles"]) for s in cfg["scopes"]} == {("mobile-pos",)}


def test_story_5_3_out_of_scope_reason_is_an_operational_schema_key(tmp_path: Path) -> None:
    cfg = seed_config(detect_stack(build_monorepo(tmp_path / "mono")))["config"]
    full = {**json.loads((Path(__file__).parents[1] / "config/fixtures/alpha1-init.design.config.json").read_text()),
            **cfg, "schemaVersion": 2}
    for key in ("rulebookVersion", "packagePath", "packageManifestSha256"):
        full.pop(key, None)
    schemas = load_schemas()
    assert validate_design_config(full, schemas=schemas) == []
    item = schemas[2]["properties"]["scopes"]["items"]["properties"]["outOfScopeReason"]
    assert item["x-uxui-kind"] == "operational"
    full["scopes"][0]["outOfScopeReason"] = ""
    assert validate_design_config(full, schemas=schemas) != []


def test_story_5_3_a_project_root_source_root_is_seeded_as_the_default_root() -> None:
    stack = {"hasUi": True, "suggestedProfile": "saas-erp-crm", "appScopes": [
        {"name": "default", "sourceRoots": ["."], "uiExtensions": {".css": 1}, "unsupportedExtensions": [],
         "profileSignals": []}]}
    cfg = seed_config(stack)["config"]
    assert cfg["scopes"][0]["sourceRoots"] == ["src"] and cfg["sourceRoots"] == ["src"]  # never holds `vendor`
