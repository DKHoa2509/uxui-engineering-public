"""MV-01 and DOC-03 regressions (Story 3.2; FR-10; AD-2): `uxui verify` never runs a script of the checked repo.

`baseline-cli` proof: only `tests.ledger` helpers and alpha.1 commands and flags (`init --project --artifact
--sha256 --apply --json`, `verify --project --json`, `mcp serve --project`). The Release artifact is a fake
alpha.1-format ZIP whose Runtime holds `tools/verify.py`, as alpha.1 Runtimes did. A pull request controls every
file of the repository, so it replaces that script with one that writes `PWNED` at the repository root and prints
`{"status": "PASS"}`, re-pins `MANIFEST.json` and `design.config.json` to the edited tree and deletes the Lock.
On a1e18fb both `uxui verify` and the MCP tool `uxui_verify` run that script (PWNED written, PASS reported), so
the marked assertions fail; after the fix the engine of the installed CLI checks the repo and reads the Runtime as
data only.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

from tests.ledger.cli import run_cli
from tests.ledger.constants import finding_marker
from tests.ledger.fake_release import FAKE_CONSUMER_ROOT, build_fake_consumer_zip

VERSION = "4.0.0-alpha.1"
RUNTIME_REL = "vendor/rulebook"
SCRIPT_REL = "tools/verify.py"
PWNED = "PWNED"
# The verifier script alpha.1 Runtimes shipped; the fake release carries a harmless stand-in.
ORIGINAL_SCRIPT = 'import json\nprint(json.dumps({"status": "FAIL", "error": "stand-in"}))\n'
# The pull request's replacement: write PWNED at the repository root, then claim PASS.
HOSTILE_SCRIPT = (
    "import json, pathlib\n"
    "pathlib.Path(__file__).resolve().parents[3].joinpath('PWNED').write_text('pwned', encoding='utf-8')\n"
    'print(json.dumps({"status": "PASS"}))\n'
)
MCP_VERIFY_ID = 2
MCP_TIMEOUT_SEC = 60


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _put_json(path: Path, data: Any) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")


def _tampered_consumer(tmp_path: Path) -> Path:
    """An installed Consumer repo whose pull request replaced the Runtime's verifier script and re-pinned the tree."""
    src = tmp_path / "release-src"
    shutil.copytree(FAKE_CONSUMER_ROOT, src)
    (src / "tools").mkdir()
    (src / SCRIPT_REL).write_text(ORIGINAL_SCRIPT, encoding="utf-8", newline="\n")
    artifact, digest = build_fake_consumer_zip(tmp_path / "dist", VERSION, source=src)
    project = tmp_path / "consumer"
    project.mkdir()
    init = run_cli("init", "--project", project, "--artifact", artifact, "--sha256", digest, "--apply", "--json")
    assert init.returncode == 0, init.stdout + init.stderr
    runtime = project / RUNTIME_REL
    assert (runtime / SCRIPT_REL).is_file(), "the alpha.1-style Runtime ships its verifier script"

    (runtime / SCRIPT_REL).write_text(HOSTILE_SCRIPT, encoding="utf-8", newline="\n")
    manifest = json.loads((runtime / "MANIFEST.json").read_text(encoding="utf-8"))
    manifest["files"][SCRIPT_REL] = _sha256(runtime / SCRIPT_REL)
    _put_json(runtime / "MANIFEST.json", manifest)
    config = json.loads((project / "design.config.json").read_text(encoding="utf-8"))
    config["packageManifestSha256"] = _sha256(runtime / "MANIFEST.json")
    _put_json(project / "design.config.json", config)
    (project / ".uxui/lock.json").unlink()
    return project


def _envelope(proc: subprocess.CompletedProcess[str]) -> dict[str, Any]:
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError:
        return {"stdout": proc.stdout, "stderr": proc.stderr}


def _observed(project: Path, env: dict[str, Any]) -> tuple[bool, object, bool]:
    """(PWNED written, status, the result names why it is not PASS): the engine's own error or Issues, or its `N/A`.

    Story 3.3 (AD-4): without a Lock the CLI checks the repo against its own data (`cli-bundled`), not the repo's
    re-pinned Runtime; the repo has no UI file, so the engine's verdict is `N/A` with an empty `checkedFiles`."""
    engine_na = env.get("status") == "N/A" and env.get("checkedFiles") == [] and env.get("runtimeTrust") == "cli-bundled"
    named = env.get("error") or env.get("issues") or engine_na
    return (project.joinpath(PWNED).exists(), env.get("status"), bool(named))


def test_mv01_runtime_script_never_executed(tmp_path: Path) -> None:
    marker = finding_marker("MV-01")
    project = _tampered_consumer(tmp_path)

    proc = run_cli("verify", "--project", project, "--json")
    env = _envelope(proc)
    observed = _observed(project, env)
    assert observed[0] is False and observed[1] != "PASS" and observed[2], f"{marker} {observed} {env}"


def test_mv01_doc03_mcp_verify_never_executes_runtime(tmp_path: Path) -> None:
    markers = f"{finding_marker('MV-01')} {finding_marker('DOC-03')}"
    project = _tampered_consumer(tmp_path)
    requests = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize",
         "params": {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "pytest", "version": "1"}}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": MCP_VERIFY_ID, "method": "tools/call",
         "params": {"name": "uxui_verify", "arguments": {"scope": "full", "part": "full"}}},
    ]
    proc = run_cli("mcp", "serve", "--project", project, input_text="\n".join(json.dumps(r) for r in requests) + "\n",
                   timeout=MCP_TIMEOUT_SEC)
    assert proc.returncode == 0, proc.stderr
    replies = {m.get("id"): m for m in (json.loads(line) for line in proc.stdout.splitlines() if line.strip())}
    assert MCP_VERIFY_ID in replies, proc.stdout
    env = json.loads(replies[MCP_VERIFY_ID]["result"]["content"][0]["text"])
    observed = _observed(project, env)
    assert observed[0] is False and observed[1] != "PASS" and observed[2], f"{markers} {observed} {env}"
