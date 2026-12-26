"""Story 8.5 AC 2 (FR-31; AD-3, AD-4, AD-17, AD-23): MCP `uxui_tokens`, as shipped and after `init --apply`.

The Runtime installed by `init` holds no `tokens/tokens.bundle.json`, `runtimeTrust` names the fixture state, `bundleKeys`
are the resolved-mode keys and the tool result is no error. Size of the Runtime: `tests/test_runtime_slim_payload.py`.
"""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path
from typing import Any

import pytest

from tests.conftest import TRUST_CATALOG_REL
from tests.ledger.cli import run_cli

ROOT = Path(__file__).resolve().parents[1]
VENDOR_RUNTIME = "vendor/rulebook"
RUNTIME_TRUST_KEY = "runtimeTrust"
EXPECTED_BUNDLE_KEYS = ["axes", "format", "modes", "version"]
# AD-4: the exact reviewed R2 payload is catalog-trusted, not any build with the same version.
R2_PIN = ("4.0.0-alpha.3", "fca6a4e056b3c72be64830d0f545fda2b1857c561536876ce7124a6bb47d2fd2")
INITIALIZE = {"jsonrpc": "2.0", "id": 1, "method": "initialize",
              "params": {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "t", "version": "1"}}}
TOKENS_CALL = {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "uxui_tokens", "arguments": {}}}
REFERENCE_CONSUMERS = ("enterprise", "marketing")


def _expected_trust(project: Path, installed: bool) -> str:
    """Check the fixture independently of the CLI's trust function, catalog loader and MCP response."""
    lock = project / ".uxui/lock.json"
    if not installed:
        assert not lock.exists()
        return "cli-bundled"
    # Only the exact payload supplied by this CLI may be local-dev. A modified install is neither.
    payload = json.loads((ROOT / "uxui_cli/_data/artifact-manifest.json").read_bytes())
    files = {rel: hashlib.sha256((project / VENDOR_RUNTIME / rel).read_bytes()).hexdigest() for rel in payload["files"]}
    assert files == payload["files"]
    doc = {"version": payload["version"], "files": files}
    digest = hashlib.sha256((json.dumps(doc, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()).hexdigest()
    pin = json.loads(lock.read_bytes())
    assert (pin["runtimeVersion"], pin["runtimeDigest"]) == (payload["version"], digest)
    rows = json.loads((ROOT / TRUST_CATALOG_REL).read_bytes())["runtimes"]
    listed = [(row["version"], row["runtimeDigest"]) for row in rows]
    if payload["version"] == R2_PIN[0]:
        assert [entry for entry in listed if entry[0] == R2_PIN[0]] == [R2_PIN]
        return "catalog" if digest == R2_PIN[1] else "local-dev"
    return "catalog" if (payload["version"], digest) in listed else "local-dev"


def _tokens_result(project: Path) -> dict[str, Any]:
    stdin = "".join(json.dumps(m) + "\n" for m in (INITIALIZE, TOKENS_CALL))
    proc = run_cli("mcp", "serve", "--project", str(project), input_text=stdin, timeout=120)
    replies = [json.loads(line) for line in proc.stdout.splitlines() if line.startswith("{")]
    found = [m for m in replies if m.get("id") == TOKENS_CALL["id"]]
    assert len(found) == 1, proc.stdout + proc.stderr
    result = found[0]["result"]
    assert not result.get("isError"), result
    data: dict[str, Any] = json.loads(result["content"][0]["text"])
    return data


def _init(project: Path) -> None:
    proc = run_cli("init", "--project", str(project), "--apply", "--json", timeout=300)
    assert proc.returncode == 0, proc.stdout + proc.stderr


@pytest.mark.parametrize("installed", [False, True], ids=["shipped", "after-init"])
@pytest.mark.parametrize("consumer", REFERENCE_CONSUMERS)
def test_uxui_tokens_of_this_checkout_without_the_bundle_file(tmp_path: Path, consumer: str, installed: bool) -> None:
    project = Path(shutil.copytree(ROOT / "consumers" / consumer, tmp_path / "story" / consumer))
    if installed:
        _init(project)
        assert (project / VENDOR_RUNTIME).is_dir()
        assert not (project / VENDOR_RUNTIME / "tokens/tokens.bundle.json").exists()
    story = _tokens_result(project)
    assert story.pop(RUNTIME_TRUST_KEY) == _expected_trust(project, installed)
    assert story["bundleKeys"] == EXPECTED_BUNDLE_KEYS
