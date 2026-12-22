"""Project context for agents: config, Pin, stack, applicable Rules, gaps (alpha.1 `uxui_cli/context.py`, Story 4.1a).

Moved unchanged; `uxui context` and MCP `uxui_context` return `resolve_context`. Story 3.3 (AD-4): the Runtime is
`frameworkdata.open_runtime`'s verified data (with a Lock: `vendor/rulebook/` checked against the Lock's Pin, AD-8).
Story 2.12 (AD-9): `packagePath` and `packageManifestSha256` are never read; without a Lock the Runtime is the CLI's
own payload and `pinStatus` is `UNINITIALIZED` (alpha.1 `V3_PINNED_OK` / `V3_PIN_MISMATCH` are gone).
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from ..config import PROJECT_CONFIG_FILE, convert_config, ensure_config_object
from ..frameworkdata import RUNTIME_TRUST_FIELD, OpenedRuntime, TrustCatalog, lock_file, open_bundled_runtime, open_runtime, read_lock
from ..kernel import RUNTIME_API_VERSION, SUPPORTED_API_RANGE, ConflictError, InvalidError, UxuiError, find_repo_root, load_json, project_file
from .precedence import FLOOR_COUNT_FIELD, POLICY_PRECEDENCE, PROJECT_RULES_FIELD, project_rules, ranked_rules
from .rule_query import query_rules
from .scope_trim import trim_app_scopes
from .scope_profiles import (APP_SCOPE_FIELD, APP_SCOPE_PROFILES_FIELD, RULE_PROFILES_FIELD, app_scope_profiles,
                             app_scope_rule_profiles, proposed_scope_profiles)
from .stack import detect_stack
from .stack_scan import scan_project


def resolve_context(project_root: Path, *, task: str | None = None, strict_pin: bool = True,
                    trust_catalog: TrustCatalog | None = None, app_scope: str | None = None,
                    full: bool = True) -> dict[str, Any]:
    """Story 9.4: `full=False` (the `uxui context` default) cuts `config` / `detectedStack` per App scope
    (`scope_trim.trim_app_scopes`); `full=True` keeps them whole."""
    root = find_repo_root(project_root)
    cfg_path = project_file(root, PROJECT_CONFIG_FILE)
    lock_path = lock_file(root)

    cfg = ensure_config_object(load_json(cfg_path)) if cfg_path.is_file() else None
    lock = read_lock(lock_path) if lock_path.is_file() else None
    gaps: list[str] = []
    pin_status = "UNINITIALIZED"
    loaded: dict[str, Any] | None = None

    if cfg is None:
        gaps.append("design.config.json missing; run `uxui init` before claiming project verification")
    else:
        try:  # Story 5.1 (AD-9): the load checks of every command, on the config as converted in memory
            loaded = convert_config(cfg)[0]
        except InvalidError as e:  # CONFIG_INVALID (`configPaths`): `uxui context` stops, non-strict callers report
            if strict_pin:
                raise
            gaps.append(f"config schema error: {e}")

    if lock is not None:
        api_ver = lock.get("runtimeApiVersion")
        if api_ver is None or not (SUPPORTED_API_RANGE[0] <= int(api_ver) <= SUPPORTED_API_RANGE[1]):
            msg = f"Lock runtimeApiVersion={api_ver} outside supported range {SUPPORTED_API_RANGE}"
            if strict_pin:
                raise ConflictError(msg, reason_code="API_INCOMPATIBLE")
            gaps.append(msg)
    runtime: OpenedRuntime
    try:
        runtime = open_runtime(root, trust_catalog or TrustCatalog(()))
        if lock is not None:
            pin_status = "PINNED_OK"
    except UxuiError as e:  # PIN_MISMATCH, UNTRUSTED_RUNTIME, INCOMPLETE_TRANSACTION, RUNTIME_UNSUPPORTED ...
        if strict_pin:
            raise
        pin_status = "MISMATCH"
        gaps.append(str(e))
        runtime = open_bundled_runtime()  # non-strict callers still get the Rules of this CLI's own payload

    scan = scan_project(root)  # Story 5.2: one walk for the stack and the App scope Profiles
    stack = detect_stack(root, scan)
    scope_profiles = app_scope_profiles(loaded, scan) if loaded is not None else proposed_scope_profiles(stack)
    if app_scope is None:
        active_profiles = cfg.get("profiles", []) if cfg else ([stack["suggestedProfile"]] if stack["suggestedProfile"] else [])
    else:  # Story 5.4 (FR-53, AD-9): the Rules of one App scope
        active_profiles = app_scope_rule_profiles(loaded, scope_profiles, app_scope)
    rules_res = query_rules(runtime=runtime, profiles=active_profiles, task=task)
    ranked, floor_count = ranked_rules(rules_res["rules"])  # Story 5.5: the floor first, then the other Rules
    selected = {} if app_scope is None else {APP_SCOPE_FIELD: app_scope, RULE_PROFILES_FIELD: active_profiles}

    result = {
        "projectRoot": str(root),
        "initialized": cfg is not None and lock is not None,
        "pinStatus": pin_status,
        "runtimeRoot": str(runtime.source),
        RUNTIME_TRUST_FIELD: runtime.trust,  # Story 4.4: trust of the Runtime the Rules below came from
        "runtimeApiVersion": RUNTIME_API_VERSION,
        # Story 5.5 (FR-54): mandatory floor -> Project rules -> other Framework Rules (Rule EXC-001).
        "policyPrecedence": list(POLICY_PRECEDENCE),
        "config": cfg,
        "lock": lock,
        "detectedStack": stack,
        APP_SCOPE_PROFILES_FIELD: scope_profiles,  # Story 5.2 (AD-9): report only, never a Check set or a status
        **selected,  # Story 5.4: only with `--app-scope` (a run without it keeps the R1 fields)
        "applicableRulesSummary": {
            "total": rules_res["totalRules"],
            "matched": rules_res["matchedCount"],
            "mustIds": [r["id"] for r in ranked if r["level"] == "MUST"],
            "shouldIds": [r["id"] for r in ranked if r["level"] == "SHOULD"],
            "mayIds": [r["id"] for r in ranked if r["level"] == "MAY"],
        },
        "rules": ranked,
        "gaps": gaps,
        # Story 5.5 (FR-54, AD-5: added fields): tier 2 by path, section, summary; leading floor entries of `rules`.
        PROJECT_RULES_FIELD: project_rules(loaded),
        FLOOR_COUNT_FIELD: floor_count,
    }
    if full:
        return result
    return trim_app_scopes(result, loaded=loaded, paths=scan.files, trusted_lock=pin_status == "PINNED_OK",
                           app_scope=app_scope)
