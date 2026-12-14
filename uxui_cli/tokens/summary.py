"""Token summary service of MCP `uxui_tokens` (AD-23, Story 4.1b; alpha.1 `mcp_server._tokens_summary`).

No CLI command calls it (alpha.1 has none). It reads Framework token data of the project's Runtime
(Story 3.3, AD-4: the verified bytes of `frameworkdata.open_runtime`), each file falling back to the bundled copy;
never Consumer source files (AD-14). Story 8.5 (FR-31): the Runtime no longer ships the resolved bundle file;
`bundleKeys` are the keys of the mode structure `resolved_bundle` builds in memory from the Runtime's token sources.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ..frameworkdata import (
    RUNTIME_TRUST_FIELD,
    OpenedRuntime,
    TrustCatalog,
    framework_text,
    open_bundled_runtime,
    open_runtime,
)
from ..kernel import parse_json, request_arg
from .css import resolved_bundle
from .sources import BASE

# Framework token data files the summary reads, relative to a Runtime tree.
TOKENS_DIR = "tokens"
MODES_REL = "tokens/modes.json"
CONTRAST_PAIRS_REL = "tokens/contrast-pairs.json"
# CSS outputs a Consumer repo links, as installed by `init` (alpha.1 reported these fixed paths).
CSS_FILES = ("vendor/rulebook/tokens/tokens.css", "vendor/rulebook/tokens/runtime.css")
# A project argument left out means the current directory (alpha.1 `--project` default).
DEFAULT_PROJECT = Path(".")


@dataclass(frozen=True)
class TokensRequest:
    # The project root as given: `tokens` never locates a root (Story 1.2b); MCP passes the root it resolved.
    project: Path = field(default=DEFAULT_PROJECT, metadata=request_arg(mcp_name="projectPath"))  # alpha.1 name


def _data(runtime: OpenedRuntime, rel: str) -> Any:
    return runtime.read_json(rel) if runtime.has(rel) else parse_json(framework_text(rel))


def _bundle(runtime: OpenedRuntime) -> dict[str, Any]:
    """The resolved mode structure of the Runtime's token sources; the CLI install's own when one is missing."""
    sources = (*BASE, "modes.json")
    data = runtime if all(runtime.has(f"{TOKENS_DIR}/{name}") for name in sources) else open_bundled_runtime()
    with data.materialized(f"{TOKENS_DIR}/") as snapshot:
        return resolved_bundle(snapshot / TOKENS_DIR, version=data.version)


def tokens_summary(runtime: OpenedRuntime) -> dict[str, Any]:
    """Modes, contrast pair count, bundle keys and CSS paths of the token data of `runtime`."""
    modes = _data(runtime, MODES_REL)
    pairs = _data(runtime, CONTRAST_PAIRS_REL)
    bundle = _bundle(runtime)
    return {
        "runtimeRoot": str(runtime.source),
        RUNTIME_TRUST_FIELD: runtime.trust,  # Story 4.4
        "modes": modes,
        "contrastPairCount": len(pairs),
        "bundleKeys": sorted(bundle.keys()),
        "cssFiles": list(CSS_FILES),
    }


def run_tokens(req: TokensRequest, *, trust_catalog: TrustCatalog | None = None) -> dict[str, Any]:
    """`trust_catalog` (Story 3.3): wiring from the console entry point; None trusts no catalog entry."""
    return tokens_summary(open_runtime(req.project, trust_catalog or TrustCatalog(())))
