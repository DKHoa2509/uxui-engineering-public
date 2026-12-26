"""Story 7.5b tables (FR-51; AD-5, AD-9): a non-default, schema-valid value for every key of the `config` and Token
bridge JSON Schemas, and the values of every `uxui verify` flag. The key lists are read from the schemas and the flag
list from the argument parser; `missing_*` name what a table lacks, so a key or flag added later fails a test until
it has an entry. `FIXED`: a key whose schema admits one value only (`const`), so it has no other value to test.
"""
from __future__ import annotations

import copy
import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

from tests.config.helpers import schema_keys
from uxui_cli.config import DEFAULT_SEEDED_NAMES, LEGACY_PATH_KEYS

ROOT = Path(__file__).resolve().parents[1]
CONFIG_SCHEMA = ROOT / "schemas" / "design.config.v2.schema.json"
BRIDGE_SCHEMA = ROOT / "uxui_cli" / "tokens" / "token-bridge.schema.json"
FIXED = ()  # `const` key: no other valid value
UI_GLOB = "**/index.html"  # matches one File UI per App scope of the fixtures
OTHER_DIR = "lib"  # a directory of the fixtures without File UI (holds `lib/util.ts`)
STRICTER_MINIMUM = 7  # contrast `minimum` above the 4.5 floor
LOOSER_MINIMUM = 3  # below the floor: `CONFIG_INVALID`
LOOSER_STRUCTURAL = "13px"  # not a default structural value: `CONFIG_INVALID`
OTHER_DIGEST = "0" * 64
SEEDED = DEFAULT_SEEDED_NAMES
LEGACY = LEGACY_PATH_KEYS

Doc = dict[str, Any]
Mutate = Callable[[Doc], Doc]


def alt(rel: str) -> str:
    """The `-2` name of a seeded file (`governance/exceptions.json` -> `governance/exceptions-2.json`); the fixtures of
    `tests/never_pass_repos.py` hold a copy there and under `docs/uxui/`."""
    stem, dot, ext = rel.rpartition(".")
    return f"{stem}-2{dot}{ext}"


def _set(path: str, value: Any) -> Mutate:
    """Set dotted `path` (`scopes[]` = every App scope) to `value`."""
    def go(doc: Doc) -> Doc:
        out = copy.deepcopy(doc)
        _put(out, path.split("."), value)
        return out
    return go


def _put(node: Any, parts: list[str], value: Any) -> None:
    head, rest = parts[0], parts[1:]
    if head.endswith("[]"):
        for item in node.setdefault(head[:-2], []):
            _put(item, rest, value) if rest else None
        return
    if not rest:
        node[head] = copy.deepcopy(value)
        return
    child = node.get(head)
    if not isinstance(child, dict):
        child = node[head] = {}
    _put(child, rest, value)


def _flip(path: str, values: tuple[Any, Any]) -> Mutate:
    def go(doc: Doc) -> Doc:
        node: Any = doc
        for part in path.split("."):
            node = node.get(part) if isinstance(node, dict) else None
        return _set(path, values[1] if node == values[0] else values[0])(doc)
    return go


def _adapters(path: str) -> Mutate:
    return _flip(path, (["css-html", "jsx"], ["css-html"]))


def _legacy(ref: str, key: str) -> Mutate:
    """alpha.1 `ref` set to the `-2` copy, `paths.<key>` dropped (both with other values is `CONFIG_INVALID`)."""
    def go(doc: Doc) -> Doc:
        out = _set(ref, alt(SEEDED[key]))(doc)
        out.get("paths", {}).pop(key, None)
        return out
    return go


def _path(key: str) -> Mutate:
    """`paths.<key>` set to the `-2` copy, its alpha.1 name dropped."""
    def go(doc: Doc) -> Doc:
        out = _set(f"paths.{key}", alt(SEEDED[key]))(doc)
        for ref, name in LEGACY.items():
            if name == key:
                out.pop(ref, None)
        return out
    return go


def _checks(prefix: str) -> dict[str, tuple[Mutate, ...]]:
    disabled = {"enabled": False, "reason": "Fixture", "replacedBy": "manual review"}
    return {
        f"{prefix}": (_set(prefix, {"img-alt": disabled}),),
        f"{prefix}.raw-length-value": (_set(f"{prefix}.raw-length-value", {"structuralValues": ["0"]}),),
        f"{prefix}.raw-length-value.structuralValues": (_set(f"{prefix}.raw-length-value.structuralValues", ["0", "1px"]),),
        f"{prefix}.*": (_set(f"{prefix}.class-contrast", {"minimum": STRICTER_MINIMUM}),),
        f"{prefix}.*.enabled": (_set(f"{prefix}.img-alt", disabled),),
        f"{prefix}.*.reason": (_set(f"{prefix}.img-alt", {**disabled, "reason": "Other reason"}),),
        f"{prefix}.*.replacedBy": (_set(f"{prefix}.img-alt", {**disabled, "replacedBy": "stylelint"}),),
        f"{prefix}.*.minimum": (_set(f"{prefix}.class-contrast.minimum", STRICTER_MINIMUM),),
    }


ICON_SET = {"name": "Lucide", "version": "1.0.0", "license": "ISC"}
CONFIG_VALUES: dict[str, tuple[Mutate, ...]] = {
    "schemaVersion": FIXED,
    "rulebookVersion": (_set("rulebookVersion", "9.9.9"),),
    "product": (_set("product", "Other product"),),
    "owner": (_set("owner", "Other owner"),),
    "status": (_flip("status", ("approved", "draft")),),
    "tier": (_set("tier", "lite"), _set("tier", "strict")),
    "platform": (lambda d: _set("accessibility.target", "not-applicable")(_set("platform", "no-ui")(d)),),
    "profiles": (_set("profiles", ["saas-erp-crm"]),),
    "sourceRoots": (_set("sourceRoots", ["src", OTHER_DIR]),),
    "generatedRoots": (_set("generatedRoots", ["vendor", OTHER_DIR]),),
    "excludeGlobs": (_set("excludeGlobs", [UI_GLOB]),),
    "modes": (_set("modes", {"themes": ["light"], "densities": ["comfortable"], "brands": ["default"]}),),
    "modes.themes": (_set("modes.themes", ["light"]),),
    "modes.densities": (_set("modes.densities", ["compact"]),),
    "modes.brands": (_set("modes.brands", ["default", "other"]),),
    "modes.preset": (_set("modes.preset", "clarity"),),
    "adapters": (_adapters("adapters"),),
    "accessibility": (_set("accessibility", {"target": "WCAG-2.2-AA", "scope": ["admin-surfaces"]}),),
    "accessibility.target": (_set("accessibility.target", "not-applicable"),),
    "accessibility.scope": (_set("accessibility.scope", ["admin-surfaces"]),),
    **{ref: (_legacy(ref, key),) for ref, key in LEGACY.items()},
    "packagePath": (lambda d: _set("packageManifestSha256", OTHER_DIGEST)(_set("packagePath", "vendor/rulebook")(d)),),
    "packageManifestSha256": (
        lambda d: _set("packagePath", "vendor/rulebook")(_set("packageManifestSha256", OTHER_DIGEST)(d)),),
    "paths": (_set("paths", {"root": "docs/uxui"}),),
    "paths.root": (_set("paths.root", "docs/uxui"),),
    **{f"paths.{k}": (_path(k),) for k in SEEDED},
    "projectRules": (_set("projectRules", [{"path": "AGENTS.md", "section": "UI", "summary": "Fixture"}]),),
    **{f"projectRules[].{k}": (_set("projectRules", [{"path": "AGENTS.md", "section": "UI", "summary": "Fixture",
                                                       k: "Other"}]),) for k in ("path", "section", "summary")},
    "iconSet": (_set("iconSet", ICON_SET),),  # FND-008: read for a review note only
    **{f"iconSet.{k}": (_set("iconSet", {**ICON_SET, k: v}),) for k, v in (
        ("name", "Other"), ("version", "2.0.0"), ("license", "MIT"), ("paths", ["src"]))},
    "scopes": (lambda d: {**d, "scopes": d["scopes"][:1]},),
    "scopes[].name": (lambda d: {**d, "scopes": [{**d["scopes"][0], "name": "renamed"}, *d["scopes"][1:]]},),
    "scopes[].sourceRoots": (lambda d: {**d, "scopes": [{**s, "sourceRoots": [*s["sourceRoots"], OTHER_DIR]}
                                                        if i == 0 else s for i, s in enumerate(d["scopes"])]},),
    "scopes[].profiles": (_set("scopes[].profiles", ["landing-content"]),),
    "scopes[].adapters": (_set("scopes[].adapters", ["css-html"]),),
    "scopes[].inScope": (_set("scopes[].inScope", False),),
    "scopes[].outOfScopeReason": (_set("scopes[].outOfScopeReason", "Fixture"),),
    "scopes[].excludeGlobs": (_set("scopes[].excludeGlobs", [UI_GLOB]),),
    "scopes[].modes": (_set("scopes[].modes", {"themes": ["light"], "densities": ["compact"], "brands": ["default"]}),),
    "scopes[].modes.themes": (_set("scopes[].modes.themes", ["light"]),),
    "scopes[].modes.densities": (_set("scopes[].modes.densities", ["compact"]),),
    "scopes[].modes.brands": (_set("scopes[].modes.brands", ["default"]),),
    "scopes[].modes.preset": (_set("scopes[].modes.preset", "clarity"),),
    **_checks("scopes[].checks"),
    "scopes[].adapterOptions": (_set("scopes[].adapterOptions", {"tailwind": {"configPath": "tailwind.config.js"}}),),
    "scopes[].adapterOptions.tailwind": (_set("scopes[].adapterOptions.tailwind", {"configPath": "tailwind.config.js"}),),
    "scopes[].adapterOptions.tailwind.configPath": (_set("scopes[].adapterOptions.tailwind.configPath",
                                                         "tailwind.config.js"),),
    "adapterOptions": (_set("adapterOptions", {"jsx": {"classMergeFunctions": ["cx"]}}),),
    "adapterOptions.jsx": (_set("adapterOptions.jsx", {"classMergeFunctions": ["cx"]}),),
    "adapterOptions.jsx.classMergeFunctions": (_set("adapterOptions.jsx.classMergeFunctions", ["cx"]),),
    "adapterOptions.tailwind": (_set("adapterOptions.tailwind", {"configPath": "tailwind.config.js"}),),
    "adapterOptions.tailwind.configPath": (_set("adapterOptions.tailwind.configPath", "tailwind.config.js"),),
    **_checks("checks"),
    "verify": (_set("verify", {"timeoutSeconds": 120}),),
    "verify.timeoutSeconds": (_set("verify.timeoutSeconds", 120),),
    "verify.gitTimeoutSeconds": (_set("verify.gitTimeoutSeconds", 7),),
    "verify.workers": (_set("verify.workers", 2),),
    "lifecycle": (_set("lifecycle", {"backupRetention": 3}),),
    "lifecycle.backupRetention": (_set("lifecycle.backupRetention", 3),),
    "agentIntegration": (_set("agentIntegration.channel", "stable"),),
    "agentIntegration.hosts": (_set("agentIntegration.hosts", ["claude"]),),
    "agentIntegration.discoveryMode": (_flip("agentIntegration.discoveryMode", ("project", "native")),),
    "agentIntegration.hooksEnabled": (_flip("agentIntegration.hooksEnabled", (False, True)),),
    "agentIntegration.telemetry": FIXED,
    "agentIntegration.channel": (_flip("agentIntegration.channel", ("preview", "stable")),),
    "agentIntegration.mcp": (_set("agentIntegration.mcp", {"enabled": False, "mode": "read-only"}),),
    "agentIntegration.mcp.enabled": (_flip("agentIntegration.mcp.enabled", (True, False)),),
    "agentIntegration.mcp.mode": FIXED,
}
# Parameter keys set looser than the default: `CONFIG_INVALID` (Story 5.5), never a quieter run.
LOOSER_VALUES: dict[str, Mutate] = {
    f"{p}.raw-length-value.structuralValues": _set(f"{p}.raw-length-value.structuralValues", ["0", LOOSER_STRUCTURAL])
    for p in ("checks", "scopes[].checks")} | {
    f"{p}.*.minimum": _set(f"{p}.class-contrast.minimum", LOOSER_MINIMUM) for p in ("checks", "scopes[].checks")}

BRIDGE_VALUES: dict[str, tuple[Mutate, ...]] = {
    "$comment": (_set("$comment", "Other note"),),
    "schemaVersion": FIXED,
    "owner": (_set("owner", "Other owner"),),
    "reviewer": (_set("reviewer", "Other reviewer"),),
    "approvedOn": (_set("approvedOn", "2026-12-01"),),
    "approvedDigest": (_set("approvedDigest", OTHER_DIGEST),),
    "mappings": (lambda d: {**d, "mappings": {**d.get("mappings", {}), "--primary": "semantic.color.action.primary.bg"}},),
    "tokenSources": (_set("tokenSources", ["src/app.css"]),),
    "themes": (_set("themes", {"light": ":root"}),),
    "density": (_set("density", {"comfortable": ":root"}),),
    "scopes": (_set("scopes", [{"name": "web", "mappings": {"--primary": "semantic.color.action.primary.bg"}}]),),
    "scopes[].name": (_set("scopes", [{"name": "admin", "mappings": {}}]),),
    "scopes[].mappings": (_set("scopes", [{"name": "web", "mappings": {"--ring": "semantic.color.focus.ring"}}]),),
    # 7.2 follow-up: an App scope reading a shared package's token file.
    "scopes[].tokenSources": (_set("scopes", [{"name": "web", "mappings": {}, "tokenSources": ["src/app.css"]}]),),
}


def schema_paths(schema: Path) -> list[str]:
    return [p for p, _, _ in schema_keys(json.loads(schema.read_text(encoding="utf-8")))]


def missing(table: dict[str, Any], schema: Path) -> list[str]:
    """Key paths of `schema` the table has no entry for."""
    return [p for p in schema_paths(schema) if p not in table]


def verify_flags() -> list[str]:
    """Long option of every argument of `uxui verify`, read from the parser."""
    import argparse

    from uxui_cli.cli import build_parser

    sub = next(a for a in build_parser()._actions if isinstance(a, argparse._SubParsersAction))
    return sorted(o for a in sub.choices["verify"]._actions for o in a.option_strings if o.startswith("--")
                  and o != "--help")


# Values of every `uxui verify` flag (`{repo}`, `{sub}`: the repo and its sub project `apps/sub`; `{copy}`: a copy of
# the case's config elsewhere in the repo; `{each}`: one run per App scope of the case). `--json` is the default output of the runner.
FLAG_ARGS: dict[str, tuple[tuple[str, ...], ...]] = {
    "--project": (("--project", "{repo}"), ("--project", "{sub}"), ("--project", "{sub}", "--release")),
    "--scope": (("--scope", "full"), ("--scope", "changed"), ("--scope", "staged"),
                ("--scope", "changed", "--release"), ("--scope", "staged", "--release")),
    "--base": (("--scope", "changed", "--base", "HEAD~1"),),
    "--redact-paths": (("--redact-paths",),),
    "--release": (("--release",),),
    "--package": (("--package",),),
    "--config": (("--config", "{copy}"),),
    "--app-scope": (("--app-scope", "{each}"), ("--app-scope", "{each}", "--release")),
    "--json": (("--json",),),
    "--format": (("--format", "json"), ("--format", "sarif"), ("--format", "summary"),
                 ("--format", "summary", "--release")),
    "--part": (("--part", "summary"), ("--part", "full"), ("--part", "issues"), ("--part", "conformanceGaps"),
               ("--part", "consistencySignals"), ("--part", "issues", "--release")),
    "--page": (("--page", "2"), ("--part", "issues", "--page", "2"), ("--part", "unsupportedFiles", "--page", "2")),
    "--verbose": (("--verbose",),),
}
PARTIAL_SCOPES = ("changed", "staged")


def refused(argv: tuple[str, ...]) -> bool:
    """`--release` with a narrowed run: `ERROR` / `INVALID_SCOPE` (Stories 3.4a, 5.4)."""
    return "--release" in argv and ("--app-scope" in argv or "{sub}" in argv
                                    or any(s in argv for s in PARTIAL_SCOPES))


def partial_scope(argv: tuple[str, ...]) -> bool:
    """`--scope changed`/`staged` without `--release`: `SCOPE_EXCLUDED` `partial-scope` (Story 3.5)."""
    return "--release" not in argv and any(s in argv for s in PARTIAL_SCOPES)
