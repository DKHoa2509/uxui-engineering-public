"""Story 6.9b (FR-22, FR-23; AD-2, AD-9, AD-11, AD-13): `raw-literal-sweep` in narrow runs and behind Tailwind decoys.

- AC 6: the Scope file of `changed`/`staged` holds swept files (`lib/colors.ts` outside `sourceRoots`): staged raw
  index vs clean disk, and the reverse; an old error unchanged since the base is not reported by narrow runs; a
  Tailwind config changed on disk after staging does not change how `staged` reads the staged class.
- AC 1: sweep exception coverage is computed on every candidate before the narrow Scope (a run changing one file the
  glob does not match).
- AC 4: a decoy Tailwind config never hides the real one (`configPath`, a nearer decoy, a `postcss.config.js` path);
  dynamic configs are `PARTIAL` / `TAILWIND_CONFIG_UNRESOLVED`; `tailwind.config.*`/`postcss.config.*` are swept.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tests.app_scope_repos import enterprise_fixture
from tests.exception_fixtures import live_expires
from tests.scope_git_repos import commit_all, git
from tests.sweep_repos import SWEEP, gap_codes, set_config, sweep_issues, sweep_repo, verify, write

RAW = "export const RED = '#ff0000';\n"
CLEAN = "export const RED = 'red-ish';\n"
COLORS = "lib/colors.ts"


@pytest.fixture(scope="module")
def enterprise(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return enterprise_fixture(tmp_path_factory)


def _git_repo(enterprise: Path, dest: Path, files: dict[str, str]) -> Path:
    repo = sweep_repo(enterprise, dest, files)
    git(repo, "init", "-q")
    commit_all(repo)
    return repo


def test_story_6_9b_staged_ts_file_alone_is_in_scope_and_fails(enterprise: Path, tmp_path: Path) -> None:
    repo = _git_repo(enterprise, tmp_path / "repo", {})
    write(repo, {COLORS: RAW})
    git(repo, "add", COLORS)
    env, code = verify(repo, scope="staged")
    assert (env["status"], code, env["scopeFileCount"]) == ("FAIL", 1, 1)
    assert [i["file"] for i in sweep_issues(env)] == [COLORS]


def test_story_6_9b_staged_reads_the_index_and_changed_reads_the_disk(enterprise: Path, tmp_path: Path) -> None:
    repo = _git_repo(enterprise, tmp_path / "repo", {COLORS: "export const RED = 'base';\n"})
    write(repo, {COLORS: RAW})
    git(repo, "add", COLORS)
    write(repo, {COLORS: CLEAN})
    staged, _ = verify(repo, scope="staged")
    assert (staged["status"], staged["scopeFileCount"]) == ("FAIL", 1)
    git(repo, "add", COLORS)
    write(repo, {COLORS: RAW})
    staged, _ = verify(repo, scope="staged")
    changed, _ = verify(repo, scope="changed")
    assert (staged["status"], staged["scopeFileCount"]) == ("NO_NEW_ISSUES", 1)
    assert (changed["status"], changed["scopeFileCount"]) == ("FAIL", 1)


def test_story_6_9b_old_error_unchanged_since_base_is_not_reported_by_narrow_runs(enterprise: Path,
                                                                                    tmp_path: Path) -> None:
    repo = _git_repo(enterprise, tmp_path / "repo", {COLORS: RAW})
    css = repo / "src" / "app.css"
    css.write_text(css.read_text(encoding="utf-8") + "\n/* reviewed */\n", encoding="utf-8")
    git(repo, "add", "src/app.css")
    for scope in ("changed", "staged"):
        env, _ = verify(repo, scope=scope)
        assert env["issues"] == [] and env["status"] == "NO_NEW_ISSUES", scope
    env, _ = verify(repo)
    assert env["status"] == "FAIL" and [i["file"] for i in sweep_issues(env)] == [COLORS]


TAILWIND_TOKEN = "module.exports = { theme: { extend: { colors: { brand: 'var(--ds-semantic-color-text-primary)' } } } };\n"
TAILWIND_RAW = "module.exports = { theme: { extend: { colors: { brand: '#ff0000' } } } };\n"
BRAND_TSX = 'export const A = () => <div className="bg-brand" />;\n'


def test_story_6_9b_staged_reads_the_staged_tailwind_config(enterprise: Path, tmp_path: Path) -> None:
    repo = _git_repo(enterprise, tmp_path / "repo", {})
    write(repo, {"tailwind.config.js": TAILWIND_TOKEN, "src/a.tsx": BRAND_TSX})
    git(repo, "add", "-A")
    write(repo, {"tailwind.config.js": TAILWIND_RAW})
    env, _ = verify(repo, scope="staged")
    assert env["issues"] == [] and env["status"] == "NO_NEW_ISSUES"


def test_story_6_9b_sweep_exception_coverage_counts_every_candidate(enterprise: Path, tmp_path: Path) -> None:
    files = {COLORS: RAW, "lib/messages.ts": "export const M = 'x';\n", "tools/brand.ts": "export const B = 'y';\n"}
    repo = _git_repo(enterprise, tmp_path / "repo", files)
    entry = {"id": "EX-SWEEP", "ruleId": "FND-001", "checkId": SWEEP, "glob": "lib/**", "value": "#ff0000",
             "ticket": "UX-9", "reason": "Brand", "owner": "A", "reviewer": "B", "expires": live_expires(),
             "mitigation": "Reviewed"}
    write(repo, {"governance/exceptions.json": json.dumps([entry]) + "\n"})
    commit_all(repo, "register")
    write(repo, {"tools/brand.ts": "export const B = 'z';\n"})
    env, code = verify(repo, scope="changed")
    assert (env["status"], code, env["scopeFileCount"]) == ("NO_NEW_ISSUES", 0, 1)
    assert "EXCEPTIONS_ACTIVE" in gap_codes(env)


# --- Tailwind decoys ---------------------------------------------------------------------------------------------

DECOY = "module.exports = { theme: { extend: { colors: { brand: 'var(--ds-semantic-color-text-primary)' } } } };\n"
REAL = "module.exports = {\n  theme: { extend: { colors: {\n    brand: '#ff0000',\n  } } },\n};\n"
REAL_LINE = 3


def _decoy_config_path(repo: Path) -> str:
    write(repo, {"tailwind.config.js": REAL, "tailwind.uxui.js": DECOY})
    set_config(repo, adapterOptions={"tailwind": {"configPath": "tailwind.uxui.js"}})
    return "tailwind.config.js"


def _decoy_nearer(repo: Path) -> str:
    write(repo, {"tailwind.config.js": REAL, "src/tailwind.config.js": DECOY})
    return "tailwind.config.js"


def _postcss_only(repo: Path) -> str:
    write(repo, {"tw/real.config.js": REAL, "tailwind.config.js": DECOY,
                 "postcss.config.js": "module.exports = { plugins: [require('tailwindcss')({ config: './tw/real.config.js' })] };\n"})
    return "tw/real.config.js"


@pytest.mark.parametrize("release", [False, True], ids=["full", "release"])
@pytest.mark.parametrize("variant", [_decoy_config_path, _decoy_nearer, _postcss_only],
                         ids=["configPath", "nearer", "postcss"])
def test_story_6_9b_decoy_tailwind_config_never_hides_the_real_one(enterprise: Path, tmp_path: Path, variant: Any,
                                                                   release: bool) -> None:
    repo = sweep_repo(enterprise, tmp_path / "repo", {"src/a.tsx": BRAND_TSX}, release=release)
    real = variant(repo)
    env, code = verify(repo, release=release)
    assert (env["status"], code) == ("FAIL", 1)
    assert (real, REAL_LINE) in [(i["file"], i["line"]) for i in sweep_issues(env)]
    assert [i["ruleId"] for i in env["issues"] if i["file"] == "src/a.tsx"] == ["FND-001"]


DYNAMIC = [
    {"tailwind.config.js": "module.exports = { theme: { extend: { colors: { brand: `#${brandHex}` } } } };\n",
     "tailwind.uxui.js": DECOY},
    {"tailwind.config.js": DECOY,
     "postcss.config.js": "module.exports = { plugins: [require('tailwindcss')({ config: process.env.TW_CONFIG })] };\n"},
]


@pytest.mark.parametrize("release", [False, True], ids=["full", "release"])
@pytest.mark.parametrize("files", DYNAMIC, ids=["template", "env-path"])
def test_story_6_9b_dynamic_tailwind_config_is_partial(enterprise: Path, tmp_path: Path, files: dict[str, str],
                                                       release: bool) -> None:
    repo = sweep_repo(enterprise, tmp_path / "repo", {"src/a.tsx": BRAND_TSX, **files}, release=release)
    env, code = verify(repo, release=release)
    assert env["status"] == "PARTIAL" and env["issues"] == []
    assert "TAILWIND_CONFIG_UNRESOLVED" in env["reasonCodes"]
    assert env["sweptFileCount"][".js"] >= len(files)
