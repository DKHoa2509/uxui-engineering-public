"""Story 1.5 audit regression TP-04 (`proof: baseline-cli`, FR-17, AD-15): one version in every
Release artifact.

Calls the CLI only through `tests.ledger.cli.run_cli` with alpha.1 commands and flags, and imports
nothing from `uxui_cli`: the audit-regression-proof job runs this file under the alpha.1 interpreter,
where it must fail by assertion. The version checklist is read as a data file (`tests/version`).
"""
from __future__ import annotations

import fnmatch
import json
import zipfile
from pathlib import Path

from tests.ledger.cli import clone_framework, run_cli
from tests.ledger.constants import finding_marker
from tests.version import load_checklist, scan_files

ADAPTER_KIND_PREFIX = "adapter-"


def _zip_texts(zip_path: Path, kind: str, wanted: object) -> tuple[dict[str, str], dict[str, object]]:
    """(checklist files by repo-relative path, parsed MANIFEST.json or {}) of one release ZIP."""
    texts: dict[str, str] = {}
    manifest: dict[str, object] = {}
    base = f"adapters/{kind[len(ADAPTER_KIND_PREFIX):]}/" if kind.startswith(ADAPTER_KIND_PREFIX) else ""
    with zipfile.ZipFile(zip_path) as zf:
        for name in zf.namelist():
            rel = base + name.split("/", 1)[1]
            if rel == "MANIFEST.json":
                manifest = json.loads(zf.read(name).decode("utf-8"))
            elif wanted(rel):
                texts[rel] = zf.read(name).decode("utf-8")
    return texts, manifest


def test_TP_04_version_stamped_everywhere(tmp_path: Path) -> None:
    # Story 1.8: a release is built from a clean git checkout; a clone keeps the test independent of the
    # developer's work tree (TP-15). The clone's own CLI builds it.
    clone = clone_framework(tmp_path / "framework")
    shown = run_cli("--version", code_root=clone, cwd=tmp_path)
    assert shown.returncode == 0, shown.stderr
    expected = shown.stdout.split()[-1]
    out = tmp_path / "release"
    built = run_cli("release", "build", "--out", str(out), "--json", code_root=clone, cwd=tmp_path)
    assert built.returncode == 0, built.stdout + built.stderr
    checklist = load_checklist()
    patterns = [e["path"] for part in ("stamped", "generated") for e in checklist[part]]

    def wanted(rel: str) -> bool:
        return any(fnmatch.fnmatchcase(rel, p) for p in patterns)

    release_manifest = json.loads((out / "release-manifest.json").read_text(encoding="utf-8"))
    problems: list[str] = []
    if release_manifest["version"] != expected:
        problems.append(f"release-manifest.json: version {release_manifest['version']!r} != {expected}")
    for name, meta in sorted(release_manifest["artifacts"].items()):
        if expected not in name:
            problems.append(f"{name}: file name does not carry {expected}")
        if meta["kind"] == "sbom":
            sbom = json.loads((out / name).read_text(encoding="utf-8"))
            if sbom["metadata"]["component"]["version"] != expected:
                problems.append(f"{name}: component version {sbom['metadata']['component']['version']!r} != {expected}")
            continue
        texts, manifest = _zip_texts(out / name, meta["kind"], wanted)
        if manifest and manifest.get("version") != expected:
            problems.append(f"{name}!MANIFEST.json: version {manifest.get('version')!r} != {expected}")
        # The source ZIP ships the whole tree, so every checklist entry must be present there.
        full = meta["kind"] == "source"
        problems.extend(f"{name}!{p}" for p in scan_files(texts, checklist, expected, require_all=full))
    assert problems == [], "\n".join([finding_marker("TP-04"), *problems])
