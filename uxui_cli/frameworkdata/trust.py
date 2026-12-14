"""Runtime trust (AD-4, AD-20, AD-22; Story 2.10b): the Trust catalog and the one trust function.

The Trust catalog `trust-catalog.json` is a tracked file of this package, outside the Runtime payload
(`_data`), append only: each release adds the AD-20 Runtime digest of the version it ships
(`append_trust_entry`, run by `tools/trust_catalog.py add` before the release commit). No store outside
the repo, no environment variable and no CLI flag changes it.

`runtime_trust` takes the catalog as a parameter. Only the console entry point (`uxui_cli.cli.main`)
loads the bundled catalog (`bundled_trust_catalog`) and passes it down; tests that install fake Release
artifacts pass an extended catalog (`TrustCatalog.extended`) instead.
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from importlib import resources
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

from uxui_cli.kernel import InvalidError, UxuiError, dump_json, parse_json, write_text

TRUST_CATALOG_SCHEMA_VERSION = 1
# The catalog shipped with the package (AD-4) and its JSON Schema (AD-22: frameworkdata owns both).
TRUST_CATALOG_NAME = "trust-catalog.json"
TRUST_CATALOG_SCHEMA_NAME = "trust-catalog.schema.json"
# Trust levels (AD-4): digest listed in the catalog; digest == the CLI install's own payload; project without Lock.
TRUST_CATALOG = "catalog"
TRUST_LOCAL_DEV = "local-dev"
TRUST_CLI_BUNDLED = "cli-bundled"
TRUST_LEVELS = (TRUST_CATALOG, TRUST_LOCAL_DEV, TRUST_CLI_BUNDLED)
# Result for every other digest; also the Reason code (`run`, BLOCKED, exit 4).
UNTRUSTED_RUNTIME = "UNTRUSTED_RUNTIME"
# Lock field and value written when `--allow-untrusted-runtime` installed an untrusted Runtime (AD-4).
LOCK_TRUST_FIELD = "runtimeTrust"
LOCK_TRUST_OVERRIDDEN = "untrusted-allowed"


@dataclass(frozen=True)
class TrustEntry:
    version: str
    runtime_digest: str


@dataclass(frozen=True)
class TrustCatalog:
    """The Runtimes a CLI install trusts, in catalog order."""

    entries: tuple[TrustEntry, ...]

    @property
    def digests(self) -> frozenset[str]:
        return frozenset(e.runtime_digest for e in self.entries)

    def extended(self, runtimes: Mapping[str, str]) -> "TrustCatalog":
        """This catalog plus `runtimes` (Runtime digest -> version), in memory only (test runner, AD-4)."""
        added = tuple(TrustEntry(v, d) for d, v in sorted(runtimes.items()) if d not in self.digests)
        return TrustCatalog(self.entries + added)


def trust_catalog_schema() -> dict[str, Any]:
    text = resources.files(__package__).joinpath(TRUST_CATALOG_SCHEMA_NAME).read_text(encoding="utf-8")
    schema: dict[str, Any] = parse_json(text)
    return schema


def trust_catalog_errors(obj: Any) -> list[str]:
    """Schema errors of a Trust catalog document, plus duplicate versions or digests (empty = valid)."""
    validator = Draft202012Validator(trust_catalog_schema())
    errors = sorted(validator.iter_errors(obj), key=lambda e: [str(p) for p in e.path])
    out = [f"{'/'.join(str(p) for p in e.path) or '<root>'}: {e.message}" for e in errors]
    if not out:
        for key in ("version", "runtimeDigest"):
            values = [r[key] for r in obj["runtimes"]]
            out += [f"runtimes: duplicate {key} {v}" for v in sorted({v for v in values if values.count(v) > 1})]
    return out


def parse_trust_catalog(text: str) -> TrustCatalog:
    """Trust catalog from its JSON text; a document that fails the schema raises `InvalidError`."""
    doc = parse_json(text)
    errors = trust_catalog_errors(doc)
    if errors:
        raise InvalidError("Trust catalog does not match its schema: " + "; ".join(errors))
    return TrustCatalog(tuple(TrustEntry(r["version"], r["runtimeDigest"]) for r in doc["runtimes"]))


def bundled_trust_catalog() -> TrustCatalog:
    """The catalog shipped with this CLI install. Only the console entry point calls this (AD-4)."""
    text = resources.files(__package__).joinpath(TRUST_CATALOG_NAME).read_text(encoding="utf-8")
    try:
        return parse_trust_catalog(text)
    except InvalidError as e:
        # The catalog is package data of this CLI: an invalid one is a defect of the install (exit 5).
        raise UxuiError(str(e)) from e


def runtime_trust(digest: str | None, catalog: TrustCatalog, *, payload_digest: str) -> str:
    """Trust level of a Runtime (AD-4): `catalog`, `local-dev`, `cli-bundled`, or `UNTRUSTED_RUNTIME`.

    `digest` is the AD-20 Runtime digest of the tree (None: the project has no Lock, so the CLI's own
    payload is used); `payload_digest` is the Runtime digest of the CLI install's bundled payload.
    """
    if digest is None:
        return TRUST_CLI_BUNDLED
    if digest in catalog.digests:
        return TRUST_CATALOG
    if digest == payload_digest:
        return TRUST_LOCAL_DEV
    return UNTRUSTED_RUNTIME


def trust_catalog_document(catalog: TrustCatalog) -> dict[str, Any]:
    return {"schemaVersion": TRUST_CATALOG_SCHEMA_VERSION,
            "runtimes": [{"version": e.version, "runtimeDigest": e.runtime_digest} for e in catalog.entries]}


def append_trust_entry(path: Path, version: str, digest: str) -> bool:
    """Append `version` -> `digest` to the catalog file at `path` (release step, AD-4). Append only.

    Returns False when the same entry is already there. The same version with another digest, or the
    digest under another version, is refused: a released entry is never changed.
    """
    catalog = parse_trust_catalog(Path(path).read_text(encoding="utf-8"))
    for e in catalog.entries:
        if e.version == version and e.runtime_digest == digest:
            return False
        if e.version == version or e.runtime_digest == digest:
            raise InvalidError(f"Trust catalog already lists {e.version} with digest {e.runtime_digest}; entries are never changed")
    new = TrustCatalog(catalog.entries + (TrustEntry(version, digest),))
    doc = trust_catalog_document(new)
    if trust_catalog_errors(doc):
        raise InvalidError("Trust catalog entry does not match the schema: " + "; ".join(trust_catalog_errors(doc)))
    write_text(Path(path), dump_json(doc))
    return True


def trust_catalog_file() -> Path:
    """Path of the bundled catalog file in a source checkout or editable install (release tooling only)."""
    node = resources.files(__package__).joinpath(TRUST_CATALOG_NAME)
    if not isinstance(node, Path):
        raise UxuiError(f"{TRUST_CATALOG_NAME} is not a file on disk; edit it in a Framework checkout")
    return node
