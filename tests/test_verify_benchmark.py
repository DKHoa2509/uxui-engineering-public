"""Story 6.10b (NFR-1, FR-21, FR-22; AD-5, AD-24; audit TR-21): benchmark of verify and `uxui status`, SM-2 coverage.

- AC 1-2 (benchmark, opt-in: `UXUI_BENCHMARK=1`, minutes long): a synthetic installed project with the target repo's
  counts (7,000 File UI `.tsx`/`.css`, 8,900 `.ts`, 30% of them with `cn()`/`cva()`); `full` with a cold cache
  ≤ 60 s, `changed` with 100 files p95 ≤ 10 s, `changed` and `staged` with 20 files p95 ≤ 5 s with the cache of an
  earlier run and ≤ 60 s on an empty cache (Story 7.6a, NFR-1 amended 2026-12-14), `uxui status --json`
  p95 ≤ 2 s; p95 over 20 runs at rank ceil(0.95 n); printed with cache state (set up, and each Envelope's `cache.state`), runs, samples, cores, Python and OS
  (`runner: ci` apart). Always run: the p95 rank rule and the benchmark itself on a tiny project (no budget).
- AC 3 (SM-2 ratio): 100 File UI, 94 checked by a Source adapter, 6 left out by the config give 94/100 and miss
  SM-2 although the sweep read them all; one of the 6 checked in part gives 95/100, still never `PASS`. The
  denominator is PRD §3's (`config.select_ui_files`): test/story files nothing imports are not in it (7.6 follow-up).
The measurement on a copy of the target repo is in the completion notes of the story (no test reads that repo).
"""
from __future__ import annotations

import json
import os
from fractions import Fraction
from pathlib import Path

import pytest

from tests.app_scope_repos import enterprise_fixture
from tests.sweep_repos import sweep_repo, verify, write
from tests.test_verify_changed_scope_baseline import VERSION, _release_source
from tests.verify_bench.coverage import SM2_MIN_COVERAGE, repo_coverage
from tests.verify_bench.run import budgets_missed, install, run_benchmark
from tests.verify_bench.stats import MIN_P95_SAMPLES, p95
from tests.verify_bench.synthetic import TARGET

BENCH_ENV = "UXUI_BENCHMARK"
SMOKE_DIVISOR = 1_000  # the always-run smoke: 1/1000 of the target counts
SMOKE_RUNS = 2
TOTAL_UI, EXCLUDED_UI = 100, 6
EXCLUDED_DIR = "src/legacy"
CLEAN_CSS = ".a { color: var(--ds-semantic-color-text-primary); }\n"
STORY_TSX = "export const S = () => <div className=\"p\" />;\n"
PARTIAL_TSX = "export const A = ({ c }: { c: string }) => <div className={c} />;\n"  # a class expression not read


def test_ac_tr21_p95_is_the_sample_at_rank_ceil_095_n() -> None:
    samples = [float(n) for n in range(MIN_P95_SAMPLES, 0, -1)]  # 20 .. 1, unsorted on purpose
    assert p95(samples) == 19.0  # ceil(0.95 * 20) = 19th of 1..20
    assert p95([*samples, 21.0]) == 20.0  # ceil(0.95 * 21) = 20
    with pytest.raises(ValueError):
        p95([])


def test_ac_tr21_benchmark_runs_on_a_tiny_project(tmp_path: Path) -> None:
    project, artifact = install(tmp_path, TARGET.scaled(SMOKE_DIVISOR), VERSION, _release_source(tmp_path / "src"))
    result = run_benchmark(project, artifact, runs=SMOKE_RUNS)
    names = [(m["name"], m["cache"], m["runs"]) for m in result["measures"]]
    assert names[:2] == [("full", "cold", 1), ("full", "warm", 1)]
    assert [n for n, _c, runs in names[2:] if runs == SMOKE_RUNS] == ["changed-100", "changed-20", "staged-20", "status"]
    # Story 7.6a: `changed`/`staged` with 20 files once on an empty cache too; every verify run prints `cache.state`.
    assert names[5:7] == [("changed-20", "cold", 1), ("staged-20", "cold", 1)]
    # Setup labels describe the attempted cache reuse; the Envelope reports what was actually safe to use.
    states = {(m["name"], m["cache"]): m["cacheStates"] for m in result["measures"]}
    if getattr(os, "getuid", None) is None:  # AD-21: no owner check (Windows), no cache, even on repeat runs.
        for name, setup, runs in names[:-1]:
            assert states[(name, setup)] == ["off"] * runs, states
    else:
        assert states[("full", "cold")] == ["cold"] and states[("full", "warm")] == ["warm"]
        assert states[("changed-20", "cold")] == ["cold"] and states[("staged-20", "cold")] == ["cold"]
        for name in ("changed-100", "changed-20", "staged-20"):  # the edited files are misses, the rest reused
            assert states[(name, "warm")] == ["partial"] * SMOKE_RUNS, states
    assert states[("status", "n/a")] == []
    assert {"cores", "python", "os", "runner"} <= set(result["machine"])
    verify_statuses = {s.split("/")[0] for m in result["measures"][:-1] for s in m["statuses"]}
    assert verify_statuses == {"FAIL"}, result  # a run that checked (raw literals planted), never BLOCKED/ERROR
    assert result["measures"][-1]["statuses"] == ["exit 0"]


@pytest.mark.skipif(not os.environ.get(BENCH_ENV), reason=f"benchmark: set {BENCH_ENV}=1 (minutes, an 8-core machine)")
def test_ac_tr21_benchmark_meets_the_nfr1_budgets(tmp_path: Path) -> None:
    project, artifact = install(tmp_path, TARGET, VERSION, _release_source(tmp_path / "src"))
    result = run_benchmark(project, artifact)
    print(json.dumps(result, indent=2))  # the record: machine, cache state, runs, samples (run with `-s`)
    assert budgets_missed(result) == []


@pytest.fixture(scope="module")
def enterprise(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return enterprise_fixture(tmp_path_factory)


def _hundred(enterprise: Path, dest: Path) -> Path:
    """100 File UI as PRD §3 counts them (the fixture's own included): 94 checked, 6 left out by `excludeGlobs`."""
    repo = sweep_repo(enterprise, dest, excludeGlobs=[f"{EXCLUDED_DIR}/**"])
    own = repo_coverage({}, repo).total  # the fixture's File UI (`src/app.css`, `src/index.html`)
    files = {f"src/c{i}.css": CLEAN_CSS for i in range(TOTAL_UI - EXCLUDED_UI - own)}
    write(repo, files | {f"{EXCLUDED_DIR}/l{i}.css": CLEAN_CSS for i in range(EXCLUDED_UI)})
    return repo


def test_ac_tr21_coverage_94_of_100_misses_sm2_and_95_is_never_pass(enterprise: Path, tmp_path: Path) -> None:
    repo = _hundred(enterprise, tmp_path / "repo")
    env, _ = verify(repo)
    first = repo_coverage(env, repo)
    assert (first.checked, first.total, first.meets_sm2) == (94, 100, False)
    assert env["sweptFileCount"].get(".css", 0) >= TOTAL_UI - EXCLUDED_UI and env["status"] != "PASS"
    (repo / EXCLUDED_DIR / "l0.css").unlink()
    (repo / "src" / "l0.tsx").write_text(PARTIAL_TSX, encoding="utf-8", newline="\n")  # back in scope, in part
    env, _ = verify(repo)
    second = repo_coverage(env, repo)
    assert (second.checked, second.total, second.partial, second.meets_sm2) == (95, 100, 1, True)
    assert Fraction(second.checked, second.total) == SM2_MIN_COVERAGE and env["status"] == "PARTIAL"
    assert "SCOPE_EXCLUDED" in [g["code"] for g in env["conformanceGaps"]] and env["partiallyCheckedFiles"] == 1


def test_ac_tr21_sm2_denominator_leaves_out_test_and_story_files_nothing_imports(enterprise: Path,
                                                                                 tmp_path: Path) -> None:
    """PRD §3: a Framework test/story glob file is File UI only when product code imports it (7.6 follow-up)."""
    repo = _hundred(enterprise, tmp_path / "repo")
    write(repo, {"src/a.test.tsx": STORY_TSX, "src/b.stories.tsx": STORY_TSX, "src/__tests__/c.tsx": STORY_TSX})
    env, _ = verify(repo)
    alone = repo_coverage(env, repo)
    assert (alone.checked, alone.total) == (94, 100)  # none of the three is in the denominator
    assert not {"src/a.test.tsx", "src/b.stories.tsx", "src/__tests__/c.tsx"} & set(env["checkedFiles"])
    write(repo, {"src/page.tsx": "import { S } from './b.stories';\nexport const P = () => <S />;\n"})
    env, _ = verify(repo)
    reached = repo_coverage(env, repo)
    assert (reached.checked, reached.total) == (96, 102)  # `page.tsx` and the story it imports, both checked
    assert "src/b.stories.tsx" in env["checkedFiles"]
