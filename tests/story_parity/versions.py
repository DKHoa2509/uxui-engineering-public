"""Framework version masking for the pre-story vs this-checkout parity tests (R1 release prep, `4.0.0-alpha.2`).

Each side prints its own `uxui_cli.kernel.VERSION` (`cliVersion`, MCP `serverInfo.version`, the version stamped
into the Runtime texts it bundles, `runtimeVersion`). A version bump changes all of them on purpose and nothing
else, so both sides compare every occurrence of the versions a side may print as one token. A version that only
one side prints where the other prints something else still fails. Values of `CONFIG_VERSION_KEYS` are the Consumer
config's own text (the Reference consumers pin `rulebookVersion` 4.0.0-alpha.1), so they stay literal on both sides.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from uxui_cli.kernel import pep440_version

VERSION_TOKEN = "<FRAMEWORK_VERSION>"
VERSION_FILE_REL = "uxui_cli/kernel/version.py"
CONFIG_VERSION_KEYS = frozenset({"rulebookVersion"})
_VERSION_RE = re.compile(r'^VERSION = "([^"]+)"$', re.M)


def code_version(code_root: Path) -> str:
    """`VERSION` declared by the checkout or clone at `code_root`."""
    found = _VERSION_RE.search((Path(code_root) / VERSION_FILE_REL).read_text(encoding="utf-8"))
    if not found:
        raise ValueError(f"{code_root}: no VERSION in {VERSION_FILE_REL}")
    return found.group(1)


def mask_versions(value: Any, versions: tuple[str, ...]) -> Any:
    """`value` with every spelling (SemVer and PEP 440) of each of `versions` replaced by `VERSION_TOKEN`."""
    spellings = sorted({s for v in versions for s in (v, pep440_version(v))}, key=len, reverse=True)
    if isinstance(value, dict):
        return {k: v if k in CONFIG_VERSION_KEYS else mask_versions(v, versions) for k, v in value.items()}
    if isinstance(value, list):
        return [mask_versions(v, versions) for v in value]
    if isinstance(value, tuple):
        return tuple(mask_versions(v, versions) for v in value)
    if isinstance(value, str):
        for s in spellings:
            value = value.replace(s, VERSION_TOKEN)
    return value
