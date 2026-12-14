"""Story 5.1 (FR-53; AD-9): the v2 config schema, its key kinds and the defaults module.

Every key of the schema declares exactly one of the four kinds with the reason it never loses an Issue; Check and
adapter parameters declare a stricter direction, the other kinds do not; every key has a default in
`config.CONFIG_KEY_DEFAULTS`; no key sets a threshold of unchecked files; the alpha.1 shape of `adapters` is kept.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pytest

from tests.config.helpers import DIRECTION, KIND, KINDS, WHY, alpha1_config, schema_keys
from uxui_cli.config import (CONFIG_KEY_DEFAULTS, CONFIG_PATHS_FIELD, DEFAULT_CLASS_MERGE_FUNCTIONS,
                             FRAMEWORK_TEST_STORY_GLOBS, check_config, load_schema)
from uxui_cli.kernel import UxuiError

ROOT = Path(__file__).resolve().parents[2]
NEW_KEYS = ("scopes", "paths", "projectRules", "adapterOptions", "checks", "excludeGlobs")
PATH_KEYS = ("root", "baseline", "tokenBridge", "exceptions", "performanceBudget", "supportMatrix")
LEGACY_REFS = ("performanceBudgetRef", "supportMatrixRef", "exceptionRegisterRef")
# Keys an item of an array must declare: they identify the item, so they have no default.
ITEM_IDENTITY_KEYS = frozenset({"scopes[].name", "projectRules[].path", "projectRules[].section",
                                "projectRules[].summary"})
DIRECTIONS = frozenset({"min", "max", "subset", "superset"})
# Names a key setting a threshold or ratio of unchecked files would carry (AD-9: there is none).
THRESHOLD_NAME = re.compile(r"(?i)uncovered|unchecked|coverage|ratio(?![a-z])|percent|threshold|tolerance")


@pytest.fixture(scope="module")
def schema() -> dict[str, Any]:
    return load_schema(2)


def _invalid(cfg: dict[str, Any]) -> UxuiError:
    with pytest.raises(UxuiError) as info:
        check_config(cfg)
    assert info.value.reason_code == "CONFIG_INVALID"
    return info.value


def test_story_5_1_schema_adds_the_new_keys_and_keeps_schema_version_2(schema: dict[str, Any]) -> None:
    props = schema["properties"]
    for key in (*NEW_KEYS, "verify", "lifecycle"):
        assert key in props, key
    assert set(props["paths"]["properties"]) == set(PATH_KEYS)
    assert props["schemaVersion"] == {**props["schemaVersion"], "const": 2}
    assert "workers" in props["verify"]["properties"]
    assert "backupRetention" in props["lifecycle"]["properties"]
    assert props["adapterOptions"]["properties"]["jsx"]["properties"]["classMergeFunctions"][DIRECTION] == "superset"
    assert props["adapterOptions"]["properties"]["tailwind"]["properties"]["configPath"][DIRECTION] == "superset"


def test_story_5_1_every_schema_key_declares_one_kind_and_why(schema: dict[str, Any]) -> None:
    keys = list(schema_keys(schema))
    assert len(keys) > 60
    for path, sub, _ in keys:
        assert sub.get(KIND) in KINDS, f"{path}: no kind"
        assert isinstance(sub.get(WHY), str) and sub[WHY].strip(), f"{path}: no reason"
        leaf = "properties" not in sub and "patternProperties" not in sub
        if sub[KIND] == "parameter" and leaf:
            assert sub.get(DIRECTION) in DIRECTIONS, f"{path}: parameter without a stricter direction"
        if sub[KIND] != "parameter":
            assert DIRECTION not in sub, f"{path}: only parameters declare a direction"


def test_story_5_1_kind_walker_fails_on_a_key_without_kind(schema: dict[str, Any]) -> None:
    broken = {**schema, "properties": {**schema["properties"], "newKey": {"type": "string"}}}
    missing = [path for path, sub, _ in schema_keys(broken) if sub.get(KIND) not in KINDS]
    assert missing == ["newKey"]


def test_story_5_1_ad9_kinds_of_the_named_keys(schema: dict[str, Any]) -> None:
    kinds = {path: sub[KIND] for path, sub, _ in schema_keys(schema)}
    for key in ("sourceRoots", "generatedRoots", "scopes[].sourceRoots", "scopes[].inScope", "adapters",
                "scopes[].adapters", "excludeGlobs", "scopes[].excludeGlobs"):
        assert kinds[key] == "scope", key
    assert kinds["checks.*.enabled"] == "gap"
    assert kinds["adapterOptions.jsx.classMergeFunctions"] == kinds["adapterOptions.tailwind.configPath"] == "parameter"
    for key in ("verify.timeoutSeconds", "verify.gitTimeoutSeconds", "verify.workers", "projectRules", "tier",
                "platform", "profiles", "scopes[].profiles", "agentIntegration.hosts", "agentIntegration.channel",
                *(f"paths.{k}" for k in PATH_KEYS)):
        assert kinds[key] == "operational", key


def test_story_5_1_every_schema_key_has_a_default(schema: dict[str, Any]) -> None:
    paths = {path for path, _, _ in schema_keys(schema)}
    missing = sorted(paths - set(CONFIG_KEY_DEFAULTS) - ITEM_IDENTITY_KEYS)
    assert not missing, missing
    assert not set(CONFIG_KEY_DEFAULTS) - paths, "defaults of keys the schema does not have"
    assert CONFIG_KEY_DEFAULTS["profiles"] == CONFIG_KEY_DEFAULTS["scopes[].profiles"] == []
    assert CONFIG_KEY_DEFAULTS["adapterOptions.jsx.classMergeFunctions"] == list(DEFAULT_CLASS_MERGE_FUNCTIONS)
    assert set(DEFAULT_CLASS_MERGE_FUNCTIONS) == {"cn", "cva", "clsx", "twMerge"}


def test_story_5_1_no_key_sets_a_threshold_of_unchecked_files(schema: dict[str, Any]) -> None:
    named = [path for path, _, _ in schema_keys(schema) if THRESHOLD_NAME.search(path)]
    assert named == []


def test_story_5_1_test_and_story_globs_are_defaults_not_key_values() -> None:
    assert FRAMEWORK_TEST_STORY_GLOBS == ("**/*.test.*", "**/*.spec.*", "**/*.stories.*", "**/__tests__/**")
    assert CONFIG_KEY_DEFAULTS["excludeGlobs"] == CONFIG_KEY_DEFAULTS["scopes[].excludeGlobs"] == []


def test_story_5_1_adapters_keeps_the_alpha1_array_type_and_an_object_is_config_invalid() -> None:
    cfg = alpha1_config()
    err = _invalid({**cfg, "adapters": {"jsx": {"classMergeFunctions": ["tw"]}}})
    assert "/adapters" in err.fields[CONFIG_PATHS_FIELD]
    scoped = {**cfg, "scopes": [{"name": "web", "sourceRoots": ["src"], "adapters": {"css-html": {}}}]}
    assert "/scopes/0/adapters" in _invalid(scoped).fields[CONFIG_PATHS_FIELD]
    ok = {**cfg, "scopes": [{"name": "web", "sourceRoots": ["src"], "adapters": ["css-html"]}],
          "adapterOptions": {"jsx": {"classMergeFunctions": ["tw"]}, "tailwind": {"configPath": "tw.config.js"}}}
    assert check_config(ok) is ok


@pytest.mark.parametrize("key", ["tokenBridge", "baseline", "mcp"])
def test_story_5_1_no_root_token_bridge_baseline_or_mcp_key(key: str) -> None:
    err = _invalid({**alpha1_config(), key: "x.json"})
    assert err.fields[CONFIG_PATHS_FIELD] == [f"/{key}"]


def test_story_5_1_mcp_server_parameters_are_not_config_keys(schema: dict[str, Any]) -> None:
    mcp = schema["properties"]["agentIntegration"]["properties"]["mcp"]
    assert set(mcp["properties"]) == {"enabled", "mode"} and mcp["additionalProperties"] is False
    cfg = alpha1_config()
    cfg["agentIntegration"]["mcp"]["maxLineBytes"] = 1024
    assert "/agentIntegration/mcp/maxLineBytes" in _invalid(cfg).fields[CONFIG_PATHS_FIELD]


def test_story_5_1_profiles_is_operational_and_every_schema_value_loads(schema: dict[str, Any]) -> None:
    names = sorted(p.stem for p in (ROOT / "profiles").glob("*.md"))
    assert sorted(schema["properties"]["profiles"]["items"]["enum"]) == names
    assert schema["properties"]["scopes"]["items"]["properties"]["profiles"]["items"]["enum"] == \
        schema["properties"]["profiles"]["items"]["enum"]
    for value in ([], names, [names[0]]):
        cfg = {**alpha1_config(), "profiles": value}
        assert check_config(cfg) is cfg
    assert "/profiles/0" in _invalid({**alpha1_config(), "profiles": ["unknown"]}).fields[CONFIG_PATHS_FIELD]


def test_story_5_1_checks_enabled_false_is_accepted_never_config_invalid() -> None:
    # Story 5.5 (FR-54): `enabled: false` now needs `reason` and `replacedBy` (tests/config/test_check_parameters.py).
    off = {"enabled": False, "reason": "covered by the repo's ESLint rule", "replacedBy": "pnpm lint"}
    cfg = {**alpha1_config(), "checks": {"css-design-values": off}}
    assert check_config(cfg) is cfg


def test_story_5_1_ref_keys_left_required(schema: dict[str, Any]) -> None:
    assert not set(LEGACY_REFS) & set(schema["required"])
    assert "rulebookVersion" not in schema["required"]
