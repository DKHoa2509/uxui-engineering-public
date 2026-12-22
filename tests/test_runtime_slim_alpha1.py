"""Story 8.5 (FR-31; AD-3, AD-4, AD-17, AD-23): the slim Runtime against alpha.1 (`a1e18fb`) on the same fixtures.

- AC 2: MCP `uxui_tokens` gives, except `runtimeRoot`, the alpha.1 result (hash of canonical JSON), though the
  Runtime no longer ships `tokens/tokens.bundle.json`. `runtimeTrust` did not exist in alpha.1 (Story 4.4 added it to
  every tool that reads Runtime data): its value is asserted, then it is left out like `runtimeRoot`.
- AC 4: `vendor/rulebook/` after `init --apply --agents claude,codex,gemini,antigravity` is at most
  `MAX_SIZE_RATIO` of the alpha.1 size; both byte counts are printed to stderr.

Each side runs its own code through `tests.ledger.cli.run_cli`: alpha.1 from a clone checked out at the baseline
commit, this checkout with its built `_data` payload.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
from pathlib import Path
from typing import Any

import pytest

from tests.conftest import TRUST_CATALOG_REL, _make_sample_web_repo
from tests.generated.workspace import is_git_checkout
from tests.ledger.cli import run_cli
from tests.ledger.constants import BASELINE_COMMIT
from tests.story_parity import code_root_at
from tests.story_parity.frontend_architecture import previous_tokens

ROOT = Path(__file__).resolve().parents[1]
AGENTS = "claude,codex,gemini,antigravity"
# AC 4 `[ASSUMPTION: 30%]`: the new `vendor/rulebook/` holds at most 70% of the alpha.1 bytes.
MAX_SIZE_RATIO = 0.70
VENDOR_RUNTIME = "vendor/rulebook"
# Fields of the `uxui_tokens` result that name where or how trusted the data was, not what it is.
RUNTIME_ROOT_KEY, RUNTIME_TRUST_KEY = "runtimeRoot", "runtimeTrust"
EXPECTED_BUNDLE_KEYS = ["axes", "format", "modes", "version"]
# AD-4: the exact reviewed R2 payload is catalog-trusted, not any build with the same version.
R2_PIN = ("4.0.0-alpha.3", "fca6a4e056b3c72be64830d0f545fda2b1857c561536876ce7124a6bb47d2fd2")
INITIALIZE = {"jsonrpc": "2.0", "id": 1, "method": "initialize",
              "params": {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "t", "version": "1"}}}
TOKENS_CALL = {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "uxui_tokens", "arguments": {}}}
REFERENCE_CONSUMERS = ("enterprise", "marketing")

needs_git = pytest.mark.skipif(not is_git_checkout(), reason="needs a git checkout of the Framework with its history")


@pytest.fixture(scope="module")
def alpha1_code(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return code_root_at(BASELINE_COMMIT, tmp_path_factory.mktemp("code-alpha1"))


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


def _tokens_result(project: Path, code_root: Path | None) -> dict[str, Any]:
    stdin = "".join(json.dumps(m) + "\n" for m in (INITIALIZE, TOKENS_CALL))
    proc = run_cli("mcp", "serve", "--project", str(project), input_text=stdin, code_root=code_root, timeout=120)
    replies = [json.loads(line) for line in proc.stdout.splitlines() if line.startswith("{")]
    found = [m for m in replies if m.get("id") == TOKENS_CALL["id"]]
    assert len(found) == 1, proc.stdout + proc.stderr
    result = found[0]["result"]
    assert not result.get("isError"), result
    data: dict[str, Any] = json.loads(result["content"][0]["text"])
    return data


def _digest(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def _init(project: Path, code_root: Path | None, *agents: str) -> None:
    flags = ("--agents", *agents) if agents else ()
    proc = run_cli("init", "--project", str(project), *flags, "--apply", "--json", code_root=code_root, timeout=300)
    assert proc.returncode == 0, proc.stdout + proc.stderr


@needs_git
@pytest.mark.parametrize("installed", [False, True], ids=["shipped", "after-init"])
@pytest.mark.parametrize("consumer", REFERENCE_CONSUMERS)
@pytest.mark.history_parity
def test_uxui_tokens_equals_alpha1_without_the_bundle_file(
    tmp_path: Path, alpha1_code: Path, consumer: str, installed: bool
) -> None:
    results = {}
    for side, code_root in (("alpha1", alpha1_code), ("story", None)):
        project = Path(shutil.copytree(ROOT / "consumers" / consumer, tmp_path / side / consumer))
        if installed:
            _init(project, code_root)
        results[side] = _tokens_result(project, code_root)
    story = results["story"]
    if installed:
        assert not (tmp_path / "story" / consumer / VENDOR_RUNTIME / "tokens/tokens.bundle.json").exists()
    assert story.pop(RUNTIME_TRUST_KEY) == _expected_trust(tmp_path / "story" / consumer, installed)
    assert RUNTIME_TRUST_KEY not in results["alpha1"]
    assert story["bundleKeys"] == EXPECTED_BUNDLE_KEYS
    results["story"] = previous_tokens(story)  # alpha.8: more pairs in the contrast contract
    rest = {side: {k: v for k, v in r.items() if k != RUNTIME_ROOT_KEY} for side, r in results.items()}
    assert _digest(rest["story"]) == _digest(rest["alpha1"]), rest


def _tree_bytes(root: Path) -> int:
    return sum(p.stat().st_size for p in root.rglob("*") if p.is_file() and not p.is_symlink())


@needs_git
@pytest.mark.history_parity
def test_vendor_runtime_after_init_is_at_most_70_percent_of_alpha1(tmp_path: Path, alpha1_code: Path) -> None:
    sizes = {}
    for side, code_root in (("alpha1", alpha1_code), ("story", None)):
        project = _make_sample_web_repo(tmp_path / side)
        _init(project, code_root, AGENTS)
        sizes[side] = _tree_bytes(project / VENDOR_RUNTIME)
    print(f"vendor/rulebook bytes: alpha.1={sizes['alpha1']} story-8.5={sizes['story']} "
          f"ratio={sizes['story'] / sizes['alpha1']:.3f}", file=sys.stderr)
    assert sizes["story"] <= MAX_SIZE_RATIO * sizes["alpha1"], sizes
