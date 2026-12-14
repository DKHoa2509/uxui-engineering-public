"""Run the Story 6.10b benchmark (NFR-1, TR-21) on an installed synthetic project, through the CLI (`run_cli`).

Measured, each with its cache state, run count and every sample: `verify --scope full` with a cold cache (a new
temp directory) and warm; `verify --scope changed` with 100 changed files; `changed` and `staged` with 20 changed
files; `uxui status --json`. Every p95 uses at least `MIN_P95_SAMPLES` runs; each round changes the files again, so
the changed files are cache misses as in a real edit. Story 7.6a (NFR-1 amended 2026-12-14): `changed` and `staged`
with 20 files are also measured once with an empty cache (≤ 60 s; a warm one ≤ 5 s), and every measure records the
`cache.state` of each run's Envelope (`cacheStates`) beside the cache it was set up with (`cache`).
"""
from __future__ import annotations

import json
import subprocess
import tempfile
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from tests.ledger.cli import run_cli
from tests.ledger.fake_release import build_fake_consumer_zip

from .stats import MIN_P95_SAMPLES, machine, p95
from .synthetic import Shape, files, touch, write_files

# NFR-1 budgets in seconds (PRD §5; `[ASSUMPTION]` there: 60 s / 5 s from TR-21, 2 s / 10 s from docs/SPEC.md §11).
FULL_COLD_BUDGET = 60.0
CHANGED_100_P95_BUDGET = 10.0
NARROW_20_P95_BUDGET = 5.0
NARROW_20_COLD_BUDGET = 60.0  # Story 7.6a: a first run on an empty cache, the `full` budget (NFR-1 amended)
STATUS_P95_BUDGET = 2.0
CHANGED_MANY, CHANGED_FEW = 100, 20  # changed files of the two narrow budgets
CONFIG = {"sourceRoots": ["apps", "packages"], "adapters": ["css-html", "jsx"], "profiles": []}
VERIFY_TIMEOUT_SECONDS = 900  # one CLI call of the benchmark (a full run on a slow machine), not a budget


@dataclass
class Measure:
    name: str
    cache: str
    samples: list[float] = field(default_factory=list)
    statuses: list[str] = field(default_factory=list)
    states: list[str] = field(default_factory=list)  # Story 7.6a: Envelope `cache.state` of each run

    def report(self) -> dict[str, Any]:
        return {"name": self.name, "cache": self.cache, "runs": len(self.samples), "p95": p95(self.samples),
                "samples": [round(s, 3) for s in self.samples], "statuses": sorted(set(self.statuses)),
                "cacheStates": list(self.states)}


def _git(root: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)


def install(base: Path, shape: Shape, version: str, release_source: Path) -> tuple[Path, Path]:
    """A project installed from a fake consumer ZIP (Lock, Ownership manifest, Runtime) holding the synthetic files,
    committed in git; returns (project, artifact)."""
    artifact, digest = build_fake_consumer_zip(base / "dist", version, source=release_source)
    project = base / "bench"
    write_files(project, files(shape))
    init = run_cli("init", "--project", project, "--artifact", artifact, "--sha256", digest, "--apply", "--json")
    if init.returncode != 0:
        raise RuntimeError(init.stdout + init.stderr)
    cfg_file = project / "design.config.json"
    cfg = json.loads(cfg_file.read_text(encoding="utf-8"))
    cfg_file.write_text(json.dumps({**cfg, **CONFIG}, indent=2) + "\n", encoding="utf-8", newline="\n")
    _git(project, "init", "-q")
    _git(project, "add", "-A")
    _git(project, "-c", "user.email=bench@example.invalid", "-c", "user.name=bench", "commit", "-q", "-m", "bench")
    return project, artifact


def _timed(measure: Measure, call: Callable[[], subprocess.CompletedProcess[str]]) -> None:
    start = time.perf_counter()
    proc = call()
    measure.samples.append(time.perf_counter() - start)
    env = json.loads(proc.stdout) if proc.stdout.strip() else {}
    # verify: status/reasonCode; `uxui status` has no `status` key: its exit code
    measure.statuses.append(f"{env['status']}/{env.get('reasonCode')}" if "status" in env else f"exit {proc.returncode}")
    if "status" in env:
        measure.states.append((env.get("cache") or {}).get("state", "none"))  # Story 7.6a


def _verify(project: Path, artifact: Path, tmp: str, *scope: str) -> Callable[[], subprocess.CompletedProcess[str]]:
    return lambda: run_cli("verify", "--project", project, "--json", *scope, env={"TMPDIR": tmp},
                           trust_zips=(artifact,), timeout=VERIFY_TIMEOUT_SECONDS)


def _narrow(project: Path, artifact: Path, tmp: str | None, rels: list[str], scope: str, runs: int,
            count: int) -> Measure:
    """`count` names the measure (a tiny smoke project may hold fewer files than the budget's count); `tmp` None:
    Story 7.6a, each run on a new empty cache directory."""
    out = Measure(f"{scope}-{count}", "warm" if tmp is not None else "cold")
    if tmp is not None and scope == "staged":
        # Story 7.6a: a staged run keeps its own cache items (index blobs and blob ids, AD-13), so the cache of an
        # earlier run on the same tree means an earlier staged run (a pre-commit hook's previous commit): one untimed.
        _verify(project, artifact, tmp, "--scope", scope)()
    for round_no in range(runs):
        touch(project, rels, round_no)
        if scope == "staged":
            _git(project, "add", *rels)
        _timed(out, _verify(project, artifact, tmp or tempfile.mkdtemp(prefix="bench-cold-"), "--scope", scope))
    _git(project, "reset", "-q", "--hard")
    return out


def run_benchmark(project: Path, artifact: Path, runs: int = MIN_P95_SAMPLES) -> dict[str, Any]:
    cache_home = tempfile.mkdtemp(prefix="bench-cache-")
    cold = Measure("full", "cold")
    _timed(cold, _verify(project, artifact, cache_home, "--scope", "full"))
    warm = Measure("full", "warm")
    _timed(warm, _verify(project, artifact, cache_home, "--scope", "full"))
    ours = [r for r in files_in(project) if r.startswith(tuple(f"{root}/" for root in CONFIG["sourceRoots"]))]
    ui = sorted(r for r in ours if r.endswith((".tsx", ".css")))  # never a Runtime file (`PIN_MISMATCH`)
    ts = sorted(r for r in ours if r.endswith(".ts"))
    many = [*ui[:CHANGED_MANY // 2], *ts[:CHANGED_MANY // 2]]
    few = [*ui[:CHANGED_FEW // 2], *ts[:CHANGED_FEW // 2]]
    measures = [cold, warm, _narrow(project, artifact, cache_home, many, "changed", runs, CHANGED_MANY),
                _narrow(project, artifact, cache_home, few, "changed", runs, CHANGED_FEW),
                _narrow(project, artifact, cache_home, few, "staged", runs, CHANGED_FEW),
                _narrow(project, artifact, None, few, "changed", 1, CHANGED_FEW),  # Story 7.6a: empty cache
                _narrow(project, artifact, None, few, "staged", 1, CHANGED_FEW)]
    status = Measure("status", "n/a")
    for _ in range(runs):
        _timed(status, lambda: run_cli("status", "--project", project, "--json", trust_zips=(artifact,)))
    measures.append(status)
    return {"machine": machine(), "measures": [m.report() for m in measures]}


def files_in(project: Path) -> list[str]:
    out = subprocess.run(["git", "ls-files"], cwd=project, check=True, capture_output=True, text=True).stdout
    return out.splitlines()


def budgets_missed(result: dict[str, Any]) -> list[str]:
    """Names of the measures over their NFR-1 budget (empty: every budget met)."""
    budget = {("full", "cold"): FULL_COLD_BUDGET, (f"changed-{CHANGED_MANY}", "warm"): CHANGED_100_P95_BUDGET,
              (f"changed-{CHANGED_FEW}", "warm"): NARROW_20_P95_BUDGET,
              (f"staged-{CHANGED_FEW}", "warm"): NARROW_20_P95_BUDGET, ("status", "n/a"): STATUS_P95_BUDGET,
              (f"changed-{CHANGED_FEW}", "cold"): NARROW_20_COLD_BUDGET,
              (f"staged-{CHANGED_FEW}", "cold"): NARROW_20_COLD_BUDGET}
    return [f"{m['name']} ({m['cache']}): {m['p95']:.2f}s > {budget[(m['name'], m['cache'])]}s"
            for m in result["measures"] if (m["name"], m["cache"]) in budget
            and m["p95"] > budget[(m["name"], m["cache"])]]
