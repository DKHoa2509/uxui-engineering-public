"""The one Runtime payload generator (AD-3, AD-15, AD-20; Story 1.6a).

`build_runtime_tree` is the only code that lays out a Runtime tree: the consumer ZIP of the release
bundle and `uxui_cli/_data/runtime` are both its output. `build_runtime_payload` writes the tree and
its Artifact manifest into the data package that `frameworkdata` reads. `check_payload_current` is the
Verify gói check that the bundled payload equals what the generator makes from the source tree now.
"""
from __future__ import annotations

import shutil
import tempfile
import uuid
from pathlib import Path
from typing import Any

from uxui_cli.frameworkdata import (
    ARTIFACT_MANIFEST_NAME,
    REBUILD_COMMAND,
    RUNTIME_DIR_NAME,
    artifact_manifest_from_tree,
    bundled_artifact_manifest,
    bundled_runtime_digest,
    check_bundled_payload,
    check_runtime_tree,
    payload_output_dir,
    runtime_digest,
    tree_digest,
    validate_artifact_manifest,
)
from uxui_cli.kernel import VERSION, ConflictError, generated_marker_text, write_json

from .distribution import populate_distribution

# Repo-relative path of the generator script; named in the Artifact manifest marker (AD-15).
PAYLOAD_GENERATOR = "tools/build_runtime_payload.py"
# Distribution kind whose tree is the Runtime (alpha.1 thin consumer layout).
RUNTIME_KIND = "consumer"


def build_runtime_tree(source_root: Path, out_dir: Path, *, version: str = VERSION) -> Path:
    """Lay out the Runtime tree (consumer data plus its root MANIFEST.json) of `source_root` in `out_dir`."""
    return populate_distribution(source_root, out_dir, kind=RUNTIME_KIND, version=version)


def build_runtime_payload(source_root: Path, *, version: str = VERSION, data_dir: Path | None = None) -> dict[str, Any]:
    """Write `<data>/runtime` and `<data>/artifact-manifest.json`; replaces a previous build."""
    data = Path(data_dir) if data_dir is not None else payload_output_dir()
    runtime = data / RUNTIME_DIR_NAME
    staging = data / f".staging-{uuid.uuid4().hex}"
    try:
        build_runtime_tree(source_root, staging, version=version)
        manifest = validate_artifact_manifest(
            artifact_manifest_from_tree(staging, version=version, generated=generated_marker_text(PAYLOAD_GENERATOR))
        )
        check_runtime_tree(staging, manifest)
        if runtime.exists():
            shutil.rmtree(runtime)
        staging.replace(runtime)
        write_json(data / ARTIFACT_MANIFEST_NAME, manifest)
    finally:
        shutil.rmtree(staging, ignore_errors=True)
    return {
        "runtimeDir": str(runtime),
        "artifactManifest": str(data / ARTIFACT_MANIFEST_NAME),
        "version": version,
        "files": len(manifest["files"]),
        "runtimeDigest": runtime_digest(manifest),
    }


def generated_runtime_digest(source_root: Path, *, version: str = VERSION) -> str:
    """Runtime digest of the tree the generator would make from `source_root` now (built in a temp dir)."""
    with tempfile.TemporaryDirectory(prefix="uxui-payload-") as tmp:
        tree = build_runtime_tree(source_root, Path(tmp) / RUNTIME_DIR_NAME, version=version)
        return tree_digest(tree, version=version)


def check_payload_current(source_root: Path, *, version: str = VERSION) -> dict[str, str]:
    """Verify gói (AD-3): generator output digest == `_data` digest, and `_data` matches its Artifact manifest."""
    data_digest = bundled_runtime_digest()
    generator_digest = generated_runtime_digest(source_root, version=version)
    if generator_digest != data_digest:
        raise ConflictError(
            f"Runtime payload drift: generator output digest {generator_digest} != _data digest {data_digest}; "
            f"run `{REBUILD_COMMAND}`",
            reason_code="MANIFEST_MISMATCH",
        )
    check_bundled_payload()
    if runtime_digest(bundled_artifact_manifest()) != generator_digest:
        raise ConflictError(f"Runtime payload Artifact manifest is stale; run `{REBUILD_COMMAND}`", reason_code="MANIFEST_MISMATCH")
    return {"generatorDigest": generator_digest, "dataDigest": data_digest}
