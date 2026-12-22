"""CycloneDX SBOM of the CLI's runtime dependencies, read from the hash-locked file the wheel ships (audit TP-12).

The components come from `uxui_cli/frameworkdata/runtime-requirements.txt` (`tools/lock_dependencies.py` writes it from
`pyproject.toml`), so every transitive package is listed with the SHA-256 values `pip install --require-hashes` accepts.
A locked file without a known license, an unpinned line or a line without a hash stops the release build: an SBOM is
never written with a gap in it.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from uxui_cli.kernel import PRODUCT_NAME, InvalidError

# The locked runtime dependencies, relative to the Framework root.
RUNTIME_REQUIREMENTS_REL = "uxui_cli/frameworkdata/runtime-requirements.txt"
# SPDX license of each runtime package, from the package's own metadata on the index. The lock format has no license
# field, so a new package needs a line here (the build names the missing one).
DEPENDENCY_LICENSES = {
    "attrs": "MIT",
    "defusedxml": "PSF-2.0",
    "jsonschema": "MIT",
    "jsonschema-specifications": "MIT",
    "markdown-it-py": "MIT",
    "mdurl": "MIT",
    "pyyaml": "MIT",
    "referencing": "MIT",
    "rpds-py": "MIT",
    "tinycss2": "BSD-3-Clause",
    "tree-sitter": "MIT",
    "tree-sitter-typescript": "MIT",
    "typing-extensions": "PSF-2.0",
    "webencodings": "BSD-3-Clause",
}
# CycloneDX property naming the environment marker of a package that only some interpreters install.
MARKER_PROPERTY = "uxui-engineering:environment-marker"
_PIN_RE = re.compile(r"([A-Za-z0-9][A-Za-z0-9._-]*)==([^\s;]+)(?:\s*;\s*(.+))?")
_HASH_RE = re.compile(r"--hash=sha256:([0-9a-f]{64})")


@dataclass(frozen=True)
class LockedRequirement:
    name: str
    version: str
    marker: str
    sha256: tuple[str, ...]


def _logical_lines(text: str) -> list[str]:
    """Requirement lines with their `\\` continuations joined; comments and blank lines left out."""
    out: list[str] = []
    parts: list[str] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts.append(line.removesuffix("\\").strip())
        if not line.endswith("\\"):
            out.append(" ".join(parts))
            parts = []
    return out + ([" ".join(parts)] if parts else [])


def parse_locked_requirements(text: str) -> list[LockedRequirement]:
    """Every package of a hash-locked requirements file; a line that is not `name==version --hash=...` is refused."""
    out: list[LockedRequirement] = []
    for line in _logical_lines(text):
        spec, *options = re.split(r"\s+(?=--)", line)
        pin = _PIN_RE.fullmatch(spec)
        hashes = [_HASH_RE.fullmatch(option) for option in options]
        if pin is None or not hashes or not all(hashes):
            raise InvalidError(f"Locked requirement is not pinned with SHA-256 hashes: {spec}")
        out.append(LockedRequirement(pin[1], pin[2], (pin[3] or "").strip(), tuple(m[1] for m in hashes if m)))
    return out


def _component(req: LockedRequirement) -> dict[str, Any]:
    license_id = DEPENDENCY_LICENSES.get(req.name)
    if license_id is None:
        raise InvalidError(f"No license recorded for the locked dependency {req.name} (uxui_cli/release/sbom.py)")
    component: dict[str, Any] = {
        "type": "library",
        "name": req.name,
        "version": req.version,
        "purl": f"pkg:pypi/{req.name}@{req.version}",
        "licenses": [{"license": {"id": license_id}}],
        # One package version has several files (one wheel per platform): their hashes describe the downloads,
        # not the component, so they go on the distribution reference.
        "externalReferences": [{
            "type": "distribution",
            "url": f"https://pypi.org/project/{req.name}/{req.version}/#files",
            "hashes": [{"alg": "SHA-256", "content": digest} for digest in req.sha256],
        }],
    }
    if req.marker:
        component["properties"] = [{"name": MARKER_PROPERTY, "value": req.marker}]
    return component


def build_sbom(version: str, requirements: str) -> dict[str, Any]:
    """Deterministic CycloneDX 1.5 SBOM of the packages in `requirements` (the text of a locked file)."""
    return {
        "bomFormat": "CycloneDX",
        "specVersion": "1.5",
        "version": 1,
        "metadata": {"component": {"type": "application", "name": PRODUCT_NAME, "version": version}},
        "components": [_component(req) for req in parse_locked_requirements(requirements)],
    }


def read_runtime_requirements(source_root: Path) -> str:
    """Text of the locked runtime dependencies of the Framework source being released."""
    path = Path(source_root) / RUNTIME_REQUIREMENTS_REL
    if not path.is_file():
        raise InvalidError(f"Locked dependencies missing: {RUNTIME_REQUIREMENTS_REL} (run `python tools/lock_dependencies.py`)")
    return path.read_text(encoding="utf-8")
