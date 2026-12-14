"""Story 5.1 (FR-53; AD-9, AD-22): loading `design.config.json` — App scopes, `paths` and its alpha.1 names,
`CONFIG_INVALID` with the JSON Pointers of the keys in error, in-memory conversion only."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import pytest

from tests.config.helpers import ALPHA1_INIT, alpha1_config
from uxui_cli.config import (CONFIG_PATHS_FIELD, IMPLICIT_APP_SCOPE_NAME, app_scopes, check_config, config_path,
                             config_paths, convert_config, load_schemas)
from uxui_cli.kernel import UxuiError

ROOT = Path(__file__).resolve().parents[2]
REFERENCE_CONSUMERS = (ROOT / "consumers" / "enterprise", ROOT / "consumers" / "marketing")


def _invalid(cfg: Any) -> UxuiError:
    with pytest.raises(UxuiError) as info:
        convert_config(cfg)
    assert info.value.reason_code == "CONFIG_INVALID"
    return info.value


def _without_refs(cfg: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in cfg.items() if not k.endswith("Ref") and k != "rulebookVersion"}


def test_story_5_1_config_without_ref_keys_loads_with_paths_or_defaults() -> None:
    bare = _without_refs(alpha1_config())
    assert convert_config(bare)[0]["schemaVersion"] == 2
    assert config_paths(bare) == {
        "exceptions": "governance/exceptions.json", "performanceBudget": "testing/performance-budget.json",
        "supportMatrix": "testing/support-matrix.json", "baseline": "governance/uxui-baseline.json",
        "tokenBridge": "governance/token-bridge.json"}
    moved = {**bare, "paths": {"root": "docs/uxui", "exceptions": "gov/exc.json"}}
    convert_config(moved)
    assert config_path(moved, "exceptions") == "gov/exc.json"
    assert config_path(moved, "supportMatrix") == "docs/uxui/testing/support-matrix.json"
    assert config_path(moved, "baseline") == "docs/uxui/governance/uxui-baseline.json"


def test_story_5_1_ref_names_are_read_as_paths_keys() -> None:
    cfg = {**alpha1_config(), "exceptionRegisterRef": "a/exc.json"}
    assert config_path(cfg, "exceptions") == "a/exc.json"
    same = {**cfg, "paths": {"exceptions": "./a/exc.json"}}
    convert_config(same)


def test_story_5_1_ref_and_paths_key_with_different_values_is_config_invalid_naming_both() -> None:
    cfg = {**alpha1_config(), "paths": {"exceptions": "b/exc.json", "supportMatrix": "testing/support-matrix.json"}}
    err = _invalid(cfg)
    assert err.fields[CONFIG_PATHS_FIELD] == ["/exceptionRegisterRef", "/paths/exceptions"]


@pytest.mark.parametrize("consumer", REFERENCE_CONSUMERS, ids=lambda p: p.name)
def test_story_5_1_reference_consumers_load_and_their_files_do_not_change(consumer: Path) -> None:
    path = consumer / "design.config.json"
    before = hashlib.sha256(path.read_bytes()).hexdigest()
    cfg = json.loads(path.read_text(encoding="utf-8"))
    convert_config(cfg, schemas=load_schemas())
    assert config_path(cfg, "exceptions") == cfg["exceptionRegisterRef"]
    assert hashlib.sha256(path.read_bytes()).hexdigest() == before


def test_story_5_1_scope_keys_win_over_root_keys_and_undeclared_ones_inherit() -> None:
    cfg = {**alpha1_config(), "excludeGlobs": ["**/*.gen.tsx"], "scopes": [
        {"name": "web", "sourceRoots": ["apps/web"], "profiles": ["ecommerce"], "adapters": [], "inScope": False,
         "excludeGlobs": []},
        {"name": "admin", "sourceRoots": ["./apps/admin/"]}]}
    check_config(cfg)
    web, admin = app_scopes(cfg)
    assert (web.name, web.source_roots, web.profiles, web.adapters, web.in_scope, web.exclude_globs, web.index) == (
        "web", ("apps/web",), ("ecommerce",), (), False, (), 0)
    assert (admin.source_roots, admin.profiles, admin.adapters, admin.in_scope, admin.exclude_globs) == (
        ("apps/admin",), ("saas-erp-crm",), ("css-html",), True, ("**/*.gen.tsx",))
    no_root = {k: v for k, v in cfg.items() if k != "excludeGlobs"}
    assert app_scopes(no_root)[1].exclude_globs == ()  # then the defaults module


def test_story_5_1_scope_has_profiles_not_profile() -> None:
    cfg = {**alpha1_config(), "scopes": [{"name": "web", "sourceRoots": ["src"], "profile": "ecommerce"}]}
    assert "/scopes/0/profile" in _invalid(cfg).fields[CONFIG_PATHS_FIELD]


def test_story_5_1_alpha1_config_is_one_implicit_scope_in_memory_only() -> None:
    before = ALPHA1_INIT.read_bytes()
    cfg = alpha1_config()
    converted, _ = convert_config(cfg)
    (scope,) = app_scopes(converted)
    assert (scope.name, scope.source_roots, scope.profiles, scope.adapters, scope.in_scope, scope.index) == (
        IMPLICIT_APP_SCOPE_NAME, ("src",), ("saas-erp-crm",), ("css-html",), True, None)
    assert cfg == alpha1_config() and ALPHA1_INIT.read_bytes() == before


@pytest.mark.parametrize("value", [[1, 2], "design", 3, None], ids=["array", "string", "number", "null"])
def test_story_5_1_non_object_config_is_config_invalid(value: Any) -> None:
    _invalid(value)


def test_story_5_1_schema_error_names_the_json_pointer() -> None:
    cfg = alpha1_config()
    del cfg["owner"]
    cfg["verify"] = {"timeoutSeconds": 0}
    assert _invalid(cfg).fields[CONFIG_PATHS_FIELD] == ["/owner", "/verify/timeoutSeconds"]


def test_story_5_1_two_scopes_with_one_name_or_one_source_root_are_config_invalid() -> None:
    names = {**alpha1_config(), "scopes": [{"name": "web", "sourceRoots": ["a"]}, {"name": "web", "sourceRoots": ["b"]}]}
    assert _invalid(names).fields[CONFIG_PATHS_FIELD] == ["/scopes/0/name", "/scopes/1/name"]
    roots = {**alpha1_config(), "scopes": [{"name": "a", "sourceRoots": ["x", "apps/app-01"]},
                                           {"name": "b", "sourceRoots": ["./apps/app-01/"]}]}
    assert _invalid(roots).fields[CONFIG_PATHS_FIELD] == ["/scopes/0/sourceRoots/1", "/scopes/1/sourceRoots/0"]
