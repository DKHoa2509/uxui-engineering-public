"""Token bridge fixtures shared by the Epic 7 tests (Stories 7.1a onwards).

`bridge_doc` builds a Token bridge document; `approved=True` fills owner, a reviewer other than the owner, a date and
the digest of the content as it is (computed with `tokens.bridge_digest`, never copied). `bridged_project` copies the
Reference consumer `enterprise` into `tmp_path` with one App scope `web` (`src`, CSS/HTML and JSX/TSX adapters), a
Tailwind config whose `primary` / `chart.1` colors use `--primary` / `--chart-1`, the given files and the bridge.
Story 7.3a: `full_bridge_doc` is the «đủ vai trò» bridge (`tests/contrast_fixtures.py`: every contrast pair role mapped,
themes `light`/`dark`, `tokenSources` = `TOKENS_CSS`); `bridged_project` and `write_bridge` write `TOKENS_CSS` with
values passing every pair whenever the bridge reads it and the files do not give it.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from tests.contrast_fixtures import THEMES, TOKEN_DIR, TOKENS_CSS, full_role_mapping, token_css
from tests.test_verify_jsx_run import _project
from uxui_cli.kernel import load_source_json
from uxui_cli.tokens import bridge_digest, contrast_pairs, seed_token_bridge

BRIDGE_REL = "governance/token-bridge.json"
OWNER = "Design system owner"
REVIEWER = "Accessibility reviewer"
APPROVED_ON = "2026-12-12"
APP_SCOPE = "web"
TWO_TOKENS = {"--primary": "semantic.color.action.primary.bg", "--chart-1": "semantic.color.chart.one"}
# Story 7.3a: the «đủ vai trò» mapping (it maps `TWO_TOKENS` to the same roles).
FULL_ROLE_TOKENS = full_role_mapping(contrast_pairs(load_source_json(TOKEN_DIR / "contrast-pairs.json")))
TAILWIND_CONFIG = ("module.exports = {\n  theme: { extend: { colors: {\n"
                   "    primary: 'hsl(var(--primary) / <alpha-value>)',\n"
                   "    chart: { 1: 'hsl(var(--chart-1) / <alpha-value>)' },\n  } } },\n};\n")
# Merge of Epic 7 into Story 6.9b: `raw-literal-sweep` reads the root Tailwind config (a file no App scope reads); a
# colour function there whose `var()` is no token of every App scope using the bridge is a raw colour (FAIL). Tests
# whose bridge does not map `--chart-1` (or is not in use) take this config, or none.
TAILWIND_PRIMARY_ONLY = ("module.exports = {\n  theme: { extend: { colors: {\n"
                         "    primary: 'hsl(var(--primary) / <alpha-value>)',\n  } } },\n};\n")


def tsx(classes: str) -> str:
    return f'export const A = () => <div className="{classes}" />;\n'


def tsx_each(*classes: str) -> str:
    """Story 7.3b: one element per class string (`class-contrast` pairs only the classes of one element)."""
    body = "".join(f'<div className="{c}" />' for c in classes)
    return f"export const A = () => <>{body}</>;\n"


def bridge_doc(mappings: dict[str, Any] | None = None, *, approved: bool = True, **parts: Any) -> dict[str, Any]:
    doc: dict[str, Any] = {**seed_token_bridge(), "mappings": dict(mappings or {}), **parts}
    if approved:
        doc.update(owner=OWNER, reviewer=REVIEWER, approvedOn=APPROVED_ON, approvedDigest=bridge_digest(doc))
    return doc


def full_bridge_doc(extra: dict[str, Any] | None = None, *, approved: bool = True, **parts: Any) -> dict[str, Any]:
    """Story 7.3a: the «đủ vai trò» bridge plus `extra` mappings (`tokenSources` [`TOKENS_CSS`], themes light/dark)."""
    sources = [TOKENS_CSS, *parts.pop("tokenSources", [])]
    parts.setdefault("themes", dict(THEMES))
    return bridge_doc({**FULL_ROLE_TOKENS, **(extra or {})}, approved=approved, tokenSources=sources, **parts)


def write_bridge(repo: Path, doc: dict[str, Any]) -> None:
    path = repo / BRIDGE_REL
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
    css = repo / TOKENS_CSS
    if TOKENS_CSS in doc.get("tokenSources", []) and not css.exists():  # Story 7.3a: values passing every pair
        scoped = {k: v for s in doc.get("scopes", []) for k, v in s.get("mappings", {}).items()}
        css.parent.mkdir(parents=True, exist_ok=True)
        themes = {k: v for k, v in (doc.get("themes") or THEMES).items() if k in THEMES}  # Framework themes only
        css.write_text(token_css({**doc["mappings"], **scoped}, themes), encoding="utf-8")


def with_web_scope(repo: Path, **extra: Any) -> None:
    """The project config with one App scope `web` (`src`)."""
    path = repo / "design.config.json"
    cfg = json.loads(path.read_text(encoding="utf-8"))
    cfg.update(scopes=[{"name": APP_SCOPE, "sourceRoots": ["src"]}], **extra)
    path.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")


def bridged_project(enterprise: Path, tmp_path: Path, files: dict[str, str],
                    doc: dict[str, Any] | None, *, tailwind: str | None = TAILWIND_CONFIG) -> Path:
    repo = _project(enterprise, tmp_path, {**({"tailwind.config.js": tailwind} if tailwind is not None else {}),
                                           **files})
    with_web_scope(repo)
    if doc is not None:
        write_bridge(repo, doc)
    return repo
