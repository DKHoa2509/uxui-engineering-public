"""Where the CLI install takes Framework data from when no Release artifact is given (Story 1.6b; AD-3, AD-20).

`stage_bundled_runtime` copies the bundled Runtime payload for `uxui init` without `--artifact`, so
`init` never rebuilds a tree from source (no `release` call) and installs the same bytes as the
consumer ZIP of the same commit. `framework_source_root` is the Framework source checkout this CLI
runs from: input of the payload generator, `uxui release build` and Verify gói (never a data read).
"""
from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

from uxui_cli.kernel import FRAMEWORK_ROOT, ConflictError

from .artifact_manifest import check_runtime_tree
from .bundled import INSTALLER_BYTECODE_DIRS, bundled_artifact_manifest, bundled_runtime_dir


def framework_source_root() -> Path:
    """The directory above `uxui_cli`: the source checkout for the generator and `release build`.

    Story 1.7: Verify gói uses `source_checkout_root()` instead (None in a wheel install). In a wheel
    install this is site-packages; Story 1.8 makes `release build` refuse it (`NOT_A_FRAMEWORK_CHECKOUT`).
    """
    return FRAMEWORK_ROOT


def stage_bundled_runtime(dest_dir: Path, *, version: str) -> dict[str, Any]:
    """Copy `_data/runtime` to `dest_dir` (must not exist) and check the copy; returns the Artifact manifest.

    The bundled payload has one version; another `version` needs a Release artifact (`--artifact`).
    """
    manifest = bundled_artifact_manifest()
    if manifest["version"] != version:
        raise ConflictError(
            f"Requested --version {version} does not match the Runtime bundled with this CLI ({manifest['version']}); "
            "pass --artifact <consumer zip> --sha256 <digest> to install another version",
            reason_code="VERSION_MISMATCH",
        )
    shutil.copytree(bundled_runtime_dir(), dest_dir, ignore=shutil.ignore_patterns(*INSTALLER_BYTECODE_DIRS))
    check_runtime_tree(dest_dir, manifest)
    return manifest
