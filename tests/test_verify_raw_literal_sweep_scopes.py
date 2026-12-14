"""Story 6.9b (FR-22, FR-23; AD-5, AD-9, AD-10, AD-12): candidates of `raw-literal-sweep` ignore the scoping keys.

- AC 1: a raw colour only in `legacy` (`inScope: false`), outside `sourceRoots` or in `generatedRoots` gives `FAIL`
  with exactly one shared Issue (`appScope: null`), also with `--app-scope admin`; `SCOPE_EXCLUDED` stays when a File
  UI is left out; a valid token instead leaves only the gaps; `--app-scope admin` never gets `web`'s Issue.
- AC 1: sweep exception globs: coverage over the whole candidate set; a glob matching every file of a suffix or of an
  App scope is `EXCEPTION_INVALID`; a valid glob over part of the `.ts` files that exempts a literal is
  `EXCEPTIONS_ACTIVE`, also outside every app.
- AC 6: an exported Framework token file is not swept; the same file edited (Ownership manifest hash forged) is.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import pytest

from tests.app_scope_repos import ADMIN, add_issue, app_scope_repo, enterprise_fixture, read_config, write_config
from tests.exception_fixtures import live_expires
from tests.ledger.cli import run_cli
from tests.sweep_repos import SWEEP, gap_codes, sweep_issues, verify, write

RAW_CSS = ".x { color: #ff0000; }\n"
TOKEN_CSS = ".x { color: var(--ds-semantic-color-text-primary); }\n"


@pytest.fixture(scope="module")
def enterprise(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return enterprise_fixture(tmp_path_factory)


def _legacy(repo: Path, css: str) -> str:
    write(repo, {"legacy/old.css": css})
    return "legacy/old.css"


def _outside(repo: Path, css: str) -> str:
    write(repo, {"misc/theme.css": css})
    return "misc/theme.css"


def _generated(repo: Path, css: str) -> str:
    write(repo, {"vendor/gen/theme.css": css})
    return "vendor/gen/theme.css"


PLACES = {"legacy": _legacy, "outside": _outside, "generated": _generated}


@pytest.mark.parametrize("app_scope", [None, ADMIN], ids=["all", "admin"])
@pytest.mark.parametrize("place", sorted(PLACES))
def test_story_6_9b_raw_colour_left_out_of_every_app_is_one_shared_issue(
        enterprise: Path, tmp_path: Path, place: str, app_scope: str | None) -> None:
    repo = app_scope_repo(enterprise, tmp_path / "repo", legacy_files=False)
    rel = PLACES[place](repo, RAW_CSS)
    env, code = verify(repo, app_scope=app_scope)
    assert (env["status"], code) == ("FAIL", 1)
    assert [(i["file"], i["appScope"], i["checkId"]) for i in env["issues"]] == [(rel, None, SWEEP)]
    assert "SCOPE_EXCLUDED" in gap_codes(env)
    PLACES[place](repo, TOKEN_CSS)
    env, _ = verify(repo, app_scope=app_scope)
    assert env["issues"] == [] and env["status"] == "NO_NEW_ISSUES" and "SCOPE_EXCLUDED" in gap_codes(env)


def test_story_6_9b_app_scope_admin_never_gets_web_issue(enterprise: Path, tmp_path: Path) -> None:
    repo = app_scope_repo(enterprise, tmp_path / "repo", legacy=False)
    add_issue(repo, "src")
    env, _ = verify(repo, app_scope=ADMIN)
    assert env["issues"] == [] and env["status"] == "PASS"
    env, _ = verify(repo)
    assert {i["checkId"] for i in env["issues"]} == {"css-design-values"}


# --- sweep exception globs ----------------------------------------------------------------------------------------

def _sweep_entry(glob: str, value: str = "#ff0000") -> dict[str, Any]:
    return {"id": "EX-SWEEP", "ruleId": "FND-001", "checkId": SWEEP, "glob": glob, "value": value, "ticket": "UX-9",
            "reason": "Brand", "owner": "A", "reviewer": "B", "expires": live_expires(), "mitigation": "Reviewed"}


def _with_register(repo: Path, entries: list[dict[str, Any]]) -> None:
    cfg = read_config(repo)
    write(repo, {cfg["paths"]["exceptionRegister"] if "paths" in cfg and "exceptionRegister" in cfg["paths"]
                 else cfg["exceptionRegisterRef"]: json.dumps(entries, indent=2) + "\n"})


TS_FILES = {"lib/colors.ts": "export const RED = '#ff0000';\n", "lib/messages.ts": "export const M = 'x';\n",
            "tools/brand.ts": "export const B = 'y';\n"}


@pytest.mark.parametrize("glob, condition", [
    ("**/*.ts", "glob-matches-every-swept-file-of-suffix-.ts"),
    # every swept file of `web` covers its File UI too: the Story 6.9 condition is named first
    ("src/**", "glob-matches-every-file-ui-of-app-scope-web"),
], ids=["suffix", "app-scope"])
def test_story_6_9b_sweep_glob_covering_a_whole_group_is_invalid(enterprise: Path, tmp_path: Path, glob: str,
                                                                 condition: str) -> None:
    repo = app_scope_repo(enterprise, tmp_path / "repo", legacy=False)
    write(repo, TS_FILES)
    _with_register(repo, [_sweep_entry(glob)])
    env, code = verify(repo)
    assert (env["status"], code, env["reasonCode"]) == ("ERROR", 2, "EXCEPTION_INVALID")
    assert env["invalidException"] == {"id": "EX-SWEEP", "condition": condition}


def test_story_6_9b_partial_ts_glob_exempting_a_literal_is_exceptions_active(enterprise: Path, tmp_path: Path) -> None:
    repo = app_scope_repo(enterprise, tmp_path / "repo", legacy=False)
    write(repo, TS_FILES)
    _with_register(repo, [_sweep_entry("lib/colors.ts")])
    env, code = verify(repo)
    assert (env["status"], code, env["issues"]) == ("NO_NEW_ISSUES", 0, [])
    assert "EXCEPTIONS_ACTIVE" in gap_codes(env)


# --- Framework token files -----------------------------------------------------------------------------------------

TS_REL = "src/tokens.ts"
MANIFEST_REL = ".uxui/managed-files.json"
WEB = {"platform": "web", "sourceRoots": ["src"], "adapters": ["css-html", "jsx"],
       "accessibility": {"target": "WCAG-2.2-AA", "scope": ["src"]}}


def test_story_6_9b_exported_token_file_is_exempt_until_edited(tmp_path: Path) -> None:
    root = tmp_path / "app"
    root.mkdir()
    for args in (("init", "--project", root, "--agents", "claude"),
                 ("tokens", "export", "--project", root, "--format", "ts", "--out", "src")):
        r = run_cli(*args, "--apply", "--json")
        assert r.returncode == 0, r.stdout + r.stderr
    write(root, {"src/app.css": ".ok { margin: 0; }\n"})
    write_config(root, {**read_config(root), **WEB})
    env, _ = verify(root)
    assert env["status"] == "PASS", (env.get("reasonCode"), env.get("error"))
    assert sweep_issues(env) == [] and env["sweptFileCount"].get(".ts", 0) == 0
    token = root / TS_REL
    token.write_text(token.read_text(encoding="utf-8") + "export const RED = '#ff0000'\n", encoding="utf-8")
    manifest = json.loads((root / MANIFEST_REL).read_text(encoding="utf-8"))
    digest = hashlib.sha256(token.read_bytes()).hexdigest()
    _forge(manifest, TS_REL, digest)
    (root / MANIFEST_REL).write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    env, code = verify(root)
    lines = token.read_text(encoding="utf-8").splitlines()
    assert (env["status"], code) == ("FAIL", 1), (env.get("reasonCode"), env.get("error"), env.get("message"))
    # once edited the file is no longer a Framework token file: it is swept whole, its token values included
    assert (TS_REL, len(lines)) in [(i["file"], i["line"]) for i in sweep_issues(env)]


def _forge(node: Any, rel: str, digest: str) -> None:
    """Every `sha256` next to `rel` in the Ownership manifest becomes `digest` (a hand edit; never a proof)."""
    if isinstance(node, dict):
        if rel in node.values():
            for key in node:
                if "sha256" in key.lower():
                    node[key] = digest
        for value in node.values():
            _forge(value, rel, digest)
    elif isinstance(node, list):
        for value in node:
            _forge(value, rel, digest)
