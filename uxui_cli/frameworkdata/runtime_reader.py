"""The one reader of a project's Runtime data (AD-4, AD-20, AD-21; Stories 3.3, 3.8).

`open_runtime(project, catalog)` reads the Lock and every byte of the Runtime tree it pins into memory once, checks
the tree and the Pin on those bytes (no skip list: an extra `__pycache__/x.pyc` is `PIN_MISMATCH`), reads the Lock
again (changed: one retry, then `RUNTIME_CHANGED_DURING_READ`), and grades the tree with the one trust function of
Story 2.10b (`trust.runtime_trust`). Read-only commands (verify, `context`, `rules`, the MCP tools and resources)
use only the returned `OpenedRuntime`; none of them opens a file under `vendor/rulebook/` or `uxui_cli/_data`.

- No Lock: the CLI install's own payload, level `cli-bundled`. `packagePath`, `packageManifestSha256` and the
  project's `vendor/rulebook/` are data the checked repo declares itself, so they are never read (AD-4).
- Open Journal (exists check only): `INCOMPLETE_TRANSACTION`. Lock written with `--allow-untrusted-runtime` or a
  digest neither in the catalog nor the payload's: `UNTRUSTED_RUNTIME`. Tree or Pin mismatch: `PIN_MISMATCH`.
  A text file that differs only in git's CRLF line endings is read as the recorded LF bytes (`as_recorded`,
  `descriptor_sha256`).
  A Lock or Runtime tree whose real path lies outside the project is never read: `SYMLINK_FORBIDDEN`.
  A Runtime older than `kernel.MIN_SUPPORTED_RUNTIME`: `RUNTIME_UNSUPPORTED`. All `BLOCKED`, exit 4.
"""
from __future__ import annotations

import contextlib
import os
import tempfile
from collections.abc import Iterator, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from uxui_cli.kernel import (
    MIN_SUPPORTED_RUNTIME,
    ConflictError,
    InvalidError,
    UnavailableError,
    UxuiError,
    compare_semver,
    parse_json,
    project_file,
)

from .artifact_manifest import (
    DESCRIPTOR_NAME, artifact_manifest_from_legacy, as_recorded, check_tree_bytes, runtime_digest, tree_bytes,
)
from .bundled import INSTALLER_BYTECODE_DIRS, missing_payload, bundled_artifact_manifest, bundled_runtime, bundled_runtime_digest
from .installed_runtime import descriptor_sha256
from .journal_location import OPEN_JOURNAL_REL, has_open_journal
from .lock import LOCK_REL
from .lock_format import is_legacy_lock, lock_pin, require_lock_object
from .project_runtime import VENDOR_RUNTIME_REL
from .trust import LOCK_TRUST_FIELD, LOCK_TRUST_OVERRIDDEN, TRUST_CLI_BUNDLED, UNTRUSTED_RUNTIME, TrustCatalog, runtime_trust

PIN_MISMATCH = "PIN_MISMATCH"
INCOMPLETE_TRANSACTION = "INCOMPLETE_TRANSACTION"
RUNTIME_UNSUPPORTED = "RUNTIME_UNSUPPORTED"
RUNTIME_CHANGED_DURING_READ = "RUNTIME_CHANGED_DURING_READ"
# Story 4.4: result field naming `OpenedRuntime.trust` of the Runtime a read-only service used (verify Envelope name).
RUNTIME_TRUST_FIELD = "runtimeTrust"
# AD-21: a Lock that changed while the tree was read is read once more before the command gives up.
LOCK_READ_ATTEMPTS = 2
# Private snapshot directory of the verified bytes (AD-21: user-only, never in the Consumer repo).
SNAPSHOT_DIR_MODE = 0o700
SNAPSHOT_PREFIX = "uxui-runtime-"
# alpha.1 text of a tree that differs from its `MANIFEST.json` (status, context, verify and the regression suite).
TREE_MISMATCH_MESSAGE = "Package MANIFEST.json file list or SHA-256 mismatch"


@dataclass(frozen=True)
class OpenedRuntime:
    """Verified Runtime bytes of one project and their trust level. `source` is where they were read (display only).

    `lock` is the Lock these bytes were checked against, parsed from the same read (None: `cli-bundled`, no Lock).
    Story 3.8 (AD-21): a command reports Lock fields from here, never from a second read of the file.
    """

    trust: str
    version: str
    digest: str
    source: Path
    files: Mapping[str, bytes] = field(repr=False)
    lock: Mapping[str, Any] | None = field(default=None, repr=False)

    def has(self, rel: str) -> bool:
        return rel in self.files

    def read_bytes(self, rel: str) -> bytes:
        try:
            return self.files[rel]
        except KeyError:
            raise InvalidError(f"Missing required path: {rel}", reason_code="MISSING_PATH") from None

    def read_text(self, rel: str) -> str:
        """UTF-8 text with universal newlines, as `kernel.read_text` reads a file."""
        return self.read_bytes(rel).decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")

    def read_json(self, rel: str) -> Any:
        return parse_json(self.read_text(rel))

    def names(self, prefix: str = "") -> list[str]:
        """Sorted POSIX paths of the files under `prefix` (e.g. `skills/`)."""
        return sorted(rel for rel in self.files if rel.startswith(prefix))

    @contextlib.contextmanager
    def materialized(self, prefix: str = "") -> Iterator[Path]:
        """These verified bytes (only those under `prefix`) as a private directory tree (mode 0700), removed on exit.

        For checks that walk a directory (token mode catalog, Profiles); they read the snapshot, never the project.
        """
        with tempfile.TemporaryDirectory(prefix=SNAPSHOT_PREFIX) as tmp:
            root = Path(tmp)
            os.chmod(root, SNAPSHOT_DIR_MODE)
            for rel in self.names(prefix):
                data = self.files[rel]
                target = root / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
            yield root


def open_bundled_runtime() -> OpenedRuntime:
    """The CLI install's own payload, checked against its bundled Artifact manifest (level `cli-bundled`)."""
    manifest = bundled_artifact_manifest()
    node = bundled_runtime()
    files = tree_bytes(node, skip_dirs=INSTALLER_BYTECODE_DIRS)
    missing = sorted(set(manifest["files"]) - set(files))
    if missing:  # a payload with files left out is missing data (Story 1.6b), not a tampered tree
        raise missing_payload(", ".join(missing))
    check_tree_bytes(files, manifest)
    source = node if isinstance(node, Path) else Path(str(node))
    return OpenedRuntime(TRUST_CLI_BUNDLED, str(manifest["version"]), runtime_digest(manifest), source, files)


def open_runtime(project: Path, catalog: TrustCatalog) -> OpenedRuntime:
    """Verified Runtime data of the project rooted at `project` (AD-4). Raises `UxuiError` with a `run` code."""
    root = Path(project)
    if has_open_journal(root):
        raise ConflictError(
            f"Open Journal at {OPEN_JOURNAL_REL}: a Transaction has not committed; run `uxui repair` or the command "
            "again before reading the Runtime", reason_code=INCOMPLETE_TRANSACTION)
    lock_path = project_file(root, LOCK_REL)
    for _ in range(LOCK_READ_ATTEMPTS):
        before = _lock_bytes(lock_path)
        if before is None:
            return open_bundled_runtime()
        opened = _open_locked(root, _parse_lock(before), catalog)
        if _lock_bytes(lock_path) == before:
            return opened
    raise UnavailableError(f"{LOCK_REL} changed while the Runtime was read", reason_code=RUNTIME_CHANGED_DURING_READ)


def _lock_bytes(path: Path) -> bytes | None:
    try:
        return path.read_bytes()
    except FileNotFoundError:
        return None


def _parse_lock(data: bytes) -> dict[str, Any]:
    """The Lock from the bytes read; every error names the Lock file."""
    try:
        doc = parse_json(data.decode("utf-8"))
    except UnicodeDecodeError as e:
        raise InvalidError(f"{LOCK_REL}: not UTF-8 text", reason_code="INVALID_JSON", paths=[LOCK_REL]) from e
    except InvalidError as e:
        raise InvalidError(f"{LOCK_REL}: {e}", reason_code=e.reason_code, paths=[LOCK_REL]) from e
    return require_lock_object(doc, LOCK_REL)


def _pin_mismatch(message: str) -> ConflictError:
    return ConflictError(message, reason_code=PIN_MISMATCH)


def _open_locked(root: Path, lock: dict[str, Any], catalog: TrustCatalog) -> OpenedRuntime:
    vendor = project_file(root, VENDOR_RUNTIME_REL)
    if not (vendor / DESCRIPTOR_NAME).is_file():
        raise _pin_mismatch("Installed vendor/rulebook or MANIFEST.json missing")
    files = tree_bytes(vendor)  # no skip list (AD-20)
    try:
        manifest = artifact_manifest_from_legacy(parse_json(files[DESCRIPTOR_NAME].decode("utf-8")))
        files = as_recorded(files, manifest)
        check_tree_bytes(files, manifest)
    except (UxuiError, KeyError, TypeError, ValueError) as e:
        raise _pin_mismatch(TREE_MISMATCH_MESSAGE) from e
    digest = runtime_digest(manifest)
    pin = lock_pin(lock)
    actual = descriptor_sha256(files[DESCRIPTOR_NAME], pin) if is_legacy_lock(lock) else digest
    if pin is None or pin != actual:
        what = f"{DESCRIPTOR_NAME} digest" if is_legacy_lock(lock) else "Runtime digest"  # alpha.1 / Story 2.3 text
        raise _pin_mismatch(f"{what} mismatch: lock={pin}, actual={actual}")
    if lock.get(LOCK_TRUST_FIELD) == LOCK_TRUST_OVERRIDDEN:
        raise ConflictError(
            f"Runtime {manifest['version']} was installed with --allow-untrusted-runtime ({LOCK_REL} "
            f"{LOCK_TRUST_FIELD}: {LOCK_TRUST_OVERRIDDEN}); replace it with a trusted Runtime", reason_code=UNTRUSTED_RUNTIME)
    level = runtime_trust(digest, catalog, payload_digest=bundled_runtime_digest())
    if level == UNTRUSTED_RUNTIME:
        raise ConflictError(
            f"Runtime {manifest['version']} (digest {digest}) is not in the Trust catalog of this CLI and is not its "
            "own payload", reason_code=UNTRUSTED_RUNTIME)
    version = str(manifest["version"])
    if compare_semver(version, MIN_SUPPORTED_RUNTIME) < 0:
        raise ConflictError(
            f"Runtime {version} is older than {MIN_SUPPORTED_RUNTIME}, the oldest Runtime this CLI reads; run "
            "`uxui update`", reason_code=RUNTIME_UNSUPPORTED)
    return OpenedRuntime(level, version, digest, vendor, files, lock)
