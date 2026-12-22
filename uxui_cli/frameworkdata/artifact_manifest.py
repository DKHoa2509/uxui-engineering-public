"""Artifact manifest of a Runtime tree and the Runtime digest (AD-20, AD-22; Story 1.6a).

A Runtime tree is the consumer data tree: every file plus a root `MANIFEST.json` descriptor in the
alpha.1 format (`version`, `kind`, `files`, ...). The Artifact manifest lists every file of the tree
except that descriptor, which cannot hash itself; the tree check instead requires the descriptor's
`version` and `files` to equal the Artifact manifest's, so no file of the tree goes unchecked.

Runtime digest = SHA-256 of the canonical Artifact manifest: only `version` and `files`, serialised
like every Framework JSON file (sorted keys, indent 2, LF, final newline). No time, no commit.
"""
from __future__ import annotations

from collections.abc import Mapping
from importlib import resources
from importlib.resources.abc import Traversable
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

from uxui_cli.kernel import ConflictError, InvalidError, dump_json, parse_json, sha256_bytes

ARTIFACT_MANIFEST_SCHEMA_VERSION = 1
# JSON Schema of the Artifact manifest, shipped inside this package (AD-22: frameworkdata owns it).
ARTIFACT_MANIFEST_SCHEMA_NAME = "artifact-manifest.schema.json"
# alpha.1 descriptor at the root of every Runtime tree and consumer ZIP.
DESCRIPTOR_NAME = "MANIFEST.json"
# Keys of the canonical form hashed into the Runtime digest (AD-20).
_CANONICAL_KEYS = ("files", "version")


def artifact_manifest_schema() -> dict[str, Any]:
    text = resources.files(__package__).joinpath(ARTIFACT_MANIFEST_SCHEMA_NAME).read_text(encoding="utf-8")
    schema: dict[str, Any] = parse_json(text)
    return schema


def artifact_manifest_errors(obj: Any) -> list[str]:
    """Schema errors of an Artifact manifest (empty = valid)."""
    validator = Draft202012Validator(artifact_manifest_schema())
    errors = sorted(validator.iter_errors(obj), key=lambda e: [str(p) for p in e.path])
    return [f"{'/'.join(str(p) for p in e.path) or '<root>'}: {e.message}" for e in errors]


def validate_artifact_manifest(obj: Any) -> dict[str, Any]:
    errors = artifact_manifest_errors(obj)
    if errors:
        raise InvalidError("Artifact manifest does not match its schema: " + "; ".join(errors),
                           reason_code="MALFORMED_MANIFEST")
    out: dict[str, Any] = obj
    return out


def build_artifact_manifest(version: str, files: Mapping[str, str], *, generated: str | None = None) -> dict[str, Any]:
    manifest: dict[str, Any] = {
        "schemaVersion": ARTIFACT_MANIFEST_SCHEMA_VERSION,
        "version": version,
        "files": dict(sorted(files.items())),
    }
    if generated is not None:
        manifest["generated"] = generated
    return manifest


def artifact_manifest_from_legacy(legacy: Mapping[str, Any]) -> dict[str, Any]:
    """In-memory Artifact manifest of an alpha.1 `MANIFEST.json` (`version`, `kind`, `files`): `kind` dropped."""
    if not isinstance(legacy, Mapping) or not isinstance(legacy.get("files"), Mapping) or "version" not in legacy:
        raise InvalidError("Malformed MANIFEST.json: expected version and files", reason_code="MALFORMED_MANIFEST")
    return validate_artifact_manifest(build_artifact_manifest(str(legacy["version"]), legacy["files"]))


def load_artifact_manifest(text: str) -> dict[str, Any]:
    return validate_artifact_manifest(parse_json(text))


def canonical_manifest_bytes(manifest: Mapping[str, Any]) -> bytes:
    return dump_json({k: manifest[k] for k in _CANONICAL_KEYS}).encode("utf-8")


def runtime_digest(manifest: Mapping[str, Any]) -> str:
    """Runtime digest (AD-20): SHA-256 of the canonical Artifact manifest."""
    return sha256_bytes(canonical_manifest_bytes(manifest))


def _walk(node: Traversable, prefix: str, out: dict[str, bytes], skip_dirs: frozenset[str]) -> None:
    for child in sorted(node.iterdir(), key=lambda c: c.name):
        rel = f"{prefix}{child.name}"
        if child.name in skip_dirs and child.is_dir():
            continue
        if isinstance(child, Path) and child.is_symlink():
            raise ConflictError(f"Symlink forbidden in Runtime tree: {rel}", reason_code="MANIFEST_MISMATCH")
        if child.is_dir():
            _walk(child, rel + "/", out, skip_dirs)
        elif child.is_file():
            out[rel] = child.read_bytes()


def tree_bytes(root: Traversable, *, skip_dirs: frozenset[str] = frozenset()) -> dict[str, bytes]:
    """Every file of a Runtime tree (POSIX relative path -> bytes), descriptor included.

    No skip list by default. Only the CLI's own bundled payload passes `skip_dirs` (installer byte-code, Story 1.7).
    """
    out: dict[str, bytes] = {}
    _walk(root, "", out, skip_dirs)
    return out


def artifact_manifest_from_tree(root: Traversable, *, version: str, generated: str | None = None) -> dict[str, Any]:
    """Artifact manifest of the files present under `root` (the root descriptor is not a listed file)."""
    files = {rel: sha256_bytes(data) for rel, data in tree_bytes(root).items() if rel != DESCRIPTOR_NAME}
    return build_artifact_manifest(version, files, generated=generated)


def tree_digest(root: Traversable, *, version: str, skip_dirs: frozenset[str] = frozenset()) -> str:
    """Runtime digest of the bytes present under `root` (an extracted ZIP, `_data/runtime`, ...)."""
    files = {rel: sha256_bytes(data) for rel, data in tree_bytes(root, skip_dirs=skip_dirs).items() if rel != DESCRIPTOR_NAME}
    return runtime_digest(build_artifact_manifest(version, files))


def as_recorded(data: Mapping[str, bytes], manifest: Mapping[str, Any]) -> dict[str, bytes]:
    """`data` of a Runtime installed in a project, with git's line endings undone (`core.autocrlf` on Windows checks
    text out with CRLF): a file whose LF form has the recorded hash is given in that form, so a reader gets the exact
    bytes the Pin names. Binary data (a NUL byte, git's own test) stays exact. Any other difference stays for
    `check_tree_bytes` to refuse. Never for a Release artifact."""
    recorded = manifest["files"]
    out = dict(data)
    for rel, found in data.items():
        if b"\r\n" in found and b"\0" not in found and rel in recorded and sha256_bytes(found) != recorded[rel]:
            lf = found.replace(b"\r\n", b"\n")
            if sha256_bytes(lf) == recorded[rel]:
                out[rel] = lf
    return out


def check_runtime_tree(root: Traversable, manifest: Mapping[str, Any], *, skip_dirs: frozenset[str] = frozenset()) -> None:
    """Every file under `root` is in `manifest` with its hash, and the root descriptor agrees with it."""
    check_tree_bytes(tree_bytes(root, skip_dirs=skip_dirs), manifest)


def check_tree_bytes(data: Mapping[str, bytes], manifest: Mapping[str, Any]) -> None:
    """`check_runtime_tree` on bytes already read (AD-21: the check runs on the very bytes a reader then uses)."""
    if DESCRIPTOR_NAME not in data:
        raise ConflictError(f"Runtime tree has no {DESCRIPTOR_NAME}", reason_code="MISSING_MANIFEST")
    actual = {rel: sha256_bytes(b) for rel, b in data.items() if rel != DESCRIPTOR_NAME}
    expected = dict(manifest["files"])
    extra = sorted(set(actual) - set(expected))
    missing = sorted(set(expected) - set(actual))
    changed = sorted(rel for rel in set(actual) & set(expected) if actual[rel] != expected[rel])
    if extra or missing or changed:
        raise ConflictError(
            f"Runtime tree differs from its Artifact manifest: extra={extra}, missing={missing}, changed={changed}",
            reason_code="MANIFEST_MISMATCH",
        )
    descriptor = parse_json(data[DESCRIPTOR_NAME].decode("utf-8"))
    if not isinstance(descriptor, dict) or descriptor.get("version") != manifest["version"] or descriptor.get("files") != expected:
        raise ConflictError(f"Runtime {DESCRIPTOR_NAME} disagrees with the Artifact manifest", reason_code="MANIFEST_MISMATCH")
