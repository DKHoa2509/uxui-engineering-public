"""The Runtime payload bundled with the CLI install: `uxui_cli/_data` (AD-3; Story 1.6a).

The only module that reads `_data`, always through `importlib.resources`, so the same code works
in a checkout, an editable install and a wheel install. `_data` is build output of
`tools/build_runtime_payload.py`; only `_data/__init__.py` is tracked.
"""
from __future__ import annotations

from importlib import resources
from importlib.resources.abc import Traversable
from pathlib import Path
from typing import Any

from uxui_cli.kernel import UnavailableError, safe_inside

from .artifact_manifest import check_runtime_tree, load_artifact_manifest, tree_digest
from .checkout import GENERATOR_SCRIPT, source_checkout_root

# Package that holds the payload; its directory is uxui_cli/_data.
DATA_PACKAGE = "uxui_cli._data"
# Runtime tree inside the data package (the same tree as the consumer ZIP).
RUNTIME_DIR_NAME = "runtime"
# Artifact manifest of that tree, next to it (outside the tree it describes).
ARTIFACT_MANIFEST_NAME = "artifact-manifest.json"
# Repo-relative location of the data package; everything under it except the tracked __init__.py is build output.
DATA_DIR_REL = "uxui_cli/_data"
DATA_TRACKED_FILES = frozenset({DATA_DIR_REL + "/__init__.py"})
# Byte-code caches written next to the payload's `.py` files when pip installs the wheel (it compiles
# every `.py`). A Runtime tree never ships them (the distribution skips `kernel.IGNORED_DIRS`), so only
# reads of this bundled payload leave them out; every other Runtime tree is checked with no skip list.
INSTALLER_BYTECODE_DIRS = frozenset({"__pycache__"})
# Command printed when the payload is missing.
REBUILD_COMMAND = f"python {GENERATOR_SCRIPT}"
# What a wheel install (no source to rebuild from) tells the user instead (Story 1.7).
REINSTALL_HINT = "reinstall the uxui-engineering wheel: it ships the payload"
# Reason code of a missing or empty payload (Story 1.6b, AD-3): run level, NOT_RUN, exit 3.
DATA_MISSING_CODE = "FRAMEWORK_DATA_MISSING"


def is_built_payload_path(rel: str) -> bool:
    """True for a repo-relative POSIX path of generated payload output (never shipped as source)."""
    return rel.startswith(DATA_DIR_REL + "/") and rel not in DATA_TRACKED_FILES


def _data_root() -> Traversable:
    return resources.files(DATA_PACKAGE)


def payload_output_dir() -> Path:
    """Directory the payload generator writes to (a source checkout or editable install only)."""
    root = _data_root()
    if not isinstance(root, Path):
        raise UnavailableError(f"{DATA_PACKAGE} is not a directory on disk; build the payload from a Framework checkout")
    return root


def missing_payload(what: str) -> UnavailableError:
    """`FRAMEWORK_DATA_MISSING` naming `what` and the fix (rebuild in a checkout, reinstall a wheel)."""
    return _missing(what)


def _missing(what: str) -> UnavailableError:
    fix = f"run `{REBUILD_COMMAND}` from the Framework checkout" if source_checkout_root() is not None else REINSTALL_HINT
    return UnavailableError(f"Runtime payload missing ({what}); {fix}", reason_code=DATA_MISSING_CODE)


def bundled_runtime() -> Traversable:
    runtime = _data_root().joinpath(RUNTIME_DIR_NAME)
    if not runtime.is_dir() or not any(True for _ in runtime.iterdir()):
        raise _missing(f"{DATA_DIR_REL}/{RUNTIME_DIR_NAME}")
    return runtime


def bundled_runtime_dir() -> Path:
    """`_data/runtime` as a directory on disk: the Framework data root of every CLI command (Story 1.6b)."""
    runtime = bundled_runtime()
    if not isinstance(runtime, Path):
        raise _missing(f"{DATA_DIR_REL}/{RUNTIME_DIR_NAME} is not a directory on disk")
    return runtime


def framework_file(rel: str) -> Path:
    """Path of one Framework data file in the bundled Runtime (e.g. `schemas/design.config.v2.schema.json`)."""
    path = safe_inside(bundled_runtime_dir(), rel)
    if not path.is_file():
        raise _missing(f"{DATA_DIR_REL}/{RUNTIME_DIR_NAME}/{rel}")
    return path


def framework_text(rel: str) -> str:
    """Text of one Framework data file of the bundled Runtime (Story 3.3: callers outside this package get the text,
    never a path into `_data`)."""
    return framework_file(rel).read_text(encoding="utf-8")


def framework_dir(rel: str, pattern: str) -> Path:
    """A Framework data directory of the bundled Runtime holding at least one `pattern` match.

    Epic 1 review M12: a payload that lacks the directory, or holds it empty, is FRAMEWORK_DATA_MISSING,
    never an empty result with exit 0.
    """
    path = safe_inside(bundled_runtime_dir(), rel)
    if not path.is_dir() or next(path.glob(pattern), None) is None:
        raise _missing(f"{DATA_DIR_REL}/{RUNTIME_DIR_NAME}/{rel}/{pattern}")
    return path


def bundled_artifact_manifest() -> dict[str, Any]:
    node = _data_root().joinpath(ARTIFACT_MANIFEST_NAME)
    if not node.is_file():
        raise _missing(f"{DATA_DIR_REL}/{ARTIFACT_MANIFEST_NAME}")
    return load_artifact_manifest(node.read_text(encoding="utf-8"))


def bundled_runtime_digest() -> str:
    """Runtime digest of the bytes now in `_data/runtime` (a byte edited after the build changes it)."""
    return tree_digest(bundled_runtime(), version=bundled_artifact_manifest()["version"], skip_dirs=INSTALLER_BYTECODE_DIRS)


def check_bundled_payload() -> dict[str, Any]:
    """`_data/runtime` matches its bundled Artifact manifest; returns the manifest."""
    manifest = bundled_artifact_manifest()
    check_runtime_tree(bundled_runtime(), manifest, skip_dirs=INSTALLER_BYTECODE_DIRS)
    return manifest
