"""Release artifact intake: checked ZIP extraction (L-04, L-05) and the payload bundled with the CLI.

alpha.1 code moved unchanged from `uxui_cli/lifecycle.py` (Story 2.1c); `_stage_consumer_from_payload`
became `stage_consumer_from_payload`. Story 2.11 (FR-7, FR-9; LC-08, LC-12, LC-14, LC-16): the ZIP is read
from disk exactly once; the SHA-256 check, the archive checks and the extraction all use those bytes, so a file
swapped on disk after the hash is never installed. Member names are checked (`archive_names.py`) before any file
is extracted, and the extracted tree is checked against its Artifact manifest with no skip list (AD-20).
"""
from __future__ import annotations

import io
import shutil
import stat
import zipfile
from pathlib import Path
from typing import Any

from ..frameworkdata import stage_bundled_runtime, verify_package_manifest
from ..kernel import ConflictError, load_json, require, sha256_bytes
from .archive_names import MemberIndex, check_member_name, member_parts

# Archive safety bounds (L-05)
MAX_ARCHIVE_FILES = 2000
MAX_ARCHIVE_UNCOMPRESSED_BYTES = 50 * 1024 * 1024  # 50 MiB
MAX_SINGLE_FILE_BYTES = 10 * 1024 * 1024  # 10 MiB
MAX_COMPRESSION_RATIO = 100.0
# Size of the ZIP file itself, read into memory once (LC-08): the expanded limit plus room for ZIP headers of
# MAX_ARCHIVE_FILES entries, so a stored (uncompressed) archive within the expanded limit always fits.
MAX_ARCHIVE_BYTES = MAX_ARCHIVE_UNCOMPRESSED_BYTES + 16 * 1024 * 1024


def read_artifact_once(artifact: Path) -> bytes:
    """The ZIP bytes, from one open of the file (LC-08); larger than `MAX_ARCHIVE_BYTES` → `ARCHIVE_LIMIT_EXCEEDED`."""
    with artifact.open("rb") as fh:
        data = fh.read(MAX_ARCHIVE_BYTES + 1)
    if len(data) > MAX_ARCHIVE_BYTES:
        raise ConflictError(f"Artifact ZIP larger than {MAX_ARCHIVE_BYTES} bytes", reason_code="ARCHIVE_LIMIT_EXCEEDED")
    return data


def validate_and_extract_zip(
    artifact_zip: Path,
    dest_dir: Path,
    *,
    expected_sha256: str,
) -> tuple[Path, dict[str, Any]]:
    """Verify external SHA-256 BEFORE opening ZIP; reject traversal, symlinks, casefold dupes & zip bombs (L-04, L-05).

    Story 2.11: one read of the file; the hash, the checks and the extraction use the same bytes (LC-08).
    """
    artifact = Path(artifact_zip).resolve()
    require(artifact.is_file(), f"Artifact ZIP not found: {artifact}")
    data = read_artifact_once(artifact)
    actual_sha = sha256_bytes(data)
    if actual_sha != expected_sha256:
        raise ConflictError(
            f"Artifact SHA-256 trust failure: expected={expected_sha256}, actual={actual_sha}",
            reason_code="ARTIFACT_DIGEST_MISMATCH",
        )

    try:
        zf = zipfile.ZipFile(io.BytesIO(data), "r")
    except zipfile.BadZipFile as e:
        raise ConflictError(f"Malformed ZIP archive: {e}", reason_code="MALFORMED_ARCHIVE") from e

    with zf:
        bad = zf.testzip()
        if bad is not None:
            raise ConflictError(f"Corrupted ZIP entry: {bad}", reason_code="CORRUPT_ARCHIVE")

        infos = zf.infolist()
        if not infos or len(infos) > MAX_ARCHIVE_FILES:
            raise ConflictError(
                f"Archive entry count out of bounds: {len(infos)} (max {MAX_ARCHIVE_FILES})",
                reason_code="ARCHIVE_LIMIT_EXCEEDED",
            )

        total_uncompressed = 0
        members = MemberIndex()
        top_dirs: set[str] = set()

        for info in infos:
            name = info.filename
            parts = member_parts(name)
            check_member_name(name, parts)

            # Reject symlinks, FIFOs, device files via Unix external_attr mode bits
            unix_mode = (info.external_attr >> 16) & 0o170000
            if unix_mode != 0 and unix_mode not in (stat.S_IFREG, stat.S_IFDIR):
                raise ConflictError(f"Unsafe special/symlink entry in archive: {name}", reason_code="ARCHIVE_SYMLINK")

            members.add(name, parts, is_dir=info.is_dir())

            if not info.is_dir():
                if info.file_size > MAX_SINGLE_FILE_BYTES:
                    raise ConflictError(f"Archive entry exceeds single-file size limit: {name}", reason_code="ARCHIVE_ZIP_BOMB")
                total_uncompressed += info.file_size
                if total_uncompressed > MAX_ARCHIVE_UNCOMPRESSED_BYTES:
                    raise ConflictError("Archive exceeds expanded size limit (zip bomb guard)", reason_code="ARCHIVE_ZIP_BOMB")
                if info.compress_size > 0 and (info.file_size / info.compress_size) > MAX_COMPRESSION_RATIO and info.file_size > 1_000_000:
                    raise ConflictError(f"Suspicious compression ratio on {name} (zip bomb guard)", reason_code="ARCHIVE_ZIP_BOMB")
            top_dirs.add(parts[0])
        members.check_conflicts()

        dest = Path(dest_dir).resolve()
        dest.mkdir(parents=True, exist_ok=True)
        for info in infos:
            target = (dest / info.filename).resolve()
            if not target.is_relative_to(dest):
                raise ConflictError(f"Extracted path escapes staging dir: {info.filename}", reason_code="ARCHIVE_PATH_TRAVERSAL")
            if info.is_dir():
                target.mkdir(parents=True, exist_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(info, "r") as src, target.open("wb") as dst:
                    shutil.copyfileobj(src, dst)

    # Locate package root containing MANIFEST.json
    pkg_root = dest
    if not (pkg_root / "MANIFEST.json").is_file() and len(top_dirs) == 1:
        candidate = dest / next(iter(top_dirs))
        if (candidate / "MANIFEST.json").is_file():
            pkg_root = candidate

    manifest_path = pkg_root / "MANIFEST.json"
    if not manifest_path.is_file():
        raise ConflictError("Extracted archive missing MANIFEST.json", reason_code="MISSING_MANIFEST")

    manifest = load_json(manifest_path)
    verify_package_manifest(pkg_root, manifest)
    return pkg_root, manifest


def stage_consumer_from_payload(dest_dir: Path, version: str) -> tuple[Path, dict[str, Any]]:
    """Copy the Runtime payload bundled with the CLI install (`init` without `--artifact`; Story 1.6b, AD-3)."""
    stage_bundled_runtime(dest_dir, version=version)
    return dest_dir, load_json(dest_dir / "MANIFEST.json")
