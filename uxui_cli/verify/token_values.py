"""Consumer token values in a verify run (Story 7.2; FR-51; AD-10, AD-14).

The engine side of the resolver: it reads every project file matching the Token bridge's `tokenSources`, root or
`scopes[i].tokenSources` (7.2 follow-up: a shared package that is its own App scope; a staged run reads the index), with or without an App scope (`packages/ui/src/styles/index.css` belongs to none), runs the CSS
Source adapter on it and hands the `custom_property` facts, each file with its owning App scope
(`config.assign_app_scope`), to `tokens.resolve_scope_tokens`. It resolves every App scope of the config where the
bridge is in use and runs the type check (`tokens.bridge_type_errors`): a mismatch stops the run with
`TOKEN_BRIDGE_INVALID` (exit 2, every entry in `tokenBridgeErrors`). A Check reading token values (contrast, Story
7.3a) gets them from `BridgeScan.values`, with the parts of the files that were not read (`token_unread.py`).
"""
from __future__ import annotations

from collections.abc import Callable, Collection, Mapping
from pathlib import Path
from typing import Any

from ..config import app_scopes, assign_app_scope, normalize_root
from ..kernel import InvalidError, ReasonCode
from ..tokens import (TOKEN_BRIDGE_ERRORS_FIELD, TOKEN_BRIDGE_INVALID, ScopeTokens, TokenBridge, TokenSourceFacts,
                      bridge_type_errors, resolve_scope_tokens)
from .adapters import css_facts
from .facts import CUSTOM_PROPERTY, DeclarationFact
from .index_view import IndexView
from .safe_read import read_project_file
from .source_limits import SourceRefused
from .source_text import source_text
from .sweep import SWEEP_MAX_FILE_BYTES
from .token_unread import unread_parts


def _text(root: Path, rel: str, view: IndexView | None, disk_name: Callable[[str], str]) -> str:
    if view is not None:
        return _decoded(view.read_bytes(rel), rel)
    # The one safe reader (no symlink, inside the root, regular file, size cap): a refused token source stops the run
    # (never resolved from the files left), a missing one is `MISSING_PATH`.
    got = read_project_file(root, disk_name(rel), SWEEP_MAX_FILE_BYTES)
    if got.refused is not None:
        raise InvalidError(f"{rel}: {got.refused}", reason_code=ReasonCode.INVALID_INPUT.code)
    if got.data is None:
        raise FileNotFoundError(rel)
    return _decoded(got.data, rel)


def _decoded(data: bytes, rel: str) -> str:
    try:
        return source_text(data)
    except UnicodeDecodeError as e:
        raise InvalidError(f"{rel}: {e}", reason_code=ReasonCode.INVALID_INPUT.code) from e  # bad input, as a source file


def token_source_facts(root: Path, cfg: Mapping[str, Any], bridge: TokenBridge, view: IndexView | None,
                       project_paths: Collection[str],
                       disk_name: Callable[[str], str] = str) -> list[TokenSourceFacts]:
    """The `custom_property` facts of every `tokenSources` file, sorted by path, with its owning App scope."""
    scopes = app_scopes(cfg)
    out: list[TokenSourceFacts] = []
    for rel in sorted({normalize_root(p) for p in project_paths if bridge.is_token_source(normalize_root(p))}):
        owner = assign_app_scope(rel, scopes)
        scope = owner.name if owner is not None else None
        try:
            text = _text(root, rel, view, disk_name)
            source = css_facts(text, rel)
            unread = unread_parts(text, source)
        except SourceRefused as e:  # the scan refuses the file by name; the App scopes reading it resolve no token
            out.append(TokenSourceFacts(rel, scope, (), str(e)))
            continue
        facts = tuple(f for f in source.of_kinds((CUSTOM_PROPERTY,)) if isinstance(f, DeclarationFact))
        out.append(TokenSourceFacts(rel, scope, facts, unread=unread))
    return out


def resolve_bridge_values(root: Path, cfg: Mapping[str, Any], bridge: TokenBridge, view: IndexView | None,
                          project_paths: Collection[str], roles: Mapping[str, str],
                          disk_name: Callable[[str], str] = str) -> dict[str, ScopeTokens]:
    """App scope -> its resolved tokens, for every App scope using the bridge; `TOKEN_BRIDGE_INVALID` on a type error."""
    names = [s.name for s in app_scopes(cfg) if bridge.in_use(s.name)]
    if not names:
        return {}
    sources = token_source_facts(root, cfg, bridge, view, project_paths, disk_name)
    values = {name: resolve_scope_tokens(bridge, sources, name) for name in names}
    errors = bridge_type_errors(bridge, values.values(), roles)
    if errors:
        first = errors[0]
        raise InvalidError(f"Invalid Token bridge at {first['path']}: {first['message']}",
                           reason_code=TOKEN_BRIDGE_INVALID, fields={TOKEN_BRIDGE_ERRORS_FIELD: errors})
    return values
