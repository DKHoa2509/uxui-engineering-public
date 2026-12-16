"""Story 7.6a (FR-22, FR-52, FR-57; AD-9, AD-11, AD-21, AD-24; NFR-1): the run measures itself in the Envelope.

- AC 1: `cache` `{state, hits, misses}`: `off` / `cold` / `warm` / `partial`; a `full` run on an empty cache is
  `cold`, the same run again `warm`, a `changed` run after one File UI edit `partial` with misses; the Envelopes are
  the same but `cache`, `runId`, `timestamp`; `cache` never changes status, codes or gaps.
- AC 2: `contrastPairsByTheme` per App scope and theme: `dark` differs from `light` exactly as built; the sums are the
  run's two pair counts and each App scope's `tokenContrast` counts.
- AC 3: `fileReasonCodeSources`: a `.tsx` syntax error the JSX/TSX Source adapter recovers (and the sweep's JS lexer
  too: one file, two sources), a `.css` file only the sweep's CSS lexer reads and recovers.
- AC 5: the three fields are optional in the Envelope schema (an Envelope without them is still valid).
The benchmark half (AC 4) is in `tests/test_verify_benchmark.py`.
"""
from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Any

import pytest

from tests.contrast_fixtures import THEMES, TOKENS_CSS, token_css
from tests.scope_git_repos import commit_all, git
from tests.sweep_repos import sweep_repo, verify, write
from tests.test_verify_jsx_run import enterprise  # noqa: F401  (module fixture)
from tests.token_bridge_fixtures import FULL_ROLE_TOKENS, bridged_project, full_bridge_doc, tsx_each
from uxui_cli.kernel import verify_envelope_errors
from uxui_cli.verify import CACHE_DIR_PREFIX, CacheTally, cache_field, cache_state, file_code_sources, run_verify

VOLATILE = ("runId", "timestamp", "cache")
SHARED = 0o755  # a cache directory others can read: the cache is off (Story 6.10a AC 5)
FILES = {"src/Page.tsx": "export const Page = () => <div style={{ color: '#123456' }} />;\n",
         "src/look.css": ".x { color: #abcdef; }\n",
         # A Framework test file: every run builds the import graph, so a `changed` run reuses the unchanged files'
         # import specifiers (a project with nothing else to reuse gives a `cold` changed run, which is right).
         "src/__tests__/Page.test.tsx": "import { Page } from '../Page';\nexport const T = () => <Page />;\n"}
EDIT = {"src/Page.tsx": FILES["src/Page.tsx"] + "export const Two = () => <i style={{ color: '#222222' }} />;\n"}
NEW_FIELDS = ("cache", "contrastPairsByTheme", "fileReasonCodeSources")
PARSE = "PARSE_ERROR_RECOVERED"
BROKEN_TSX = "export const A = () => <div className=\"a\">;\nexport const = 1;\n"
BROKEN_CSS = ".a { color red; }\n.b { margin: 0 }\n"


def _stable(env: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in env.items() if k not in VOLATILE}


def _fresh_temp() -> Path:
    tempfile.tempdir = tempfile.mkdtemp(prefix="s76a", dir=tempfile.gettempdir())
    return Path(tempfile.tempdir)


needs_posix = pytest.mark.skipif(not hasattr(os, "getuid"), reason="POSIX owner and mode checks")


# --- AC 1 -----------------------------------------------------------------------------------------------------

@pytest.mark.parametrize(("on", "hits", "misses", "state"), [
    (False, 3, 4, "off"), (True, 0, 0, "cold"), (True, 0, 5, "cold"), (True, 5, 0, "warm"), (True, 2, 1, "partial")])
def test_story_7_6a_cache_state_rule(on: bool, hits: int, misses: int, state: str) -> None:
    assert cache_state(on, hits, misses) == state
    tally = CacheTally(hits, misses)
    assert cache_field(on, tally) == {"state": state, "hits": hits if on else 0, "misses": misses if on else 0}


@needs_posix
def test_story_7_6a_cache_is_cold_then_warm_then_partial(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    project = sweep_repo(enterprise, tmp_path / "repo", FILES)
    git(project, "init", "-q")
    base = commit_all(project)
    _fresh_temp()
    cold, warm = verify(project)[0], verify(project)[0]
    assert (cold["cache"]["state"], cold["cache"]["hits"]) == ("cold", 0) and cold["cache"]["misses"] > 0
    assert (warm["cache"]["state"], warm["cache"]["misses"]) == ("warm", 0) and warm["cache"]["hits"] > 0
    assert _stable(cold) == _stable(warm)
    write(project, EDIT)
    changed = verify(project, scope="changed", base=base)[0]
    assert changed["cache"]["state"] == "partial" and changed["cache"]["misses"] > 0 and changed["cache"]["hits"] > 0
    (_fresh_temp() / f"{CACHE_DIR_PREFIX}{os.getuid()}").mkdir(mode=SHARED)
    off = verify(project, scope="changed", base=base)[0]
    assert off["cache"] == {"state": "off", "hits": 0, "misses": 0}
    # The field never decides anything: same status, codes and gaps with the cache off or partly used.
    assert _stable(off) == _stable(changed)
    for key in ("status", "reasonCode", "reasonCodes", "conformanceGaps"):
        assert off[key] == changed[key], key


def test_story_7_6a_run_stopped_before_its_files_has_no_cache_state(tmp_path: Path) -> None:
    env, _ = run_verify(tmp_path)
    assert env["reasonCode"] == "MISSING_CONFIG" and verify_envelope_errors(env) == []
    assert (env["cache"], env["contrastPairsByTheme"], env["fileReasonCodeSources"]) == (None, [], {})
    assert list(env)[-len(NEW_FIELDS) - 5:-5] == list(NEW_FIELDS)  # after `svgAssetCount`, before signals + config fields


# --- AC 2 -----------------------------------------------------------------------------------------------------

def test_story_7_6a_contrast_pairs_by_theme(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    css = token_css(FULL_ROLE_TOKENS, THEMES, {"dark": {"--background": "var(--nowhere)"}})  # dark only
    repo = bridged_project(enterprise, tmp_path, {"src/a.tsx": tsx_each("bg-primary", "text-chart-1")},
                           full_bridge_doc())
    (repo / TOKENS_CSS).write_text(css, encoding="utf-8")
    env, _ = verify(repo)
    rows = {(r["appScope"], r["theme"]): (r["contrastPairsEvaluated"], r["contrastPairsNotEvaluated"])
            for r in env["contrastPairsByTheme"]}
    assert sorted(rows) == [("web", "dark"), ("web", "light")]
    light, dark = rows[("web", "light")], rows[("web", "dark")]
    pairs = sum(light)
    assert light == (pairs, 0) and sum(dark) == pairs and dark[1] > 0  # only `dark` has pairs not evaluated
    assert sum(e for e, _ in rows.values()) == env["contrastPairsEvaluated"]
    assert sum(n for _, n in rows.values()) == env["contrastPairsNotEvaluated"]
    scope = env["tokenContrast"][0]
    assert (scope["contrastPairsEvaluated"], scope["contrastPairsNotEvaluated"]) == (light[0] + dark[0], dark[1])


# --- AC 3 -----------------------------------------------------------------------------------------------------

def test_story_7_6a_file_codes_by_source(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    env, _ = verify(sweep_repo(enterprise, tmp_path / "repo", {"src/Broken.tsx": BROKEN_TSX,
                                                               "lib/broken.css": BROKEN_CSS}))
    by_file = {p["file"]: p["reasonCodes"] for p in env["partialFiles"]}
    assert PARSE in by_file["src/Broken.tsx"] and PARSE in by_file["lib/broken.css"]
    parse = env["fileReasonCodeSources"][PARSE]
    assert parse["files"] == sum(PARSE in codes for codes in by_file.values()) == 2
    # The `.tsx` file: the Source adapter and the sweep's JS lexer both recovered; counted once in `files`.
    assert parse["bySource"] == {"jsx": 1, "raw-literal-sweep:css": 1, "raw-literal-sweep:js": 1}
    for code, entry in env["fileReasonCodeSources"].items():
        carrying = [f for f, codes in by_file.items() if code in codes]
        carrying += [n["file"] for n in env["notRunFiles"] if n["reasonCode"] == code]
        carrying += [u["file"] for u in env["unsupportedFiles"] if u["reasonCode"] == code]
        assert entry["files"] == len(carrying) and sum(entry["bySource"].values()) >= entry["files"]


def test_story_7_6a_one_file_from_two_sources_counts_once_in_total() -> None:
    class Work:
        def __init__(self, sources: dict[str, list[str]]) -> None:
            self.code_sources = sources

    partial = [{"file": "a.tsx", "reasonCode": PARSE, "reasonCodes": [PARSE]},
               {"file": "b.css", "reasonCode": PARSE, "reasonCodes": [PARSE]}]
    not_run = [{"file": "c.tsx", "reasonCode": "ADAPTER_DEPENDENCY_MISSING"},
               {"file": "d.css", "reasonCode": "SOURCE_FILE_REFUSED"}]
    works = {"a.tsx": Work({PARSE: ["jsx", "raw-literal-sweep:js"]}), "b.css": Work({PARSE: ["raw-literal-sweep:css"]})}
    out = file_code_sources(partial, not_run, ["e.vue"], works)
    assert out[PARSE] == {"files": 2, "bySource": {"jsx": 1, "raw-literal-sweep:css": 1, "raw-literal-sweep:js": 1}}
    assert out["ADAPTER_DEPENDENCY_MISSING"] == {"files": 1, "bySource": {"import-graph": 1}}
    assert out["SOURCE_FILE_REFUSED"] == {"files": 1, "bySource": {"raw-literal-sweep:safe-read": 1}}
    assert out["UNSUPPORTED_SOURCE_FILE"] == {"files": 1, "bySource": {"file-selection": 1}}


# --- AC 5 -----------------------------------------------------------------------------------------------------

def test_story_7_6a_fields_are_optional_in_the_schema(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    env, _ = verify(sweep_repo(enterprise, tmp_path / "repo", FILES))
    assert all(k in env for k in NEW_FIELDS)
    old = {k: v for k, v in env.items() if k not in NEW_FIELDS}
    assert verify_envelope_errors(old) == []
    bad = {**env, "cache": {"state": "hot", "hits": 0, "misses": 0}}
    assert verify_envelope_errors(bad) != []
