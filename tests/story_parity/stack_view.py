"""Story 5.2 (FR-24; MV-11): the `detectedStack` and `appScopeProfiles` fields, asserted then dropped.

`detectedStack` of `context` has no `filesScanned` / `boundedScanCapped` (the 500-file cap is gone) and carries the
workspace and App scope fields; `context` and `doctor` carry `appScopeProfiles`.
"""
from __future__ import annotations

from typing import Any

STACK_KEY = "detectedStack"
SCOPE_PROFILES_KEY = "appScopeProfiles"
REMOVED_STACK_KEYS = frozenset({"filesScanned", "boundedScanCapped"})
ADDED_STACK_KEYS = frozenset({"workspaces", "appScopes", "suggestedSourceRoots", "manifestErrors",
                              "unsupportedExtensions",  # Story 5.3
                              "suggestedGeneratedRoots"})  # init seeds only generated roots that exist
PROFILE_FIELDS = ("detectedProfiles", "profileDetection", "profileSignals")


def _stack(stack: Any) -> Any:
    if not isinstance(stack, dict):
        return stack
    assert not REMOVED_STACK_KEYS & set(stack), stack
    assert ADDED_STACK_KEYS <= set(stack), stack
    return {k: v for k, v in stack.items() if k not in ADDED_STACK_KEYS}


def stack_view(value: Any) -> Any:
    if isinstance(value, list):
        return [stack_view(v) for v in value]
    if not isinstance(value, dict):
        return value
    out = {k: (_stack(v) if k == STACK_KEY else stack_view(v)) for k, v in value.items()}
    if SCOPE_PROFILES_KEY in out:
        scopes = out.pop(SCOPE_PROFILES_KEY)
        assert isinstance(scopes, list) and all(set(PROFILE_FIELDS) <= set(s) for s in scopes), scopes
    return out
