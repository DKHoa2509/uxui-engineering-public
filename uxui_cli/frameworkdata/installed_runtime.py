"""alpha.1 Pin digest and tree check of a Runtime staged or installed in a project (AD-20, Story 2.1a).

Moved unchanged from `uxui_cli/lifecycle.py`: the Pin is the SHA-256 of the tree's `MANIFEST.json`
bytes (`manifestSha256` in the Lock and `packageManifestSha256` in `design.config.json`), and the
tree check keeps the alpha.1 `kind: consumer` requirement. Story 2.11 (FR-7, AD-20; LC-12): the tree check
has no skip list any more: it is `check_runtime_tree` on the descriptor's files, so a file under `node_modules/`,
`.git/` or `__pycache__/` that the Artifact manifest does not list is `MANIFEST_MISMATCH` naming the path, for a
staged Release artifact and for an installed Runtime alike (`status`, `doctor`, `context`, `verify`).
`check_manifest` (the alpha.1 package check of `release` and the verifier's `packagePath`) is unchanged.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from uxui_cli.kernel import (
    IGNORED_DIRS, ConflictError, UxuiError, list_files, load_json, load_source_json, require, sha256_bytes, sha256_file,
)

from .artifact_manifest import (
    DESCRIPTOR_NAME, artifact_manifest_from_legacy, as_recorded, check_runtime_tree, check_tree_bytes, tree_bytes,
)

# Distribution kind a project Runtime must declare in its descriptor (alpha.1 thin consumer).
CONSUMER_KIND = "consumer"


def manifest_sha256(runtime_dir: Path) -> str:
    """Pin digest of a Runtime tree: SHA-256 of its `MANIFEST.json` bytes (alpha.1)."""
    return sha256_file(runtime_dir / DESCRIPTOR_NAME)


def descriptor_sha256(data: bytes, pin: Any) -> str:
    """SHA-256 of an installed `MANIFEST.json` as the alpha.1 Pin `pin` names it: that of its LF form when it equals the
    Pin (git checked the file out with CRLF line endings), else that of the bytes."""
    lf = sha256_bytes(data.replace(b"\r\n", b"\n"))
    return lf if lf == pin else sha256_bytes(data)


def verify_package_manifest(pkg_root: Path, manifest: dict[str, Any]) -> None:
    """Raise `ConflictError` unless `manifest` is a consumer descriptor listing exactly the tree's files (no skip list)."""
    _check_consumer_package(pkg_root, manifest)
    check_runtime_tree(pkg_root, artifact_manifest_from_legacy(manifest))


def _check_consumer_package(pkg_root: Path, manifest: dict[str, Any]) -> None:
    require(isinstance(manifest, dict) and "version" in manifest and "files" in manifest, "Malformed MANIFEST.json", exc_cls=ConflictError, reason_code="MALFORMED_MANIFEST")
    require(manifest.get("kind") == CONSUMER_KIND, f"Expected thin consumer distribution, got kind={manifest.get('kind')!r}", exc_cls=ConflictError, reason_code="WRONG_DISTRIBUTION_KIND")
    for p in sorted(pkg_root.rglob("*")):
        if p.is_symlink():
            raise ConflictError(f"Symlink forbidden inside package: {p.relative_to(pkg_root)}", reason_code="SYMLINK_FORBIDDEN")


def verify_installed_runtime_integrity(vendor_dir: Path, expected_manifest_sha: str | None) -> tuple[bool, str | None]:
    """Deep-verify BOTH MANIFEST.json SHA-256 and every file hash inside vendor/rulebook (tamper detection).

    A file git checked out with CRLF line endings is no difference (`descriptor_sha256`, `as_recorded`)."""
    m_path = vendor_dir / DESCRIPTOR_NAME
    if not vendor_dir.is_dir() or not m_path.is_file():
        return False, "Installed vendor/rulebook or MANIFEST.json missing"
    actual_m_sha = descriptor_sha256(m_path.read_bytes(), expected_manifest_sha)
    if expected_manifest_sha and actual_m_sha != expected_manifest_sha:
        return False, f"MANIFEST.json digest mismatch: lock={expected_manifest_sha}, actual={actual_m_sha}"
    try:
        manifest = load_json(m_path)
        _check_consumer_package(vendor_dir, manifest)
        recorded = artifact_manifest_from_legacy(manifest)
        check_tree_bytes(as_recorded(tree_bytes(vendor_dir), recorded), recorded)
    except UxuiError as e:
        return False, str(e)
    return True, None


def check_manifest(root: Path, *, version: str) -> dict[str, Any]:
    """alpha.1 package manifest check (moved from `release`, Story 3.1): version, no symlinks, exact file list and SHA-256."""
    base = Path(root)
    manifest = load_source_json(base / "MANIFEST.json")
    require(manifest["version"] == version, "Manifest version mismatch")
    for p in base.rglob("*"):
        if any(x in IGNORED_DIRS for x in p.relative_to(base).parts):
            continue
        require(not p.is_symlink(), "Symlinks forbidden in package")
    actual = {p.relative_to(base).as_posix(): sha256_file(p) for p in list_files(base) if p.name != "MANIFEST.json"}
    require(manifest["files"] == actual, "Manifest file list or SHA-256 mismatch")
    return manifest
