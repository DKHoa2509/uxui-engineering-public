"""The Token bridge in a verify run (Story 7.1a; FR-51; AD-5, AD-14, AD-22).

The scan reads the file `paths.tokenBridge` names (absent: no Token bridge; a staged run reads it from the index, an
external config next to it, as every seeded file) and loads it through `tokens` (`TOKEN_BRIDGE_INVALID`, exit 2, on
any entry in error). Per App scope:
- valid tokens = Framework tokens ∪ the repo tokens of its effective mapping (`css-design-values` reports any other
  repo token, `var(--x)`, as `FND-001`);
- in a `.css` file of `tokenSources` while the bridge is in use there (or in an App scope whose `scopes[i].tokenSources`
  reads it: a shared package), a custom property declaration is a token definition: its raw value is not reported (references to Framework primitives or unknown `--ds-*` tokens still are);
- each `var()` naming a bridged token in a checked file is one bridged token use (`bridgedTokenUsageCount`).
Gaps (AD-5): every selected App scope where the bridge is in use carries `TOKEN_BRIDGE_ACTIVE` (input count = its
bridged uses, 0 allowed; the engine sums them and floors once at 1, so the run's count is `bridgedTokenUsageCount`, at
least 1, AD-14) whether approved or not: no key of the bridge or the config turns it off, so a repo using a Token
bridge never gets `PASS` (owner decision 2026-12-12). Not approved adds `TOKEN_BRIDGE_UNAPPROVED` (count 1 per App scope,
`detail` = the approval problems in `tokens.APPROVAL_DETAILS` order).
"""
from __future__ import annotations

import re
from collections.abc import Callable, Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from pathlib import Path, PurePosixPath
from typing import Any

from ..config import app_scopes, config_path
from ..kernel import load_source_json, parse_source_json, source_inside
from ..tokens import ScopeTokens, TokenBridge, framework_roles, load_token_bridge
from .adapters import ADAPTER_BY_SUFFIX, CSS_ADAPTER
from .checks import USE_CONTRAST_CHECK_IDS, token_walk
from .config_source import resolve_config_source, seeded_file
from .contrast_diagnostics import Unevaluated
from .derived_tokens import Definition, colors, derived_names, of_scope
from .engine import GapInput
from .facts import CUSTOM_PROPERTY, ClassTokenFact, DeclarationFact, Fact
from .index_view import IndexView
from .token_values import resolve_bridge_values
from .use_contrast import ScopePalette, UseContrast

TOKEN_BRIDGE_ACTIVE = "TOKEN_BRIDGE_ACTIVE"
TOKEN_BRIDGE_UNAPPROVED = "TOKEN_BRIDGE_UNAPPROVED"
# Envelope field: selected App scopes where the Token bridge is in use (sorted).
TOKEN_BRIDGE_IN_USE = "tokenBridgeInUse"
BRIDGED_TOKEN_USAGE_COUNT = "bridgedTokenUsageCount"
# Report keys of the scan: bridged token uses per App scope; approval problems of the bridge (empty: approved).
BRIDGED_USAGES = "bridgedTokenUsages"
TOKEN_BRIDGE_APPROVAL = "tokenBridgeApproval"
UNAPPROVED_COUNT_PER_APP_SCOPE = 1
DETAIL_SEPARATOR = ","
_VAR_NAME = re.compile(r"var\(\s*(--[A-Za-z0-9_-]+)")


def read_token_bridge(root: Path, cfg: Mapping[str, Any], config_rel: str, view: IndexView | None) -> Any | None:
    """The parsed Token bridge document, or None when no file is at `paths.tokenBridge`."""
    source = resolve_config_source(root, config_rel)
    if source.external:
        path = seeded_file(root, source, cfg, "tokenBridge", exists=False)
        return load_source_json(path) if path.is_file() else None
    rel = config_path(cfg, "tokenBridge")
    path = source_inside(root, rel, exists=False)
    if view is not None:
        return parse_source_json(view.read_text(rel)) if view.is_file(rel) else None
    return load_source_json(path) if path.is_file() else None


@dataclass
class BridgeScan:
    """The Token bridge of one scan (None: no file) and the bridged token uses counted so far."""

    bridge: TokenBridge | None
    usages: dict[str, int] = field(default_factory=dict)
    values: dict[str, ScopeTokens] = field(default_factory=dict)  # Story 7.2: App scope using the bridge -> tokens
    uses: UseContrast | None = None  # Story 7.3b: the token colors of the per-use contrast Checks

    def in_use(self, app_scope: str | None) -> bool:
        return self.bridge is not None and app_scope is not None and self.bridge.in_use(app_scope)

    def bridged(self, app_scope: str | None) -> frozenset[str]:
        if not self.in_use(app_scope) or self.bridge is None or app_scope is None:
            return frozenset()
        return frozenset(self.bridge.effective(app_scope))

    def known(self, app_scope: str | None, framework_known: frozenset[str]) -> frozenset[str]:
        """Valid token names of the App scope: Framework tokens ∪ bridged repo tokens."""
        return framework_known | self.bridged(app_scope)

    def shared_known(self, selected: Collection[str], framework_known: frozenset[str]) -> frozenset[str]:
        """Valid token names of a file no App scope reads (a root `tailwind.config.js`): Framework tokens ∪ the repo
        tokens every selected App scope using the bridge maps (none in use: Framework only). Merge of Epic 7 into
        6.9b: the sweep reads such files; a bridge in use is a conformance gap, so the run is never `PASS`."""
        maps = [self.bridged(s) for s in selected if self.in_use(s)]
        return framework_known | (frozenset.intersection(*maps) if maps else frozenset())

    def palette(self, app_scope: str | None) -> ScopePalette | None:
        """Story 7.3b: the token colors of `app_scope` (its bridged tokens when it uses the bridge, else Framework)."""
        if self.uses is None or app_scope is None:
            return None
        if not self.in_use(app_scope) or self.bridge is None:
            return self.uses.palette(app_scope, None, {})
        return self.uses.palette(app_scope, self.values.get(app_scope), self.bridge.effective(app_scope))

    def definitions(self, rel: str, adapter: str | None, app_scope: str | None) -> bool:
        """Whether the custom properties of `rel` are token definitions (AD-14: `.css` `tokenSources`, bridge in use)."""
        if adapter != CSS_ADAPTER or self.bridge is None or not self.bridge.is_token_source(rel):
            return False
        # 7.2 follow-up: a shared package's file is also a definition file for an App scope whose scope entry reads it.
        return self.in_use(app_scope) or any(self.in_use(s) and self.bridge.scope_reads(s, rel)
                                             for s in self.bridge.scope_sources)

    def shared_definitions(self, rel: str, adapter: str | None, selected: Collection[str]) -> bool:
        """A `tokenSources` file no App scope reads (`packages/ui/...`): its custom properties are token definitions
        when the bridge is in use in a selected App scope (Story 6.9b sweep of shared files)."""
        return (adapter == CSS_ADAPTER and self.bridge is not None and self.bridge.is_token_source(rel)
                and any(self.in_use(s) for s in selected))

    def job_fields(self, items: Iterable[Any], owner: Mapping[str, str], selected: Collection[str],
                   framework_known: frozenset[str], defined: Sequence[Definition] = ()) -> dict[str, Any]:
        """Story 6.10a: what the worker processes need of the bridge, as plain data (`workers.ScanJob` fields), with the
        custom properties built only from tokens (`defined`: the project's; `derived_tokens`)."""
        definitions: set[str] = set()
        for item in items:
            adapter = ADAPTER_BY_SUFFIX.get(PurePosixPath(item.rel).suffix.lower())
            scope = owner.get(item.rel) if item.adapter else item.sweep_owner
            if self.definitions(item.rel, adapter, scope) or (scope is None
                                                               and self.shared_definitions(item.rel, adapter, selected)):
                definitions.add(item.rel)
        palettes: dict[str, ScopePalette] = {}
        scope_known: dict[str, frozenset[str]] = {}
        for s in selected:
            known, own = self.known(s, framework_known), of_scope(defined, s)
            names = derived_names(own, known)
            scope_known[s] = known | frozenset(names)
            if (p := self.palette(s)) is not None:
                palettes[s] = replace(p, derived=colors(own, names, p)) if names else p
        shared = self.shared_known(selected, framework_known)
        common = derived_names([d for d in defined if d.app_scope is None], shared)
        return {"scope_known": scope_known, "shared_known": shared | frozenset(common),
                "bridged": {s: self.bridged(s) for s in selected}, "definitions": frozenset(definitions),
                "palettes": palettes}

    def add_uses(self, app_scope: str | None, n: int) -> None:
        """Add the bridged token uses a worker counted in one checked file of `app_scope`."""
        if app_scope is not None and self.in_use(app_scope):
            self.usages[app_scope] = self.usages.get(app_scope, 0) + n

    def add_skips(self, skips: Iterable[Iterable[Unevaluated]]) -> None:
        """Story 7.3b: the places each worker's per-use contrast Checks could not evaluate (`ScopePalette.skip`)."""
        if self.uses is None:
            return
        for one in skips:
            self.uses.skips.places.extend(one)

    def report(self, selected: Collection[str]) -> dict[str, Any]:
        in_use = sorted(s for s in selected if self.in_use(s))
        return {TOKEN_BRIDGE_IN_USE: in_use,
                BRIDGED_USAGES: {s: self.usages.get(s, 0) for s in in_use},
                TOKEN_BRIDGE_APPROVAL: list(self.bridge.approval) if self.bridge is not None else [],
                **(self.uses.report() if self.uses is not None else {})}  # Story 7.3b


def count_bridged_uses(facts: Iterable[Fact], names: frozenset[str], definitions: bool) -> int:
    """Bridged token uses (`var()` of a name in `names`) of one file's facts; token definitions are not uses."""
    return sum(_uses(f, names, definitions) for f in facts) if names else 0


def _uses(fact: Fact, names: frozenset[str], definitions: bool) -> int:
    if isinstance(fact, DeclarationFact):
        if definitions and fact.kind == CUSTOM_PROPERTY:
            return 0
        return sum(1 for t in token_walk(fact.value_tokens)
                   if t.type == "function" and (t.name or "").lower() == "var" and t.children
                   and t.children[0].type == "ident" and str(t.children[0].value) in names)
    if isinstance(fact, ClassTokenFact):
        return sum(1 for _, value in fact.declarations or () for n in _VAR_NAME.findall(value) if n in names)
    return 0


def bridge_scan(root: Path, cfg: Mapping[str, Any], config_rel: str, view: IndexView | None, token_dir: Path,
                project_paths: Collection[str], disk_name: Callable[[str], str] = str) -> BridgeScan:
    """Read and load the run's Token bridge and resolve its token values (`TOKEN_BRIDGE_INVALID` on any entry in
    error, a type mismatch included)."""
    doc = read_token_bridge(root, cfg, config_rel, view)
    uses = UseContrast(token_dir, cfg, USE_CONTRAST_CHECK_IDS)  # Story 7.3b: every App scope, bridge or not
    if doc is None:
        return BridgeScan(None, uses=uses)
    roles = framework_roles(token_dir)
    bridge = load_token_bridge(doc, roles=roles, app_scopes=[s.name for s in app_scopes(cfg)],
                               project_paths=project_paths)
    # Story 7.2: resolve the repo token values (a role/value type mismatch is TOKEN_BRIDGE_INVALID).
    values = resolve_bridge_values(root, cfg, bridge, view, project_paths, roles, disk_name)
    return BridgeScan(bridge, values=values, uses=uses)


def bridge_gaps(raw: Mapping[str, Any]) -> list[GapInput]:
    """`TOKEN_BRIDGE_UNAPPROVED` and `TOKEN_BRIDGE_ACTIVE` of each selected App scope using the bridge (module text)."""
    usages: Mapping[str, int] = raw.get(BRIDGED_USAGES) or {}
    approval = list(raw.get(TOKEN_BRIDGE_APPROVAL) or [])
    gaps: list[GapInput] = []
    for name in raw.get(TOKEN_BRIDGE_IN_USE) or []:
        if approval:
            gaps.append(GapInput(TOKEN_BRIDGE_UNAPPROVED, UNAPPROVED_COUNT_PER_APP_SCOPE,
                                 DETAIL_SEPARATOR.join(approval), app_scope=name))
        gaps.append(GapInput(TOKEN_BRIDGE_ACTIVE, usages.get(name, 0), app_scope=name))  # engine floors once at 1
    return gaps


def bridged_token_usage_count(raw: Mapping[str, Any]) -> int:
    """Envelope `bridgedTokenUsageCount`: bridged token uses in the checked files of the selected App scopes."""
    return sum((raw.get(BRIDGED_USAGES) or {}).values())
