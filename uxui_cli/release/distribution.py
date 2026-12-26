"""Source and thin consumer distribution trees, MANIFEST.json build and check (FR-10, D-01..D-06).

Moved from `uxui_cli/release_builder.py` (Story 1.2c). `check_manifest` (alpha.1 `tools/common.py`, error
text unchanged) lives in `frameworkdata` since Story 3.1 and is re-exported here.
"""
from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

# check_manifest: re-exported from `frameworkdata` (moved there in Story 3.1 so `verify` can use it).
from uxui_cli.frameworkdata import check_manifest, is_built_payload_path
from uxui_cli.kernel import (
    IGNORED_DIRS,
    RUNTIME_API_VERSION,
    VERSION,
    InvalidError,
    load_json,
    require,
    sha256_file,
    write_json,
)
from uxui_cli.tokens import BUNDLE_FILE

CONSUMER_DIRS = {
    "core",
    "profiles",
    "patterns",
    "governance",
    "testing",
    "templates",
    "images",
    "tokens",
    "schemas",
    "references",
    "skills",
    "workflows",
}
CONSUMER_TOP_FILES = {
    "README.md",
    "RULEBOOK.md",
    "AGENTS.md",
    "DESIGN.md",
    "CHANGELOG.md",
    "RELEASE.md",
    "LICENSE-NOTICE.md",
    "LICENSE",
    "NOTICE",
    "rule-index.json",
    ".editorconfig",
}
# Story 3.2 (AD-2, audit MV-01): the Runtime is data only. No consumer distribution file (consumer ZIP and
# `uxui_cli/_data/runtime`) is code a machine could run: these suffixes and executable mode bits never ship.
RUNTIME_CODE_SUFFIXES = (".py", ".pyc", ".sh", ".js", ".mjs", ".cjs")
# alpha.13 (plan item 4a): the only exception, by exact path. The browser probes are text a person or a browser driver
# loads into the page under test; no uxui command, hook or package script runs them, and they never carry an execute bit.
RUNTIME_PAGE_SCRIPTS = frozenset({
    "testing/probe-base.js", "testing/phone-probe.js", "testing/density-probe.js", "testing/focus-probe.js",
})
# Any of the owner/group/other execute bits.
EXECUTABLE_MODE_BITS = 0o111
# Story 8.5 (FR-31, AD-3; audit SA-12, TP-19): the Runtime holds only data read at run time. Host adapter
# packages (`adapters/`, published as their own release ZIPs) are not in CONSUMER_DIRS, and these generated
# files stay in the source tree for Maintainers but never ship in the consumer ZIP or `_data/runtime`.
SOURCE_ONLY_FILES = frozenset({f"tokens/{BUNDLE_FILE}"})
# Distribution kinds; a tree without a root MANIFEST.json is a source tree (the Framework checkout).
SOURCE_KIND, CONSUMER_KIND = "source", "consumer"
# Top-level directories never shipped in a distribution (evidence, build output, scratch, Consumer state).
EXCLUDED_TOP_DIRS = ("verification", "dist", "work", ".uxui")


def iter_repo_files(root: Path) -> list[Path]:
    out: list[Path] = []
    for p in sorted(root.rglob("*")):
        rel_parts = p.relative_to(root).parts
        if any(x in IGNORED_DIRS for x in rel_parts):
            continue
        if p.is_symlink():
            raise InvalidError(f"Symlink forbidden in distribution source: {p.relative_to(root)}")
        if p.is_file():
            out.append(p)
    return out


def build_manifest(root: Path, *, kind: str, version: str) -> dict[str, Any]:
    files_map = {
        p.relative_to(root).as_posix(): sha256_file(p)
        for p in iter_repo_files(root)
        if p.name != "MANIFEST.json"
    }
    return {
        "version": version,
        "runtimeApiVersion": RUNTIME_API_VERSION,
        "kind": kind,
        "files": files_map,
    }


def _is_code(rel: Path) -> bool:
    return rel.suffix.lower() in RUNTIME_CODE_SUFFIXES and rel.as_posix() not in RUNTIME_PAGE_SCRIPTS


def _ships(rel: Path, kind: str) -> bool:
    parts = rel.parts
    if rel.name == "MANIFEST.json" or parts[0] in EXCLUDED_TOP_DIRS or "vendor" in parts:
        return False
    if is_built_payload_path(rel.as_posix()):  # untracked payload build output (AD-3, Story 1.6a)
        return False
    if kind == SOURCE_KIND:
        return True
    if rel.as_posix() in SOURCE_ONLY_FILES or _is_code(rel):
        return False
    return parts[0] in CONSUMER_DIRS or rel.as_posix() in CONSUMER_TOP_FILES


def ships_in(rel: str, kind: str) -> bool:
    """Whether the tree-relative POSIX path `rel` is part of a distribution of `kind`."""
    return _ships(Path(rel), kind)


def tree_kind(root: Path) -> str:
    """`kind` of the root MANIFEST.json of a distribution tree; `source` for a tree without one (a checkout)."""
    manifest = Path(root) / "MANIFEST.json"
    return str(load_json(manifest).get("kind", SOURCE_KIND)) if manifest.is_file() else SOURCE_KIND


def runtime_code_files(tree: Path) -> list[str]:
    """Files of a Runtime tree that are code (a `RUNTIME_CODE_SUFFIXES` suffix, `RUNTIME_PAGE_SCRIPTS` aside) or carry
    an execute bit."""
    base = Path(tree)
    return [
        p.relative_to(base).as_posix()
        for p in sorted(base.rglob("*"))
        if p.is_file() and (_is_code(p.relative_to(base)) or p.stat().st_mode & EXECUTABLE_MODE_BITS)
    ]


def populate_distribution(source_root: Path, out_dir: Path, *, kind: str, version: str = VERSION) -> Path:
    src = Path(source_root).resolve()
    out = Path(out_dir).resolve()
    require(kind in (SOURCE_KIND, CONSUMER_KIND), f"Unsupported distribution kind: {kind}")
    require(not out.exists(), f"Output directory already exists: {out}")
    out.mkdir(parents=True, exist_ok=True)

    for p in iter_repo_files(src):
        rel = p.relative_to(src)
        if not _ships(rel, kind):
            continue
        dst = out / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(p, dst)

    # Keep rule-index.json version aligned with stamped release version
    ri_path = out / "rule-index.json"
    if ri_path.is_file():
        ri = load_json(ri_path)
        if ri.get("version") != version:
            ri["version"] = version
            write_json(ri_path, ri)

    if kind == CONSUMER_KIND:
        code = runtime_code_files(out)
        require(not code, "Runtime must hold data only; code or executable files: " + ", ".join(code))
    write_json(out / "MANIFEST.json", build_manifest(out, kind=kind, version=version))
    return out
