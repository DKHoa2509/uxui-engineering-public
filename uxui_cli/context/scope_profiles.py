"""Profiles of the App scopes a config declares (Story 5.2; FR-24; AD-9): `context` and `doctor` report them.

Each App scope of `config.app_scopes` gets `config.detect_profiles` over the files `config.assign_app_scope` gives it
(`config.profiles_by_app_scope`, Story 5.4: the verify Envelope reports the same function); an App scope whose
`sourceRoots` match no workspace reads the nearest `package.json` above them. Report only: the result never changes the
Checks `verify` runs nor a status. Without a config, the proposals of `detect_stack` carry the same fields.
"""
from __future__ import annotations

from typing import Any, Mapping

from ..config import app_scopes, profiles_by_app_scope
from ..kernel import InvalidError
from .stack import project_workspaces
from .stack_scan import ProjectScan

APP_SCOPE_PROFILES_FIELD = "appScopeProfiles"
# Story 5.4: fields of `uxui context --app-scope`: the App scope and the Profiles its Rule set is drawn from.
APP_SCOPE_FIELD = "appScope"
RULE_PROFILES_FIELD = "ruleProfiles"
# Profile name every Rule applying to every product carries in `rule-index.json`; always part of an App scope's Rules.
ALL_PROFILE = "all"
UNKNOWN_APP_SCOPE = "UNKNOWN_APP_SCOPE"


def app_scope_profiles(cfg: Mapping[str, Any], scan: ProjectScan) -> list[dict[str, Any]]:
    """`[{name, sourceRoots, detectedProfiles, profileDetection, profileSignals}]` per App scope of a loaded config."""
    workspaces, _errors = project_workspaces(scan)  # the errors are in `detectedStack.manifestErrors`
    return profiles_by_app_scope(cfg, scan.files, workspaces=workspaces, manifests=scan.manifests)


PROFILE_FIELDS = ("detectedProfiles", "profileDetection", "profileSignals")


def proposed_scope_profiles(stack: Mapping[str, Any]) -> list[dict[str, Any]]:
    """The same report for the App scopes `detect_stack` proposes (a repo without a loadable config)."""
    return [{"name": s["name"], "sourceRoots": s["sourceRoots"], **{k: s[k] for k in PROFILE_FIELDS}}
            for s in stack["appScopes"]]


def app_scope_rule_profiles(cfg: Mapping[str, Any] | None, report: list[dict[str, Any]], name: str) -> list[str]:
    """Profiles whose Rules `uxui context --app-scope <name>` returns (Story 5.4; FR-53, AD-9): the Profiles detected
    for the App scope, plus its declared `profiles` (the config only adds Profiles), plus `all` always. `report`: the
    `appScopeProfiles` of this context (config App scopes, else the proposals of `detect_stack`). Unknown name ->
    `UNKNOWN_APP_SCOPE` (exit 2)."""
    entry = next((r for r in report if r["name"] == name), None)
    if entry is None:
        names = ", ".join(r["name"] for r in report)
        raise InvalidError(f"Unknown App scope {name!r}; known: {names}", reason_code=UNKNOWN_APP_SCOPE)
    declared = next((s.profiles for s in app_scopes(cfg) if s.name == name), ()) if cfg is not None else ()
    return sorted({ALL_PROFILE, *entry["detectedProfiles"], *declared})
