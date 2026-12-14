"""Story 6.10a (FR-22; AD-9, AD-10, AD-24): Source adapters in several processes, results independent of the count.

- AC 1: `verify.workers` 1 and 8 give the same Envelope (without `runId`, `timestamp`), Issue order included; the
  pool really starts (one process per `MIN_FILES_PER_WORKER` files, lowered here so a small fixture uses 8).
- AC 2: what a worker hands back (`workers.pool.channel`, recorded) holds Issues and entries, no fact of a Check that
  needs one file only; a Check declared as gathering several files gets only its own fact kinds back, and the
  Envelope is the one of the same Check run on each file.
- AC 3: the `.ts` pre-filter (Story 6.4 class strings): same Issues and Envelope on and off, but for its two counters
  `tsFilesScanned` (parsed) and `tsFilesPrefiltered` (skipped); a class constant in a `.ts` file without class-merge call, used as `className={danger}`,
  stays `FAIL` (sweep at the declaration) with the use counted in `unanalyzedClassExpressions`, on and off, 1 and 8.
- AC 5: the existing suite and the negative regression suite run unchanged (`tests/test_regression_suites.py`).
Module name starts with `test_verify`: `exec_guard` checks that `uxui_cli` starts no process but `git` itself (the
pool's interpreter is started by `multiprocessing`, outside any `uxui_cli` frame that launches a program).
"""
from __future__ import annotations

import dataclasses
from pathlib import Path
from typing import Any

import pytest

from tests.app_scope_repos import enterprise_fixture, read_config, write_config
from tests.sweep_repos import sweep_issues, sweep_repo, verify
from uxui_cli.verify import VERIFY_CHECKS, DESIGN_RULE_ID, CheckDecl, Fact, FileWork, SourceFacts, worker_process_count

VOLATILE = ("runId", "timestamp", "cache")  # Story 7.6a: `cache` reports the reuse itself
POOL_THRESHOLD = "uxui_cli.verify.workers.pool.MIN_FILES_PER_WORKER"  # files per process before another one starts
CHANNEL = "uxui_cli.verify.workers.pool.channel"  # what a worker hands back for one file
PREFILTER = "uxui_cli.verify.scan_work.TS_PREFILTER"
REGISTRY = "uxui_cli.verify.checks.VERIFY_CHECKS"
PREFILTER_COUNTERS = ("tsFilesScanned", "tsFilesPrefiltered")
SOURCES = "fileReasonCodeSources"
WORKERS = 8
TSX = 'import { cn } from "./cn";\nexport const A = () => <div className={cn("p-4", "bg-[#123456]")} style={{ color: "#ff0000" }} />;\n'
CSS = ".a { color: #00ff00; margin: 13px; }\n"
TS_WITH_CN = 'import { cn } from "./cn";\nexport const card = cn("text-[#abcdef]", "p-2");\n'
TS_PLAIN = "export const answer = 42;\nexport const name = 'x';\n"
DANGER_TS = "export const danger = 'bg-[#123456]';\n"
BROKEN_TS = "export const = ;\n"  # a syntax error: `PARTIAL` with and without the pre-filter (the sweep parses it)
DANGER_TSX = 'import { danger } from "./danger";\nexport const B = () => <div className={danger} />;\n'
FILES_PER_KIND = 4  # files of each kind: 4 kinds x 4 = 16 items, 2 per process at 8 processes


@pytest.fixture(scope="module")
def enterprise(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return enterprise_fixture(tmp_path_factory)


@pytest.fixture
def small_pool(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(POOL_THRESHOLD, 1)


def _files() -> dict[str, str]:
    out: dict[str, str] = {"src/cn.ts": "export const cn = (...a: string[]) => a.join(' ');\n",
                           "src/danger.ts": DANGER_TS, "src/B.tsx": DANGER_TSX,
                           "src/broken.ts": BROKEN_TS}
    for i in range(FILES_PER_KIND):
        out |= {f"src/c{i}/A.tsx": TSX, f"src/c{i}/a.css": CSS, f"src/c{i}/card.ts": TS_WITH_CN,
                f"src/c{i}/plain.ts": TS_PLAIN}
    return out


def _repo(enterprise: Path, dest: Path, workers: int) -> Path:
    repo = sweep_repo(enterprise, dest, _files())
    cfg = read_config(repo)
    write_config(repo, {**cfg, "verify": {**cfg.get("verify", {}), "workers": workers}})
    return repo


def _stable(env: dict[str, Any], *drop: str) -> dict[str, Any]:
    return {k: v for k, v in env.items() if k not in (*VOLATILE, *drop)}


def _workers(repo: Path, n: int) -> None:
    cfg = read_config(repo)
    write_config(repo, {**cfg, "verify": {**cfg.get("verify", {}), "workers": n}})


def test_ac1_workers_1_and_8_give_the_same_envelope(enterprise: Path, tmp_path: Path, small_pool: None) -> None:
    repo = _repo(enterprise, tmp_path / "repo", 1)
    one, _ = verify(repo)
    _workers(repo, WORKERS)
    eight, _ = verify(repo)
    assert worker_process_count(WORKERS, len(_files())) == WORKERS
    assert one["status"] == "FAIL" and one["issues"] and _stable(one) == _stable(eight)
    assert [i["fingerprint"] for i in one["issues"]] == [i["fingerprint"] for i in eight["issues"]]


def _facts_in(value: Any) -> list[Any]:
    if isinstance(value, (Fact, SourceFacts)):
        return [value]
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return [f for field in dataclasses.fields(value) for f in _facts_in(getattr(value, field.name))]
    if isinstance(value, dict):
        return [f for v in value.values() for f in _facts_in(v)]
    if isinstance(value, (list, tuple)):
        return [f for v in value for f in _facts_in(v)]
    return []


def _record(monkeypatch: pytest.MonkeyPatch) -> list[FileWork]:
    seen: list[FileWork] = []

    def recorder(work: FileWork) -> FileWork:
        seen.append(work)
        return work
    monkeypatch.setattr(CHANNEL, recorder)
    return seen


def test_ac2_channel_carries_no_fact_of_single_file_checks(enterprise: Path, tmp_path: Path,
                                                           monkeypatch: pytest.MonkeyPatch) -> None:
    seen = _record(monkeypatch)
    env, _ = verify(_repo(enterprise, tmp_path / "repo", 1))
    assert len(seen) >= len(_files()) - 1 and env["issues"]
    assert [_facts_in(w) for w in seen if _facts_in(w)] == []


def _gathering_check(gathers: frozenset[str]) -> CheckDecl:
    def run(facts: Any, _diag: Any, _ctx: Any) -> list[dict[str, Any]]:
        return [{"ruleId": DESIGN_RULE_ID, "message": "custom property seen", "checkId": "theme-table",
                 "file": f.file, "line": f.line, "column": f.column, "snippet": f.snippet} for f in facts]
    return CheckDecl("theme-table", (DESIGN_RULE_ID,), frozenset({"custom_property"}), run, gathers=gathers)


def test_ac2_gathering_check_gets_only_its_fact_kinds(enterprise: Path, tmp_path: Path,
                                                      monkeypatch: pytest.MonkeyPatch) -> None:
    repo = _repo(enterprise, tmp_path / "repo", 1)
    (repo / "src" / "theme.css").write_text(":root { --x: var(--ds-semantic-color-text-primary); }\n", "utf-8")
    monkeypatch.setattr(REGISTRY, (*VERIFY_CHECKS, _gathering_check(frozenset())))
    local, _ = verify(repo)
    seen = _record(monkeypatch)
    monkeypatch.setattr(REGISTRY, (*VERIFY_CHECKS, _gathering_check(frozenset({"custom_property"}))))
    gathered, _ = verify(repo)
    kinds = {f.kind for w in seen if w.gathered is not None for f in w.gathered.facts}
    assert kinds == {"custom_property"}
    assert _stable(local) == _stable(gathered) and any(i["checkId"] == "theme-table" for i in gathered["issues"])


@pytest.mark.parametrize("workers", [1, WORKERS])
def test_ac3_ts_prefilter_changes_only_its_counters(enterprise: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                                                    small_pool: None, workers: int) -> None:
    repo = _repo(enterprise, tmp_path / "repo", workers)
    on, _ = verify(repo)
    monkeypatch.setattr(PREFILTER, False)
    off, _ = verify(repo)
    ts_files = len([r for r in _files() if r.endswith(".ts")])
    assert (on["tsFilesScanned"], on["tsFilesPrefiltered"]) == (FILES_PER_KIND + 1, ts_files - FILES_PER_KIND - 1)
    assert (off["tsFilesScanned"], off["tsFilesPrefiltered"]) == (ts_files, 0)
    assert _stable(on, *PREFILTER_COUNTERS, SOURCES) == _stable(off, *PREFILTER_COUNTERS, SOURCES)
    # Story 7.6a: a prefiltered file never reaches the JSX adapter, so only `bySource` may name one source fewer;
    # the codes and their file counts stay the same.
    assert _code_files(on) == _code_files(off)


def _code_files(env: dict[str, Any]) -> dict[str, int]:
    return {code: entry["files"] for code, entry in env[SOURCES].items()}


@pytest.mark.parametrize("workers", [1, WORKERS])
def test_ac3_class_constant_outside_merge_call_never_passes(enterprise: Path, tmp_path: Path,
                                                            monkeypatch: pytest.MonkeyPatch, small_pool: None,
                                                            workers: int) -> None:
    repo = sweep_repo(enterprise, tmp_path / "repo", {"src/danger.ts": DANGER_TS, "src/B.tsx": DANGER_TSX})
    _workers(repo, workers)
    on, _ = verify(repo)
    monkeypatch.setattr(PREFILTER, False)
    off, _ = verify(repo)
    assert on["status"] == "FAIL" and [i["file"] for i in sweep_issues(on)] == ["src/danger.ts"]
    assert on["unanalyzedClassExpressions"] >= 1 and on["partiallyCheckedFiles"] >= 1
    for key in ("status", "unanalyzedClassExpressions", "partiallyCheckedFiles", "partialFiles", "issues"):
        assert on[key] == off[key], key
