"""One fixed script of lifecycle commands on a fresh Consumer repo fixture (Story 2.1a).

After each command the record holds the exit code, the `--json` Envelope and the SHA-256 of every file in the Consumer
repo. Only values that differ between two runs of the same code are normalized (see `VOLATILE_KEYS`, `_SLOT_RE`,
`_VOLATILE_JSON_RE`), and Lock and Ownership manifest are read in their alpha.1 form (`alpha1_format`).
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

from tests.conftest import _make_sample_web_repo
from tests.ledger.cli import run_cli
from uxui_cli.frameworkdata import PAYLOAD_ASSET_NAME
from uxui_cli.kernel import dump_json

ROOT = Path(__file__).resolve().parents[2]
# Envelope keys that change on every run of the same code: time, Transaction ID (incl. the recovered
# one), the commit of the Framework checkout the CLI runs from.
VOLATILE_KEYS = frozenset({"timestamp", "txId", "recoveredTxId", "startedAt", "committedAt", "savedAt", "commitSha"})
# Backup slot directory `<time_ns>-<6 hex>-<version>`: time and random part normalized, version kept.
_SLOT_RE = re.compile(r"(\.uxui/transactions/backups/)\d+-[0-9a-f]{6}-")
# The same volatile values inside JSON files the commands write (Lock, Backup slot meta). Story 2.10a (LC-13): the Lock
# `commitSha` is the Artifact manifest's commit or null, no longer the CLI checkout's HEAD; tested in
# tests/test_lifecycle_reinstall_guards.py.
_VOLATILE_JSON_RE = re.compile(rb'("(?:commitSha|savedAt)": )(?:"[^"]*"|null)')
PLACEHOLDER = "<volatile>"
# Story 2.11 (LC-12): the Runtime tree check names the extra, missing and changed paths; the alpha.1 text is
# recorded instead (the new text is tested in tests/test_lifecycle_artifact_intake.py).
_TREE_MISMATCH_RE = re.compile(r"Runtime tree differs from its Artifact manifest: extra=\[.*?\], missing=\[.*?\], changed=\[.*?\]")
ALPHA1_TREE_MISMATCH = "Package MANIFEST.json file list or SHA-256 mismatch"
# Story 2.3 changed the Lock and Ownership manifest format on purpose (schemaVersion 2). They are
# recorded in their alpha.1 form: the fields Story 2.3 added are dropped and `schemaVersion` set to 1.
# `tests/test_lifecycle_format_upgrade_synthetic.py` tests the new form.
LOCK_ADDED_KEYS = ("runtimeDigest",)
MANIFEST_ADDED_KEYS = ("seeded", "directories")
MANIFEST_ENTRY_ADDED_KEYS = ("source",)
LOCK_ENVELOPE_KEYS = ("lock", "newLock")
_FORMAT_FILES = re.compile(r"(^|/)(lock\.json|managed-files\.json)$")
# Story 2.9 (AD-22) added `schemaVersion` to the Backup slot descriptor; recorded in its alpha.1 form (field dropped).
# `tests/test_lifecycle_backup_slots.py` tests the new form.
_SLOT_DESCRIPTOR = re.compile(r"^\.uxui/transactions/backups/[^/]+/meta\.json$")
# Story 2.10a (LC-13) changed on purpose what a Lock of a Runtime from the CLI's own payload records: Channel `dev`, a
# fixed asset name and no asset digest (alpha.1: `preview`, `uxui-engineering-<v>-consumer-local`, the Pin digest).
# Those three fields are left out for payload Locks only; tests/test_lifecycle_reinstall_guards.py tests
# the new values. Locks of a consumer ZIP are kept whole.
PAYLOAD_PROVENANCE_KEYS = ("assetName", "assetSha256", "channel")
_ALPHA1_PAYLOAD_ASSET = re.compile(r"uxui-engineering-.+-consumer-local")
PROJECT_DIR = "web-app"
CWD_DIR = "cwd"


@dataclass(frozen=True)
class Releases:
    """Consumer ZIPs (path, SHA-256) by fixture key, from the `two_releases` fixture."""
    zips: dict[str, tuple[str, str]]
    versions: dict[str, str]


def releases_from_fixture(two_releases: dict[str, Any]) -> Releases:
    return Releases(
        zips={k: (v["consumerZip"], v["consumerZipSha256"]) for k, v in two_releases.items()},
        versions={k: v["version"] for k, v in two_releases.items()},
    )


def _is_payload_lock(obj: dict[str, Any]) -> bool:
    name = obj.get("assetName")
    return isinstance(name, str) and (name == PAYLOAD_ASSET_NAME or bool(_ALPHA1_PAYLOAD_ASSET.fullmatch(name)))


def alpha1_format(obj: Any) -> Any:
    """A Lock or Ownership manifest in its alpha.1 form (Story 2.3 fields dropped, `schemaVersion` 1)."""
    if not isinstance(obj, dict) or "schemaVersion" not in obj:
        return obj
    out = {k: v for k, v in obj.items() if k not in LOCK_ADDED_KEYS + MANIFEST_ADDED_KEYS}
    out["schemaVersion"] = 1
    if _is_payload_lock(out):
        out.update(dict.fromkeys(PAYLOAD_PROVENANCE_KEYS, PLACEHOLDER))
    if isinstance(out.get("files"), dict) and "managedBlocks" in out:
        out["files"] = {rel: {k: v for k, v in meta.items() if k not in MANIFEST_ENTRY_ADDED_KEYS}
                        for rel, meta in out["files"].items()}
    return out


def _normalize(value: Any, roots: tuple[str, ...]) -> Any:
    if isinstance(value, dict):
        out = {k: (PLACEHOLDER if k in VOLATILE_KEYS else
                   _normalize(alpha1_format(v) if k in LOCK_ENVELOPE_KEYS else v, roots)) for k, v in value.items()}
        env = out.get("environment")
        if isinstance(env, dict) and "os" in env:
            # Story 3.2 (AD-2): `environment.os` is read without starting `uname`/`file`; a shorter label.
            out["environment"] = {**env, "os": PLACEHOLDER}
        return out
    if isinstance(value, list):
        return [_normalize(v, roots) for v in value]
    if isinstance(value, str):
        for r in roots:
            value = value.replace(r, "<ROOT>")
        value = _TREE_MISMATCH_RE.sub(ALPHA1_TREE_MISMATCH, value)
        return _SLOT_RE.sub(r"\1<slot>-", value)
    return value


# Left out of the record, tested on its own: Story 2.8 Transaction directory ignore file
# (tests/test_lifecycle_repair.py).
ADDED_FILES = frozenset({".uxui/transactions/.gitignore"})


def repo_hashes(project: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    for p in sorted(project.rglob("*")):
        if p.is_file() and p.relative_to(project).as_posix() not in ADDED_FILES:
            rel = _SLOT_RE.sub(r"\1<slot>-", p.relative_to(project).as_posix())
            data = p.read_bytes()
            if _FORMAT_FILES.search(rel):
                data = dump_json(alpha1_format(json.loads(data))).encode("utf-8")
            elif _SLOT_DESCRIPTOR.search(rel):
                data = dump_json({k: v for k, v in json.loads(data).items() if k != "schemaVersion"}).encode("utf-8")
            if p.suffix == ".json":
                data = _VOLATILE_JSON_RE.sub(rb'\1"' + PLACEHOLDER.encode() + b'"', data)
            out[rel] = hashlib.sha256(data).hexdigest()
    return out


def _tamper(project: Path) -> None:
    target = project / "vendor/rulebook/RULEBOOK.md"
    target.write_bytes(target.read_bytes() + b"\ntampered\n")


# (label, argv after the command name with `{p}` = project, optional action before the command)
Step = tuple[str, list[str], Callable[[Path], None] | None]


def script(rel: Releases) -> list[Step]:
    z1, s1 = rel.zips["r1"]
    z2, s2 = rel.zips["r2"]
    z5, s5 = rel.zips["r5"]
    v1, v2, v5 = rel.versions["r1"], rel.versions["r2"], rel.versions["r5"]
    init = ["init", "--project", "{p}", "--agents", "claude,codex", "--profile", "saas-erp-crm", "--artifact", z1, "--sha256", s1]
    # Story 2.12 (AD-9): once the config exists it is the source of Hosts; reruns take no `--agents`.
    rerun = ["init", "--project", "{p}", "--profile", "saas-erp-crm", "--artifact", z1, "--sha256", s1]
    return [
        ("init dry-run", [*init, "--json"], None),
        ("init apply", [*init, "--apply", "--json"], None),
        ("init again", [*rerun, "--apply", "--json"], None),
        ("status", ["status", "--project", "{p}", "--json"], None),
        ("doctor", ["doctor", "--project", "{p}", "--json"], None),
        ("context", ["context", "--project", "{p}", "--task", "build", "--json"], None),
        ("update dry-run", ["update", "--project", "{p}", "--to", v2, "--artifact", z2, "--sha256", s2, "--json"], None),
        ("update apply", ["update", "--project", "{p}", "--to", v2, "--artifact", z2, "--sha256", s2, "--apply", "--json"], None),
        ("update major refused", ["update", "--project", "{p}", "--to", v5, "--artifact", z5, "--sha256", s5, "--apply", "--json"], None),
        ("update bad sha", ["update", "--project", "{p}", "--to", v5, "--artifact", z5, "--sha256", "0" * 64, "--apply", "--json"], None),
        ("status after update", ["status", "--project", "{p}", "--json"], None),
        ("rollback dry-run", ["rollback", "--project", "{p}", "--to", v1, "--json"], None),
        ("rollback apply", ["rollback", "--project", "{p}", "--to", v1, "--apply", "--json"], None),
        ("rollback missing", ["rollback", "--project", "{p}", "--to", v5, "--apply", "--json"], None),
        ("status tampered", ["status", "--project", "{p}", "--json"], _tamper),
        ("doctor tampered", ["doctor", "--project", "{p}", "--json"], None),
        ("context tampered", ["context", "--project", "{p}", "--json"], None),
        ("uninstall dry-run", ["uninstall", "--project", "{p}", "--json"], None),
        ("uninstall apply", ["uninstall", "--project", "{p}", "--apply", "--json"], None),
        ("status uninstalled", ["status", "--project", "{p}", "--json"], None),
        ("install apply", ["install", "--project", "{p}", "--version", v1, "--artifact", z1, "--sha256", s1, "--apply", "--json"], None),
        ("uninstall again", ["uninstall", "--project", "{p}", "--apply", "--json"], None),
        ("init payload", ["init", "--project", "{p}", "--apply", "--json"], None),
        ("doctor payload", ["doctor", "--project", "{p}", "--json"], None),
    ]


def run_script(side_root: Path, steps: list[Step], *, code_root: Path,
               trust_zips: tuple[str, ...] = ()) -> list[dict[str, Any]]:
    """Run `steps` on a fresh fixture under `side_root`; one record per step. `trust_zips` (Story 3.3): release ZIPs
    whose Runtime the read-only steps (`context`) trust; write steps trust their `--artifact` anyway."""
    project = _make_sample_web_repo(side_root)
    assert project.name == PROJECT_DIR
    cwd = side_root / CWD_DIR
    cwd.mkdir()
    roots = tuple(sorted({str(side_root), str(side_root.resolve())}, key=len, reverse=True))
    records: list[dict[str, Any]] = []
    for label, argv, before in steps:
        if before is not None:
            before(project)
        args = [a.replace("{p}", str(project)) for a in argv]
        proc = run_cli(*args, cwd=cwd, code_root=code_root, trust_zips=trust_zips)
        try:
            envelope: Any = json.loads(proc.stdout)
        except json.JSONDecodeError:
            envelope = {"unparsedStdout": proc.stdout}
        records.append({
            "step": label,
            "exitCode": proc.returncode,
            "envelope": _normalize(envelope, roots),
            "stderr": _normalize(proc.stderr, roots),
            "files": repo_hashes(project),
        })
    return records
