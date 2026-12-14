"""The semantic token set an export is rendered from (Story 6.8; FR-23; AD-14, AD-15).

`TokenSet` holds what every export format needs: each semantic token path with its `$type`, and its resolved CSS
value in every mode combination of the token source (`brand/theme/density`). `token_set_from_dir` reads a token
directory (the Framework's `tokens/` or a private snapshot of the pinned Runtime); `token_set_from_runtime` reads
the verified bytes of an `OpenedRuntime`, never the Consumer repo (AD-14).
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Mapping

from ..frameworkdata import OpenedRuntime
from .css import css_val
from .model import css_name
from .sources import AXIS_DEFAULTS, combinations, get_base, overlays

SEMANTIC_PREFIX = "semantic."
# Token directory inside a Runtime tree.
RUNTIME_TOKEN_DIR = "tokens"


@dataclass(frozen=True)
class TokenSet:
    """Semantic tokens: path (without `semantic.`) -> `$type`, and mode key -> path -> resolved CSS value."""

    types: Mapping[str, str]
    modes: Mapping[str, Mapping[str, str]]
    default_mode: str

    @property
    def paths(self) -> list[str]:
        return sorted(self.types)

    def css_var(self, path: str) -> str:
        """`var(--ds-semantic-…)` of a semantic path (the CSS custom property `tokens.css` declares)."""
        return "var(" + css_name(SEMANTIC_PREFIX + path) + ")"


def default_mode_key() -> str:
    """`brand/theme/density` of the default mode of every axis (the `:root` values)."""
    return "/".join(default for _, default in AXIS_DEFAULTS)


def token_set_from_dir(token_dir: Path) -> TokenSet:
    """Semantic token set of the token source in `token_dir` (base layers, mode catalog, overlays)."""
    td = Path(token_dir)
    _, base = get_base(td)
    types = {k[len(SEMANTIC_PREFIX):]: v["$type"] for k, v in base.items() if k.startswith(SEMANTIC_PREFIX)}
    modes: dict[str, dict[str, str]] = {}
    for key, flat, res in combinations(base, overlays(td, base)):
        modes[key] = {path: css_val(flat[SEMANTIC_PREFIX + path]["$type"], res[SEMANTIC_PREFIX + path]) for path in types}
    return TokenSet(types=dict(sorted(types.items())), modes=dict(sorted(modes.items())), default_mode=default_mode_key())


def token_set_from_runtime(runtime: OpenedRuntime) -> TokenSet:
    """Semantic token set of the verified bytes of `runtime` (read from a private snapshot, AD-21)."""
    with runtime.materialized() as root:
        return token_set_from_dir(root / RUNTIME_TOKEN_DIR)
