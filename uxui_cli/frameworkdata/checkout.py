"""Is this CLI running from a Framework source checkout or from an installed wheel? (Story 1.7; AD-3, FR-19).

A source checkout (or an editable install of one) has the Framework sources next to `uxui_cli`; a
wheel install has only `uxui_cli` in site-packages. Verify gói and the missing-payload message
depend on the answer; Framework data itself is always read from `_data/runtime` (`bundled.py`).
"""
from __future__ import annotations

from pathlib import Path

from uxui_cli.kernel import FRAMEWORK_ROOT

# The payload generator script, repo-relative. Only a source checkout has it.
GENERATOR_SCRIPT = "tools/build_runtime_payload.py"
# Files that exist at the root of a Framework source checkout and never next to an installed
# `uxui_cli` in site-packages: the packaging config and the payload generator.
SOURCE_CHECKOUT_MARKERS = ("pyproject.toml", GENERATOR_SCRIPT)


def is_source_checkout(root: Path) -> bool:
    """True when `root` holds every source checkout marker."""
    return all((Path(root) / marker).is_file() for marker in SOURCE_CHECKOUT_MARKERS)


def source_checkout_root() -> Path | None:
    """The Framework source checkout this CLI runs from, or None for a wheel install."""
    return FRAMEWORK_ROOT if is_source_checkout(FRAMEWORK_ROOT) else None
