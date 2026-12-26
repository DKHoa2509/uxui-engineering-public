"""Consumer repos for the Story 3.3 / 3.6 tests: install a Runtime through the CLI, then edit what a PR could edit.

The CLI runs through `tests.ledger.cli.run_cli` (Story 2.10b runner); `trust_zips` extends its Trust catalog with
the Runtime of the given consumer ZIPs, nothing else changes the catalog.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

from tests.conftest import _make_sample_web_repo
from tests.ledger.cli import run_cli
from uxui_cli.frameworkdata import installed_runtime_digest

LOCK_REL = ".uxui/lock.json"
VENDOR_REL = "vendor/rulebook"
CONFIG_REL = "design.config.json"
JOURNAL_REL = ".uxui/transactions/active.json"
RULE_INDEX_REL = f"{VENDOR_REL}/rule-index.json"
FND_001 = "FND-001"
HOSTS = "claude"
# A raw color literal: FND-001 (tokens only) reports it in the sample repo's CSS.
RAW_COLOR_CSS = "\n.raw-color { color: #abc; }\n"
# Config values `--release` accepts (`owner` not a placeholder, `status` approved).
APPROVED = {"status": "approved", "owner": "Design Systems Team"}


def envelope(proc: subprocess.CompletedProcess[str]) -> dict[str, Any]:
    assert proc.stdout.strip(), proc.stderr
    return json.loads(proc.stdout)


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data: Any) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")


def sample_repo(base: Path, name: str) -> Path:
    base.joinpath(name).mkdir(parents=True)
    return _make_sample_web_repo(base / name)


def init_local(repo: Path, **kw: Any) -> dict[str, Any]:
    """`uxui init` from the CLI's own payload: the Lock pins a Runtime of level `local-dev`."""
    proc = run_cli("init", "--project", repo, "--agents", HOSTS, "--apply", "--json", **kw)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    return envelope(proc)


def install_release(repo: Path, release: dict[str, Any], **kw: Any) -> None:
    """`uxui install --version X --artifact <consumer ZIP>` of a `two_releases` bundle (the runner trusts the ZIP)."""
    proc = run_cli("install", "--project", repo, "--version", release["version"], "--agents", HOSTS, "--artifact",
                   release["consumerZip"], "--sha256", release["consumerZipSha256"], "--apply", "--json", **kw)
    assert proc.returncode == 0, proc.stdout + proc.stderr


def verify(repo: Path, *extra: str, **kw: Any) -> tuple[int, dict[str, Any]]:
    proc = run_cli("verify", "--project", repo, "--json", *extra, **kw)
    return proc.returncode, envelope(proc)


def mcp_verify(repo: Path, **kw: Any) -> dict[str, Any]:
    """Result text of MCP `uxui_verify` (full scope) from a `uxui mcp serve` child."""
    reqs = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize",
         "params": {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "t", "version": "1"}}},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "uxui_verify",
                                                                           "arguments": {"scope": "full", "part": "full"}}},
    ]
    proc = run_cli("mcp", "serve", "--project", repo, input_text="\n".join(json.dumps(r) for r in reqs) + "\n",
                   timeout=60, **kw)
    assert proc.returncode == 0, proc.stderr
    by_id = {m.get("id"): m for m in (json.loads(x) for x in proc.stdout.splitlines() if x.strip())}
    return json.loads(by_id[2]["result"]["content"][0]["text"])


def downgrade_fnd_001(repo: Path) -> None:
    """Lower FND-001 from MUST to MAY in the installed Rule index (the file only, no manifest change)."""
    path = repo / RULE_INDEX_REL
    index = read_json(path)
    for rule in index["rules"]:
        if rule["id"] == FND_001:
            rule["level"] = "MAY"
    write_json(path, index)


def regenerate_manifest_and_lock(repo: Path) -> None:
    """What a PR can do: rewrite `MANIFEST.json` for the edited tree and write the new Pin into the Lock."""
    vendor = repo / VENDOR_REL
    descriptor = vendor / "MANIFEST.json"
    manifest = read_json(descriptor)
    for rel in manifest["files"]:
        manifest["files"][rel] = hashlib.sha256((vendor / rel).read_bytes()).hexdigest()
    write_json(descriptor, manifest)
    lock_path = repo / LOCK_REL
    lock = read_json(lock_path)
    lock["runtimeDigest"] = installed_runtime_digest(vendor)
    lock["manifestSha256"] = hashlib.sha256(descriptor.read_bytes()).hexdigest()
    write_json(lock_path, lock)


def edit_lock(repo: Path, **fields: Any) -> None:
    lock = read_json(repo / LOCK_REL)
    lock.update(fields)
    write_json(repo / LOCK_REL, lock)


def edit_config(repo: Path, **fields: Any) -> None:
    cfg = read_json(repo / CONFIG_REL)
    cfg.update(fields)
    write_json(repo / CONFIG_REL, cfg)


def add_raw_color(repo: Path) -> None:
    css = repo / "src/app.css"
    css.write_text(css.read_text(encoding="utf-8") + RAW_COLOR_CSS, encoding="utf-8", newline="\n")
