"""Token bridge: the file format, its load checks, content digest and approval (Story 7.1a; FR-51; AD-14, AD-22).

`tokens` owns the format (`token-bridge.schema.json`, `schemaVersion` 1); every other package reads a Token bridge only
through these functions. Pure: the caller passes the parsed document, the Framework roles (`framework_roles` of the
Runtime's token directory), the App scope names of the config and the project's file list; nothing here reads a file of
the Consumer repo (AD-14). The format is independent of the Framework token resolver format.

- A mapping names one or more roles: full `semantic.*` / `component.*` paths that exist in the Framework token data;
  a primitive, a path without the layer prefix or an unknown role is `TOKEN_BRIDGE_INVALID` (exit 2), as is a key the
  schema does not declare (`disableChecks`, `ignore`): a Token bridge cannot disable a Check.
- The effective mapping of an App scope is the root `mappings` overlaid with `scopes[i].mappings` of that App scope.
  A Token bridge is *in use* in an App scope when that mapping has at least one entry.
- Token files: root `tokenSources`, plus `scopes[i].tokenSources` of an App scope. A scope entry is how an App scope
  takes the tokens of a shared package that is its own App scope (a monorepo's `packages/pkg-ui`): Story 7.2 leaves a
  root `tokenSources` file of another App scope out, so only an explicit scope entry brings one in (no implicit
  dependency graph). Every entry must name `.css` files.
- Content digest: SHA-256 (lower-case hex) of the spine JSON form (`kernel.dump_json`: sorted keys, UTF-8, LF, indent
  2) of exactly `mappings`, `scopes`, `tokenSources`, `themes`, `density` (absent parts as their empty value).
- Approved: `owner`, `reviewer` (other than `owner`), `approvedOn` and `approvedDigest` equal to the current digest.
  `approval_problems` gives the gap `detail` items in the fixed `APPROVAL_DETAILS` order.
"""
from __future__ import annotations

from collections.abc import Collection, Mapping
from dataclasses import dataclass, field
from datetime import date
from importlib import resources
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

from ..config import glob_matches
from ..kernel import InvalidError, dump_json, parse_json, same_person, sha256_bytes
from .sources import get_base

TOKEN_BRIDGE_SCHEMA_NAME = "token-bridge.schema.json"
TOKEN_BRIDGE_SCHEMA_VERSION = 1
TOKEN_BRIDGE_INVALID = "TOKEN_BRIDGE_INVALID"
# Envelope field of a `TOKEN_BRIDGE_INVALID` error: one `{path, message}` per entry in error.
TOKEN_BRIDGE_ERRORS_FIELD = "tokenBridgeErrors"
# The parts of the content digest, each with the value an absent part stands for.
DIGEST_PARTS: dict[str, Any] = {"mappings": {}, "scopes": [], "tokenSources": [], "themes": {}, "density": {}}
# `TOKEN_BRIDGE_UNAPPROVED` `detail` items, in the order they are joined (comma, no space).
APPROVAL_DETAILS = ("missing-owner", "missing-reviewer", "missing-approved-on", "reviewer-equals-owner",
                    "approval-stale")
ROLE_LAYERS = ("semantic.", "component.")
TOKEN_SOURCE_SUFFIX = ".css"
_GLOB_CHARS = frozenset("*?[")
SEED_COMMENT = (
    "Token bridge (uxui verify). Map a token your repo already defines to one or more Framework roles, e.g. "
    "\"mappings\": {\"--primary\": \"semantic.color.action.primary.bg\", \"--border\": "
    "[\"semantic.color.border.divider\", \"component.table.divider\"]}; roles are full semantic.* or component.* paths "
    "of the Framework tokens, never primitives. tokenSources: the .css files (paths or globs) defining those tokens; "
    "themes: {\"light\": \":root\", \"dark\": \".dark\"}; density: e.g. {\"coarse\": \"@media (pointer: coarse)\"}; "
    "scopes: [{\"name\": \"<App scope>\", \"mappings\": {...}, \"tokenSources\": [...]}] overrides per App scope "
    "(its tokenSources may name a shared package that is another App scope). An approval needs owner, a "
    "reviewer other than the owner, approvedOn (YYYY-MM-DD) and approvedDigest = tokenBridgeDigest of `uxui doctor "
    "--json`; editing a mapping afterwards voids it. A repo using a Token bridge gets NO_NEW_ISSUES "
    "(TOKEN_BRIDGE_ACTIVE) at best, never PASS; only Framework tokens give PASS. With no mapping this file changes "
    "nothing."
)

Mappings = dict[str, tuple[str, ...]]


@dataclass(frozen=True)
class TokenBridge:
    """A loaded, valid Token bridge. `approval`: the `APPROVAL_DETAILS` items that apply (empty: approved)."""

    mappings: Mappings
    scope_mappings: Mapping[str, Mappings]
    token_sources: tuple[str, ...]
    themes: Mapping[str, str]
    density: Mapping[str, str]
    digest: str
    approval: tuple[str, ...]
    scope_order: tuple[str, ...] = ()  # Story 7.2: `scopes[i].name` by `i` (the JSON pointer of a scope mapping)
    scope_sources: Mapping[str, tuple[str, ...]] = field(default_factory=dict)  # 7.2 follow-up: scopes[i].tokenSources

    def effective(self, app_scope: str) -> Mappings:
        """Root `mappings`, keys of `scopes[i].mappings` of `app_scope` taking its value."""
        return {**self.mappings, **self.scope_mappings.get(app_scope, {})}

    def in_use(self, app_scope: str) -> bool:
        return bool(self.effective(app_scope))

    @property
    def approved(self) -> bool:
        return not self.approval

    def is_token_source(self, rel: str) -> bool:
        """Whether the project-relative POSIX path `rel` is a token file: root or any scope's `tokenSources`."""
        return any(glob_matches(rel, pattern) for pattern in self.token_sources) or any(
            self.scope_reads(app_scope, rel) for app_scope in self.scope_sources)

    def scope_reads(self, app_scope: str, rel: str) -> bool:
        """Whether `scopes[i].tokenSources` of `app_scope` names `rel` (the App scope reads it whoever owns it)."""
        return any(glob_matches(rel, pattern) for pattern in self.scope_sources.get(app_scope, ()))

    def sources_of(self, app_scope: str) -> tuple[str, ...]:
        """The `tokenSources` entries of `app_scope` in precedence order: root entries, then its scope entries."""
        return (*self.token_sources, *self.scope_sources.get(app_scope, ()))


def seed_token_bridge() -> dict[str, Any]:
    """The empty, schema-valid Token bridge `init` drafts (`seeded`): no mapping, so not in use anywhere."""
    return {"$comment": SEED_COMMENT, "schemaVersion": TOKEN_BRIDGE_SCHEMA_VERSION, "owner": "", "reviewer": "",
            "approvedOn": "", "approvedDigest": "", **{k: v for k, v in DIGEST_PARTS.items()}}


def bridge_digest(doc: Mapping[str, Any]) -> str:
    """Content digest of a Token bridge document (see the module text); a pure function of the five parts."""
    parts = {key: doc.get(key, empty) for key, empty in DIGEST_PARTS.items()}
    return sha256_bytes(dump_json(parts).encode("utf-8"))


def approval_problems(doc: Mapping[str, Any], digest: str) -> tuple[str, ...]:
    """`APPROVAL_DETAILS` items of `doc` whose content digest is `digest`, in their fixed order."""
    owner, reviewer = str(doc.get("owner", "")).strip(), str(doc.get("reviewer", "")).strip()
    found = {
        "missing-owner": not owner,
        "missing-reviewer": not reviewer,
        "missing-approved-on": not str(doc.get("approvedOn", "")).strip(),
        "reviewer-equals-owner": bool(owner) and same_person(owner, reviewer),
        "approval-stale": doc.get("approvedDigest", "") != digest,
    }
    return tuple(code for code in APPROVAL_DETAILS if found[code])


def framework_roles(token_dir: Path) -> dict[str, str]:
    """Role path -> `$type` of every `semantic.*` / `component.*` token of the Framework token directory."""
    return {path: str(entry["$type"]) for path, entry in get_base(token_dir)[1].items() if path.startswith(ROLE_LAYERS)}


def _schema() -> dict[str, Any]:
    schema: dict[str, Any] = parse_json(resources.files(__package__).joinpath(TOKEN_BRIDGE_SCHEMA_NAME)
                                        .read_text(encoding="utf-8"))
    return schema


def _pointer(parts: Collection[Any]) -> str:
    return "/" + "/".join(str(p) for p in parts)


def _roles(value: Any) -> tuple[str, ...]:
    """The roles of one mapping value (a role or a list of roles); other shapes are schema errors, no role here."""
    if isinstance(value, str):
        return (value,)
    return tuple(v for v in value if isinstance(v, str)) if isinstance(value, list) else ()


def _mapping_errors(where: str, mappings: Any, roles: Mapping[str, str]) -> list[dict[str, str]]:
    """Mappings to a well-formed role path (layer prefix, no primitive) that is not a Framework role."""
    if not isinstance(mappings, dict):
        return []
    return [{"path": f"{where}/{token}", "message": f"{token} -> {role}: no such Framework role"}
            for token, value in mappings.items() for role in _roles(value)
            if role.startswith(ROLE_LAYERS) and role not in roles]


def _source_errors(where: str, sources: Any, project_paths: Collection[str]) -> list[dict[str, str]]:
    errors: list[dict[str, str]] = []
    for i, pattern in enumerate(sources if isinstance(sources, list) else []):
        if not isinstance(pattern, str):
            continue
        if not _GLOB_CHARS & set(pattern):
            bad = [] if pattern.lower().endswith(TOKEN_SOURCE_SUFFIX) else [pattern]
        else:
            bad = sorted(p for p in project_paths
                         if glob_matches(p, pattern) and not p.lower().endswith(TOKEN_SOURCE_SUFFIX))
        errors.extend({"path": f"{where}/{i}", "message": f"{rel}: a token source must be a .css file"}
                      for rel in bad)
    return errors


def _date_error(doc: Mapping[str, Any]) -> list[dict[str, str]]:
    value = doc.get("approvedOn", "")
    if not isinstance(value, str) or not value:
        return []
    try:
        date.fromisoformat(value)
    except ValueError:
        return [{"path": "/approvedOn", "message": f"{value}: not a date (YYYY-MM-DD)"}]
    return []


def token_bridge_errors(doc: Any, *, roles: Mapping[str, str], app_scopes: Collection[str],
                        project_paths: Collection[str]) -> list[dict[str, str]]:
    """Every entry in error (`{path, message}`, JSON pointer); empty for a valid Token bridge."""
    schema_errors = sorted(Draft202012Validator(_schema()).iter_errors(doc), key=lambda e: [str(x) for x in e.path])
    errors = [{"path": _pointer(e.path), "message": e.message} for e in schema_errors]
    if not isinstance(doc, dict):
        return errors
    errors.extend(_mapping_errors("/mappings", doc.get("mappings"), roles))
    seen: set[str] = set()
    scopes = doc.get("scopes")
    for i, scope in enumerate(scopes if isinstance(scopes, list) else []):
        if not isinstance(scope, dict):
            continue
        name = scope.get("name")
        if name not in app_scopes or name in seen:
            errors.append({"path": f"/scopes/{i}/name", "message": f"{name}: not an App scope of the config, or twice"})
        seen.add(str(name))
        errors.extend(_mapping_errors(f"/scopes/{i}/mappings", scope.get("mappings"), roles))
        errors.extend(_source_errors(f"/scopes/{i}/tokenSources", scope.get("tokenSources"), project_paths))
    return errors + _source_errors("/tokenSources", doc.get("tokenSources"), project_paths) + _date_error(doc)


def load_token_bridge(doc: Any, *, roles: Mapping[str, str], app_scopes: Collection[str],
                      project_paths: Collection[str]) -> TokenBridge:
    """A valid Token bridge, or `InvalidError` `TOKEN_BRIDGE_INVALID` naming every entry in error."""
    errors = token_bridge_errors(doc, roles=roles, app_scopes=app_scopes, project_paths=project_paths)
    if errors:
        first = errors[0]
        raise InvalidError(f"Invalid Token bridge at {first['path']}: {first['message']}",
                           reason_code=TOKEN_BRIDGE_INVALID, fields={TOKEN_BRIDGE_ERRORS_FIELD: errors})
    digest = bridge_digest(doc)
    return TokenBridge(
        mappings={k: _roles(v) for k, v in doc["mappings"].items()},
        scope_mappings={s["name"]: {k: _roles(v) for k, v in s["mappings"].items()} for s in doc.get("scopes", [])},
        token_sources=tuple(doc.get("tokenSources", [])),
        themes=dict(doc.get("themes", {})),
        density=dict(doc.get("density", {})),
        digest=digest,
        approval=approval_problems(doc, digest),
        scope_order=tuple(s["name"] for s in doc.get("scopes", [])),
        scope_sources={s["name"]: tuple(s["tokenSources"]) for s in doc.get("scopes", []) if s.get("tokenSources")},
    )


def document_mapping(doc: Any, app_scope: str) -> Mappings:
    """Story 7.3a: the effective mapping of `app_scope` read from a Token bridge document as written (not validated:
    `doctor` reports on a file verify may refuse); shapes that are not mappings give no entry."""
    if not isinstance(doc, dict):
        return {}
    root = doc.get("mappings")
    out = {str(k): _roles(v) for k, v in root.items()} if isinstance(root, dict) else {}
    for scope in doc.get("scopes") or []:
        if isinstance(scope, dict) and scope.get("name") == app_scope and isinstance(scope.get("mappings"), dict):
            out.update({str(k): _roles(v) for k, v in scope["mappings"].items()})
    return {k: v for k, v in out.items() if v}
