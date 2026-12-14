"""Type check of a Token bridge on resolved values (Story 7.2; FR-51; AD-14): a role's `$type` must match its tokens.

For each App scope where the bridge is in use, each token of the effective mapping and each theme and density, the
kind of the resolved value (`color_value.value_kind`: `color` or `dimension`) must equal the `$type` of every role the
token maps to. A mismatch is one `TOKEN_BRIDGE_INVALID` entry (`tokenBridgeErrors`): `path` (the mapping's JSON pointer),
`message`, `token`, `role`, `roleType`, `valueType`, `appScope`; one entry per mapping and role, for the first App scope
(in order) and theme where it shows. An unresolved token or a value of no kind concludes nothing.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from .bridge import TokenBridge
from .consumer_values import ScopeTokens


def _path(bridge: TokenBridge, app_scope: str, token: str) -> str:
    if token in bridge.scope_mappings.get(app_scope, {}):
        return f"/scopes/{bridge.scope_order.index(app_scope)}/mappings/{token}"
    return f"/mappings/{token}"


def bridge_type_errors(bridge: TokenBridge, scopes: Iterable[ScopeTokens], roles: Mapping[str, str]
                       ) -> list[dict[str, Any]]:
    """Every mapping whose resolved value kind differs from a role's `$type` (module text)."""
    errors: dict[tuple[str, str], dict[str, Any]] = {}
    for scope in scopes:
        for token, mapped in sorted(bridge.effective(scope.app_scope).items()):
            path = _path(bridge, scope.app_scope, token)
            kinds = {scope.value(token, t, d).kind for t in scope.themes for d in scope.density} - {None}
            for role in mapped:
                role_type = roles.get(role)
                for kind in sorted(k for k in kinds if k is not None and k != role_type):
                    errors.setdefault((path, role), {
                        "path": path, "token": token, "role": role, "roleType": role_type, "valueType": kind,
                        "appScope": scope.app_scope,
                        "message": f"{token} -> {role}: the role's $type is {role_type}, the resolved value of "
                                   f"{token} is a {kind}"})
    return [errors[k] for k in sorted(errors)]
