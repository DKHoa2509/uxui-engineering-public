"""The release wheel comes from the git export of the commit being built (Story 1.9b; FR-16, FR-20, AD-18).

`uxui release build` launches no external tool (AD-18): the CI build step builds the wheel from an export
of the commit (`tools/build_release_wheel.py`) and passes it with `--wheel`. The build then checks that
every file of the wheel is the export's (code of `uxui_cli` byte for byte, `_data/runtime` equal to the
Runtime tree it lays out from the same export) before the wheel enters `release-manifest.json` and
`SHA256SUMS.txt`. A wheel built from another commit, a dirty tree or another version never gets in.
"""
from __future__ import annotations

import zipfile
from pathlib import Path

from uxui_cli.frameworkdata import (
    ARTIFACT_MANIFEST_NAME,
    DATA_DIR_REL,
    RUNTIME_DIR_NAME,
    is_built_payload_path,
    load_artifact_manifest,
    runtime_digest,
    tree_bytes,
    tree_digest,
)
from uxui_cli.kernel import ConflictError, InvalidError, pep440_version

# Distribution name as it appears in wheel file names (PEP 427 escapes `-` of `uxui-engineering`).
WHEEL_DIST_NAME = "uxui_engineering"
# The wheel is pure Python for every supported interpreter.
WHEEL_TAG = "py3-none-any"
PACKAGE_DIR = "uxui_cli"
# Maintainer notes inside `uxui_cli/` that no package-data pattern ships.
UNSHIPPED_SUFFIXES = (".md",)
# How many differing paths the MANIFEST_MISMATCH message names.
PROBLEMS_SHOWN = 5


def wheel_file_name(version: str) -> str:
    """`uxui_engineering-<PEP 440 version>-py3-none-any.whl` of a Framework SemVer version."""
    return f"{WHEEL_DIST_NAME}-{pep440_version(version)}-{WHEEL_TAG}.whl"


def check_wheel_name(wheel: Path, version: str) -> Path:
    """The wheel file exists and is named for `version`; checked before anything is written."""
    path = Path(wheel).resolve()
    if not path.is_file():
        raise InvalidError(f"Wheel not found: {path}")
    if path.name != wheel_file_name(version):
        raise InvalidError(
            f"Wheel {path.name} is not the wheel of release {version} ({wheel_file_name(version)})",
            reason_code="RELEASE_VERSION_MISMATCH",
        )
    return path


def _expected_code(source_root: Path) -> dict[str, bytes]:
    """Wheel path -> bytes of every `uxui_cli` file of the export that the wheel ships (payload excluded)."""
    out: dict[str, bytes] = {}
    for p in sorted((Path(source_root) / PACKAGE_DIR).rglob("*")):
        rel = p.relative_to(source_root).as_posix()
        if p.is_file() and not p.name.endswith(UNSHIPPED_SUFFIXES) and not is_built_payload_path(rel):
            out[rel] = p.read_bytes()
    return out


def wheel_problems(wheel: Path, source_root: Path, runtime_tree: Path, version: str) -> list[str]:
    """Every difference between the wheel and what the export `source_root` would put in it."""
    dist_info = f"{WHEEL_DIST_NAME}-{pep440_version(version)}.dist-info/"
    manifest_name = f"{DATA_DIR_REL}/{ARTIFACT_MANIFEST_NAME}"
    runtime_prefix = f"{DATA_DIR_REL}/{RUNTIME_DIR_NAME}/"
    expected = _expected_code(source_root)
    expected.update({runtime_prefix + rel: data for rel, data in tree_bytes(runtime_tree).items()})
    with zipfile.ZipFile(wheel) as zf:
        actual = {n: zf.read(n) for n in zf.namelist() if not n.endswith("/")}
    problems = [f"missing {n}" for n in sorted(set(expected) - set(actual))]
    for name in sorted(actual):
        if name.startswith(dist_info) or name == manifest_name:
            continue
        if name not in expected:
            problems.append(f"not in the commit {name}")
        elif actual[name] != expected[name]:
            problems.append(f"differs from the commit {name}")
    metadata = actual.get(dist_info + "METADATA", b"").decode("utf-8", errors="replace").splitlines()
    if f"Version: {pep440_version(version)}" not in metadata:
        problems.append(f"{dist_info}METADATA does not carry Version: {pep440_version(version)}")
    if manifest_name not in actual:
        problems.append(f"missing {manifest_name}")
    elif runtime_digest(load_artifact_manifest(actual[manifest_name].decode("utf-8"))) != tree_digest(runtime_tree, version=version):
        problems.append(f"{manifest_name} does not describe the Runtime tree of the commit")
    return problems


def require_wheel_from_tree(wheel: Path, source_root: Path, runtime_tree: Path, version: str) -> None:
    """Stop with MANIFEST_MISMATCH unless the wheel holds exactly the export's files."""
    problems = wheel_problems(wheel, source_root, runtime_tree, version)
    if problems:
        shown = "; ".join(problems[:PROBLEMS_SHOWN])
        raise ConflictError(
            f"Wheel {Path(wheel).name} was not built from this commit ({len(problems)} difference(s): {shown}); "
            "build it with `python tools/build_release_wheel.py` from a clean checkout of the commit",
            reason_code="MANIFEST_MISMATCH",
        )
