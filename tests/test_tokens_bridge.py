"""Story 7.1a (FR-51; AD-14, AD-22): the Token bridge format in `tokens` (pure; no file of a Consumer repo read).

- AC 1: the schema has a version; effective mapping = root `mappings` overlaid by `scopes[i].mappings`; in use when
  non-empty; the content digest covers exactly `mappings`, `scopes`, `tokenSources`, `themes`, `density`, ignores key
  order and changes with any added, edited or removed entry of any of them.
- AC 2: keys outside the schema, primitives, unknown roles, prefixless paths and non-`.css` `tokenSources` are
  `TOKEN_BRIDGE_INVALID` (kernel enum: `run`, `ERROR`, exit 2) with every entry listed.
- AC 3: `approval_problems` gives the `detail` items in their fixed order.
"""
from __future__ import annotations

import copy
from pathlib import Path
from typing import Any

import pytest

from uxui_cli.kernel import EXIT_INVALID, InvalidError, Level, Status, reason
from uxui_cli.tokens import (APPROVAL_DETAILS, TOKEN_BRIDGE_INVALID, approval_problems, bridge_digest, framework_roles,
                             load_token_bridge, seed_token_bridge, token_bridge_errors)

ROOT = Path(__file__).resolve().parents[1]
ROLES = framework_roles(ROOT / "tokens")
FULL: dict[str, Any] = {
    "schemaVersion": 1,
    "mappings": {"--primary": "semantic.color.action.primary.bg",
                 "--border": ["semantic.color.border.divider", "component.table.divider"],
                 "--radius": "semantic.radius.control"},
    "tokenSources": ["packages/ui/src/styles/index.css"],
    "themes": {"light": ":root", "dark": ".dark"},
    "density": {"coarse": "@media (pointer: coarse)"},
    "scopes": [{"name": "web", "mappings": {"--primary": "semantic.color.action.secondary.bg"}}],
}
PATHS = ["packages/ui/src/styles/index.css", "src/theme.ts"]


def _load(doc: dict[str, Any]) -> Any:
    return load_token_bridge(doc, roles=ROLES, app_scopes=["web", "customer"], project_paths=PATHS)


def test_story_7_1a_full_bridge_is_valid_and_overlays_scope_mappings() -> None:
    bridge = _load(FULL)
    assert bridge.effective("web")["--primary"] == ("semantic.color.action.secondary.bg",)
    assert bridge.effective("customer")["--primary"] == ("semantic.color.action.primary.bg",)
    assert bridge.effective("web")["--border"] == ("semantic.color.border.divider", "component.table.divider")
    assert bridge.in_use("web") and bridge.in_use("customer")
    assert not _load({"schemaVersion": 1, "mappings": {}}).in_use("web")
    assert bridge.is_token_source("packages/ui/src/styles/index.css")


def test_story_7_1a_seed_is_valid_empty_and_unapproved() -> None:
    seed = seed_token_bridge()
    assert token_bridge_errors(seed, roles=ROLES, app_scopes=[], project_paths=[]) == []
    assert seed["mappings"] == {} and seed["$comment"]
    assert (seed["owner"], seed["reviewer"], seed["approvedOn"], seed["approvedDigest"]) == ("", "", "", "")
    assert approval_problems(seed, bridge_digest(seed)) == APPROVAL_DETAILS[:3] + APPROVAL_DETAILS[4:]


def _reorder(value: Any) -> Any:
    if isinstance(value, dict):
        return {k: _reorder(value[k]) for k in reversed(list(value))}
    return [_reorder(v) for v in value] if isinstance(value, list) else value


def test_story_7_1a_digest_ignores_key_order_and_other_keys() -> None:
    digest = bridge_digest(FULL)
    assert len(digest) == 64 and digest == digest.lower()
    assert bridge_digest(_reorder(FULL)) == digest
    assert bridge_digest({**FULL, "owner": "x", "reviewer": "y", "approvedOn": "2026-12-12"}) == digest


EDITS = [
    ("mappings", lambda d: d["mappings"].update({"--muted": "semantic.color.bg.subtle"})),
    ("mappings", lambda d: d["mappings"].update({"--primary": "semantic.color.action.primary.hover"})),
    ("mappings", lambda d: d["mappings"].pop("--radius")),
    ("scopes", lambda d: d["scopes"].append({"name": "customer", "mappings": {}})),
    ("scopes", lambda d: d["scopes"][0]["mappings"].update({"--primary": "semantic.color.action.primary.bg"})),
    ("scopes", lambda d: d["scopes"].pop()),
    ("tokenSources", lambda d: d["tokenSources"].append("src/extra.css")),
    ("tokenSources", lambda d: d["tokenSources"].__setitem__(0, "src/other.css")),
    ("tokenSources", lambda d: d["tokenSources"].pop()),
    ("themes", lambda d: d["themes"].update({"contrast": ".hc"})),
    ("themes", lambda d: d["themes"].update({"dark": "[data-theme=dark]"})),
    ("themes", lambda d: d["themes"].pop("dark")),
    ("density", lambda d: d["density"].update({"fine": "@media (pointer: fine)"})),
    ("density", lambda d: d["density"].update({"coarse": "@media (hover: none)"})),
    ("density", lambda d: d["density"].pop("coarse")),
]


@pytest.mark.parametrize("part,edit", EDITS, ids=[f"{p}-{i}" for i, (p, _) in enumerate(EDITS)])
def test_story_7_1a_digest_changes_with_any_entry_of_the_five_parts(part: str, edit: Any) -> None:
    doc = copy.deepcopy(FULL)
    edit(doc)
    assert bridge_digest(doc) != bridge_digest(FULL)


@pytest.mark.parametrize("bad,where", [
    ({"disableChecks": ["css-design-values"]}, ""),
    ({"ignore": ["src/**"]}, ""),
    ({"mappings": {"--primary-700": "primitive.color.brand.700"}}, "/mappings/--primary-700"),
    ({"mappings": {"--foreground": "semantic.color.text.default"}}, "/mappings/--foreground"),
    ({"mappings": {"--primary": "color.action.primary.bg"}}, "/mappings/--primary"),
    ({"tokenSources": ["src/theme.ts"]}, "/tokenSources/0"),
    ({"scopes": [{"name": "nope", "mappings": {}}]}, "/scopes/0/name"),
])
def test_story_7_1a_invalid_bridge_lists_the_entry(bad: dict[str, Any], where: str) -> None:
    doc = {**FULL, **bad}
    with pytest.raises(InvalidError) as caught:
        _load(doc)
    err = caught.value
    assert err.reason_code == TOKEN_BRIDGE_INVALID
    paths = [e["path"] for e in err.fields["tokenBridgeErrors"]]
    assert (where or "/") in paths, paths


def test_story_7_1a_every_entry_in_error_is_listed() -> None:
    doc = {**FULL, "ignore": ["x"], "mappings": {"--a": "primitive.color.brand.700", "--b": "semantic.color.nope"},
           "tokenSources": ["src/theme.ts"]}
    errors = token_bridge_errors(doc, roles=ROLES, app_scopes=["web"], project_paths=PATHS)
    assert {"/", "/mappings/--a", "/mappings/--b", "/tokenSources/0"} <= {e["path"] for e in errors}


def test_story_7_1a_token_bridge_invalid_in_kernel_enum() -> None:
    rc = reason(TOKEN_BRIDGE_INVALID)
    assert (rc.level, rc.status, rc.exit_code) == (Level.RUN, Status.ERROR, EXIT_INVALID)
    for code in ("TOKEN_BRIDGE_UNAPPROVED", "TOKEN_BRIDGE_ACTIVE"):
        assert (reason(code).level, reason(code).status) == (Level.RUN, Status.NO_NEW_ISSUES)


@pytest.mark.parametrize("change,expected", [
    ({}, ()),
    ({"owner": ""}, ("missing-owner",)),
    ({"reviewer": ""}, ("missing-reviewer",)),
    ({"approvedOn": ""}, ("missing-approved-on",)),
    ({"reviewer": "Owner"}, ("reviewer-equals-owner",)),
    ({"reviewer": "owner"}, ("reviewer-equals-owner",)),
    ({"approvedDigest": ""}, ("approval-stale",)),
    ({"owner": "", "approvedOn": "", "approvedDigest": "0" * 64}, ("missing-owner", "missing-approved-on",
                                                                   "approval-stale")),
])
def test_story_7_1a_approval_problems_in_fixed_order(change: dict[str, str], expected: tuple[str, ...]) -> None:
    doc = {**FULL, "owner": "Owner", "reviewer": "Reviewer", "approvedOn": "2026-12-12"}
    doc["approvedDigest"] = bridge_digest(doc)
    doc.update(change)
    assert approval_problems(doc, bridge_digest(doc)) == expected
