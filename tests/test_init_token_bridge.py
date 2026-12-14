"""Story 7.1a AC 1 (FR-51; AD-8, AD-14): `init --apply` seeds an empty Token bridge that changes nothing.

A repo with package and lock files at the root and in a workspace, CSS using only `--ds-*` tokens: `init --apply`
creates the Token bridge (valid, `$comment`, approval fields empty, no mapping, recorded `seeded`), a second `init`
leaves it alone, the package and lock files keep their bytes, and verify (full scope and `--release`) is `PASS` with no
gap and `tokenBridgeInUse` empty. In process (`uxui_cli.cli.main`); `git` is the only process started.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

import pytest

from tests.contrast_fixtures import THEMES, TOKENS_CSS, token_css
from tests.token_bridge_fixtures import FULL_ROLE_TOKENS
from uxui_cli.cli import main
from uxui_cli.context import project_doctor
from uxui_cli.kernel import verify_envelope_errors
from uxui_cli.tokens import bridge_digest
from uxui_cli.verify import run_verify

BRIDGE = "governance/token-bridge.json"
GIT_TIMEOUT_SEC = 60
PACKAGE_FILES = {
    "package.json": '{"name": "web-app", "workspaces": ["packages/*"]}\n',
    "pnpm-lock.yaml": "lockfileVersion: '9.0'\n",
    "package-lock.json": '{"lockfileVersion": 3}\n',
    "packages/ui/package.json": '{"name": "ui"}\n',
    "packages/ui/pnpm-lock.yaml": "lockfileVersion: '9.0'\n",
    "packages/ui/package-lock.json": '{"lockfileVersion": 3}\n',
}
UI_FILES = {
    "src/app.css": ".card { color: var(--ds-semantic-color-text-primary); }\n",
    "src/index.html": '<!doctype html><html lang="en"><head><title>x</title>'
                      '<link rel="stylesheet" href="app.css"></head><body><main class="card">x</main></body></html>\n',
}


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _init(capsys: pytest.CaptureFixture[str], repo: Path, *flags: str) -> dict[str, Any]:
    code = main(["init", "--project", str(repo), *flags, "--apply", "--json"])
    env: dict[str, Any] = json.loads(capsys.readouterr().out)
    assert code == 0, env
    return env


def _verify(repo: Path, release: bool) -> tuple[dict[str, Any], int]:
    env, code = run_verify(repo, scope="full", release=release)
    assert verify_envelope_errors(env) == [], env
    return env, code


def test_story_7_1a_init_seeds_an_empty_bridge_and_verify_still_passes(
        tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = tmp_path / "web-app"
    for rel, text in {**PACKAGE_FILES, **UI_FILES}.items():
        (repo / rel).parent.mkdir(parents=True, exist_ok=True)
        (repo / rel).write_text(text, encoding="utf-8")
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True, capture_output=True, timeout=GIT_TIMEOUT_SEC)
    before = {rel: _sha(repo / rel) for rel in PACKAGE_FILES}
    _init(capsys, repo, "--agents", "claude")
    bridge = json.loads((repo / BRIDGE).read_text(encoding="utf-8"))
    assert bridge["mappings"] == {} and bridge["$comment"] and bridge["schemaVersion"] == 1
    assert [bridge[k] for k in ("owner", "reviewer", "approvedOn", "approvedDigest")] == ["", "", "", ""]
    manifest = json.loads((repo / ".uxui" / "managed-files.json").read_text(encoding="utf-8"))
    assert BRIDGE in manifest["seeded"]
    assert {rel: _sha(repo / rel) for rel in PACKAGE_FILES} == before

    edited = {**bridge, "$comment": "kept by the team"}
    (repo / BRIDGE).write_text(json.dumps(edited, indent=2) + "\n", encoding="utf-8")
    again = _init(capsys, repo)
    assert {a["path"]: a["action"] for a in again["plannedFileActions"]}.get(BRIDGE) == "skip-seeded"
    assert json.loads((repo / BRIDGE).read_text(encoding="utf-8")) == edited

    config = repo / "design.config.json"
    config.write_text(json.dumps({**json.loads(config.read_text(encoding="utf-8")), "status": "approved"}, indent=2)
                      + "\n", encoding="utf-8")
    for release in (False, True):
        env, code = _verify(repo, release)
        assert (env["status"], code, env["conformanceGaps"], env["tokenBridgeInUse"]) == ("PASS", 0, [], []), env


def test_story_7_1a_doctor_digest_is_the_one_verify_compares(
        tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PATH", str(tmp_path / "no-bin"))  # no Host CLI is found, so none is started
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    repo = tmp_path / "web-app"
    for rel, text in {**UI_FILES, "src/app.css": ".card { color: var(--primary); }\n"}.items():
        (repo / rel).parent.mkdir(parents=True, exist_ok=True)
        (repo / rel).write_text(text, encoding="utf-8")
    _init(capsys, repo, "--agents", "claude")
    doc = json.loads((repo / BRIDGE).read_text(encoding="utf-8"))
    # Story 7.3a: the «đủ vai trò» mapping (it maps `--primary`) and values passing every contrast pair.
    doc.update(mappings=FULL_ROLE_TOKENS, tokenSources=[TOKENS_CSS], themes=dict(THEMES), owner="Design owner",
               reviewer="A11y reviewer", approvedOn="2026-12-12")
    (repo / TOKENS_CSS).parent.mkdir(parents=True, exist_ok=True)
    (repo / TOKENS_CSS).write_text(token_css(FULL_ROLE_TOKENS), encoding="utf-8")
    (repo / BRIDGE).write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
    digest = project_doctor(repo)["tokenBridgeDigest"]
    assert digest == bridge_digest(doc)
    env, code = _verify(repo, False)
    assert env["conformanceGaps"][0]["detail"] == "approval-stale"
    (repo / BRIDGE).write_text(json.dumps({**doc, "approvedDigest": digest}, indent=2) + "\n", encoding="utf-8")
    env, code = _verify(repo, False)
    assert (env["status"], code, env["conformanceGaps"]) == ("NO_NEW_ISSUES", 0, [{"code": "TOKEN_BRIDGE_ACTIVE",
                                                                                   "count": 1}])
