"""The stack-derived part of the `design.config.json` that `init` seeds (Story 5.3; FR-24, FR-53; AD-6, AD-9; E2E-03).

`seed_config(stack)` is pure: it reads only the `detect_stack` result. `cli` passes its result to
`lifecycle.init_project(config_seed=...)`, whose planner merges it into the default config; neither `cli` nor
`lifecycle` reads the stack. One `scopes` item per proposed App scope (one per UI workspace; a repo without workspaces
is one App scope): its `sourceRoots`, one suggested Profile, and the installed Source adapters that read at least one
of its File UI (`config.usable_adapters`), never a Source adapter that reads none of them. An App scope with File UI
but no installed Source adapter reading any is written `inScope: false` with `outOfScopeReason`. Every App scope with
File UI that no installed Source adapter reads gets a `SOURCE_ADAPTER_MISSING` warning, and one with File UI outside its
seeded `sourceRoots` a `SCOPE_EXCLUDED` warning with their count.
`generatedRoots` is the stack's `suggestedGeneratedRoots` (only roots that exist; verify refuses a missing one).
The config is `seeded` (AD-9): this proposal is used only when `init` creates the file, never to rewrite it.
"""
from __future__ import annotations

from collections import Counter
from typing import Any, Mapping, Sequence

from ..config import CONFIG_KEY_DEFAULTS, FRAMEWORK_PROFILES, SOURCE_ADAPTER_SUFFIXES, usable_adapters
from ..kernel import ReasonCode, warning_entry

SEED_CONFIG_KEY = "config"
SEED_WARNINGS_KEY = "warnings"
SEED_NOTES_KEY = "notes"  # only in a `no-ui` seed of a repo with script files
SCRIPT_SUFFIXES = (".js", ".mjs", ".ts")  # the ones `detect_stack` counts
NO_UI_PLATFORM = "no-ui"
WEB_PLATFORM = "web"
# Profile of an App scope without Profile signals when the stack suggests none (alpha.1 `init` default).
FALLBACK_PROFILE = "saas-erp-crm"
# A proposed source root at the project root (no `src/`, and File UI only at the root itself) would hold
# `generatedRoots` (`vendor`, the Runtime), which verify refuses; the seed writes the default root instead (alpha.1
# `init`, which creates it). Those File UI stay outside `sourceRoots`: `init` warns with their count, and verify counts
# them as `SCOPE_EXCLUDED`, never silently.
PROJECT_ROOT = "."
DEFAULT_SOURCE_ROOTS: list[str] = list(CONFIG_KEY_DEFAULTS["sourceRoots"])


def _scope_profile(scope: Mapping[str, Any], suggested: str) -> str:
    """The Profile with most matched signals in the App scope (ties: `FRAMEWORK_PROFILES` order), else `suggested`."""
    counts = Counter(str(m["profile"]) for m in scope.get("profileSignals", ()))
    if not counts:
        return suggested
    return max(FRAMEWORK_PROFILES, key=lambda p: (counts[p], -FRAMEWORK_PROFILES.index(p)))


def _out_of_scope_reason(exts: Sequence[str]) -> str:
    return (f"No installed Source adapter reads its File UI ({', '.join(exts)}); set inScope to true once a Source "
            "adapter for them is installed.")


def _missing_adapter_warning(scope: Mapping[str, Any]) -> dict[str, Any]:
    exts = list(scope["unsupportedExtensions"])
    count = sum(int(scope["uiExtensions"].get(e, 0)) for e in exts)
    entry = warning_entry(ReasonCode.SOURCE_ADAPTER_MISSING, count)
    return {**entry, "appScope": scope["name"], "extensions": exts, "installedAdapters": list(SOURCE_ADAPTER_SUFFIXES),
            "message": (f"App scope '{scope['name']}': no installed Source adapter reads {', '.join(exts)} "
                        f"({count} File UI); a Source adapter for {', '.join(exts)} is missing, so these files are "
                        "UNSUPPORTED")}


def _outside_roots_warning(scope: Mapping[str, Any], roots: Sequence[str]) -> dict[str, Any] | None:
    count = int(scope.get("uiFilesOutsideSourceRoots", 0))
    if PROJECT_ROOT in scope["sourceRoots"]:  # replaced by the default root, which holds none of them
        count += sum(int(n) for n in scope["uiExtensions"].values())
    if not count:
        return None
    return {**warning_entry(ReasonCode.SCOPE_EXCLUDED, count), "appScope": scope["name"], "sourceRoots": list(roots),
            "message": (f"App scope '{scope['name']}': {count} File UI lie outside its sourceRoots ({', '.join(roots)}) "
                        "and will not be checked; add their directories to `sourceRoots` in design.config.json, or "
                        "move them")}


def _scope_entry(scope: Mapping[str, Any], suggested: str) -> dict[str, Any]:
    exts = list(scope["uiExtensions"])
    adapters = usable_adapters(exts)
    roots = [r for root in scope["sourceRoots"] for r in (DEFAULT_SOURCE_ROOTS if root == PROJECT_ROOT else [root])]
    entry: dict[str, Any] = {"name": scope["name"], "sourceRoots": list(dict.fromkeys(roots)),
                             "profiles": [_scope_profile(scope, suggested)], "adapters": adapters}
    if exts and not adapters:
        entry["inScope"] = False
        entry["outOfScopeReason"] = _out_of_scope_reason(exts)
    return entry


def _ordered_union(lists: Sequence[Sequence[str]], order: Sequence[str] | None = None) -> list[str]:
    seen = list(dict.fromkeys(x for xs in lists for x in xs))
    return sorted(seen, key=order.index) if order is not None else seen


def _no_ui_note(stack: Mapping[str, Any]) -> dict[str, list[str]]:
    """Why a repo with script files is seeded `no-ui`, and the flag that decides otherwise (UI built in script files
    alone cannot be told from a backend without reading them)."""
    count = sum(int(n) for e, n in (stack.get("uiExtensions") or {}).items() if e in SCRIPT_SUFFIXES)
    if not count:
        return {}
    return {SEED_NOTES_KEY: [f"platform is no-ui: {count} script file(s) but no File UI (HTML, CSS, JSX, Vue, ...) and "
                             "no UI framework found; if this project has a UI, run init with `--profile <profile>` "
                             "before the config is created"]}


def seed_config(stack: Mapping[str, Any]) -> dict[str, Any]:
    """`{"config": <stack-derived config keys>, "warnings": [...]}` for `init` (see the module text)."""
    generated = {"generatedRoots": list(stack.get("suggestedGeneratedRoots") or ())}
    if not stack.get("hasUi"):
        return {SEED_CONFIG_KEY: {"platform": NO_UI_PLATFORM, **generated}, SEED_WARNINGS_KEY: [],
                **_no_ui_note(stack)}
    suggested = str(stack.get("suggestedProfile") or FALLBACK_PROFILE)
    proposed = list(stack.get("appScopes") or ())
    if not proposed:  # UI markers but no App scope (no File UI, no UI framework): the alpha.1 default config
        return {SEED_CONFIG_KEY: {"platform": WEB_PLATFORM, "profiles": [suggested], **generated},
                SEED_WARNINGS_KEY: []}
    scopes = [_scope_entry(s, suggested) for s in proposed]
    in_scope = [s for s in scopes if s.get("inScope", True)]
    config = {
        "platform": WEB_PLATFORM,
        "profiles": _ordered_union([s["profiles"] for s in scopes], FRAMEWORK_PROFILES),
        "sourceRoots": _ordered_union([s["sourceRoots"] for s in scopes]),
        "adapters": _ordered_union([s["adapters"] for s in in_scope], list(SOURCE_ADAPTER_SUFFIXES)),
        "scopes": scopes,
        **generated,
    }
    warnings = [_missing_adapter_warning(s) for s in proposed if s["unsupportedExtensions"]]
    outside = [_outside_roots_warning(s, entry["sourceRoots"]) for s, entry in zip(proposed, scopes)]
    warnings += [w for w in outside if w is not None]
    return {SEED_CONFIG_KEY: config, SEED_WARNINGS_KEY: warnings}
