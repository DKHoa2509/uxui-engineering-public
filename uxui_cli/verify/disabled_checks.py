"""Checks disabled by config in a verify run (Story 5.5; FR-54; AD-5, AD-9, AD-10).

`config.disabled_checks` gives the Checks each App scope disables (`checks.<checkId>.enabled: false` with `reason` and
`replacedBy`). A disabled Check does not run on the files of that App scope; the files stay checked by the other Checks
of their Source adapter (a file is never left out because a Check is off). Only the App scopes the run selected count
(the one `--app-scope` names, or every App scope in scope), whatever the Scope file of a `changed`/`staged` run.

Each selected App scope with a disabled Check gives one `CHECKS_DISABLED` gap (`count` = Checks, `detail` = their IDs
sorted, comma, no space); the engine merges them over the selected App scopes (`count` = distinct Check IDs). A run
with one is never `PASS`. No Profile disables a Check (AD-9): only the config does. The Envelope lists them in
`checksDisabled` (`reason` `config-disabled`, `detail` the repo's reason, `replacedBy` the gate).
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from ..config import disabled_checks
from .adapters import ADAPTER_BY_SUFFIX, FACT_KINDS_BY_SUFFIX
from .checks import CheckDecl, registry
from .engine import GAP_DETAIL_SEPARATOR, GapInput

# Scan report key: selected App scope -> its disabled Checks (`{checkId, detail, replacedBy}`, sorted by Check ID).
DISABLED_CHECKS = "disabledChecks"
# Scan report key: Check IDs that ran on at least one file of this run (registry order).
CHECKS_RAN = "checksRan"
CHECKS_DISABLED_GAP = "CHECKS_DISABLED"
CONFIG_DISABLED = "config-disabled"  # the one `checksDisabled[].reason` of the Envelope schema


def selected_disabled(cfg: Mapping[str, Any], selected_scopes: Sequence[str]) -> dict[str, list[dict[str, str]]]:
    """`DISABLED_CHECKS` of a run: the disabled Checks of each App scope it selected."""
    per_scope = disabled_checks(cfg)
    return {name: [{"checkId": d.check_id, "detail": d.reason, "replacedBy": d.replaced_by}
                   for d in per_scope.get(name, ())] for name in selected_scopes}


def file_checks(suffix: str, scope: str | None, disabled: Mapping[str, Sequence[Mapping[str, str]]],
                checks: Iterable[CheckDecl]) -> tuple[CheckDecl, ...]:
    """The Checks of `checks` (the runnable ones, Story 6.1) that run on a file with `suffix` in App scope `scope`:
    those its Source adapter feeds (fact kinds, `CheckDecl.adapters`), the ones the App scope disables left out."""
    off = {d["checkId"] for d in disabled.get(scope or "", ())}
    adapter, kinds = ADAPTER_BY_SUFFIX.get(suffix), FACT_KINDS_BY_SUFFIX.get(suffix, frozenset())
    return tuple(c for c in checks if c.check_id not in off and c.applies_to(adapter) and c.fact_kinds & kinds)


def ran_in_registry_order(ran: Iterable[str]) -> list[str]:
    seen = set(ran)
    return [c.check_id for c in registry() if c.check_id in seen]


def disabled_gaps(raw: Mapping[str, Any]) -> list[GapInput]:
    """One `CHECKS_DISABLED` gap per selected App scope that disables a Check (attributed to that App scope)."""
    gaps: list[GapInput] = []
    for name, items in (raw.get(DISABLED_CHECKS) or {}).items():
        ids = sorted({d["checkId"] for d in items})
        if ids:
            gaps.append(GapInput(CHECKS_DISABLED_GAP, len(ids), GAP_DETAIL_SEPARATOR.join(ids), app_scope=name))
    return gaps


def checks_disabled_field(raw: Mapping[str, Any]) -> list[dict[str, str]]:
    """Envelope `checksDisabled`: one item per disabled Check (per distinct reason and gate), sorted by Check ID."""
    items = {(d["checkId"], d["detail"], d["replacedBy"])
             for decls in (raw.get(DISABLED_CHECKS) or {}).values() for d in decls}
    return [{"checkId": cid, "reason": CONFIG_DISABLED, "detail": detail, "replacedBy": gate}
            for cid, detail, gate in sorted(items)]
