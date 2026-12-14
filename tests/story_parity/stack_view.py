"""Story 5.2 (FR-24; MV-11): the `detectedStack` and `appScopeProfiles` changes the parity tests set aside.

`detectedStack` of `context` keeps the alpha.1 keys except `filesScanned` / `boundedScanCapped` (the 500-file cap is
gone) and adds the workspace and App scope fields; `context` and `doctor` add `appScopeProfiles`. `stack_view`
asserts the new shape on the post side, drops the new fields there and the two cap fields on the pre side, so every
other value is still compared.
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


def _stack(stack: Any, after: bool) -> Any:
    if not isinstance(stack, dict):
        return stack
    if after:
        assert not REMOVED_STACK_KEYS & set(stack), stack
        assert ADDED_STACK_KEYS <= set(stack), stack
        return {k: v for k, v in stack.items() if k not in ADDED_STACK_KEYS}
    return {k: v for k, v in stack.items() if k not in REMOVED_STACK_KEYS}


def stack_view(value: Any, *, after: bool) -> Any:
    if isinstance(value, list):
        return [stack_view(v, after=after) for v in value]
    if not isinstance(value, dict):
        return value
    out = {k: (_stack(v, after) if k == STACK_KEY else stack_view(v, after=after)) for k, v in value.items()}
    if after and SCOPE_PROFILES_KEY in out:
        scopes = out.pop(SCOPE_PROFILES_KEY)
        assert isinstance(scopes, list) and all(set(PROFILE_FIELDS) <= set(s) for s in scopes), scopes
    return out
