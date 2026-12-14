"""Run the browser suite and the negative regression suite the way CI does (Story 1.4, FR-38, AD-25).

Standard library only. Every tool runs as `python <root>/tools/<script>` with cwd `<root>` and
`uxui_cli` taken from `<root>`, so a scratch copy of the Framework tests its own code.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CATALOG_REL = "tools/regression-cases.json"
SUITE_SCRIPTS = {"browser": "tools/browser_smoke.py", "negative": "tools/mutation_tests.py"}
SUITE_REPORTS = {"browser": "browser-results.json", "negative": "mutation-results.json"}
# A Chromium path that cannot exist: Playwright fails to launch, as on a machine without Chromium.
MISSING_CHROMIUM = "/nonexistent/uxui-test/chromium"
# Upper bound for one tool run (the negative suite runs ~20 consumer verifies as subprocesses).
TOOL_TIMEOUT_SEC = 600


@dataclass(frozen=True)
class SuiteRun:
    returncode: int
    report: dict
    output: str


def _env(root: Path, extra: dict[str, str] | None) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
    env.pop("CHROMIUM_PATH", None)
    env["PYTHONPATH"] = os.pathsep.join(x for x in (str(root), os.environ.get("PYTHONPATH", "")) if x)
    env.update(extra or {})
    return env


def run_tool(root: Path, script_rel: str, *args: str, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, str(root / script_rel), *args], cwd=str(root), capture_output=True,
                          encoding="utf-8", errors="replace", timeout=TOOL_TIMEOUT_SEC, env=_env(root, env), shell=False)


def build_fixtures(root: Path, dest: Path) -> tuple[Path, Path]:
    """Consumer distribution of `root` and the two staged consumer fixtures, as `tools/run_suite.py` builds them."""
    r = run_tool(root, "tools/release.py", "--out", str(dest / "dist"))
    assert r.returncode == 0, r.stdout + r.stderr
    dist = dest / "dist" / "consumer"
    r = run_tool(root, "tools/stage_consumers.py", "--dist", str(dist), "--out", str(dest / "fixtures"))
    assert r.returncode == 0, r.stdout + r.stderr
    return dist, dest / "fixtures"


def run_suite(root: Path, suite: str, dist: Path, fixtures: Path, out: Path,
              env: dict[str, str] | None = None) -> SuiteRun:
    args = ["--fixtures", str(fixtures), "--out", str(out)]
    if suite == "negative":
        args += ["--dist", str(dist)]
    r = run_tool(root, SUITE_SCRIPTS[suite], *args, env=env)
    report_path = out / SUITE_REPORTS[suite]
    assert report_path.is_file(), r.stdout + r.stderr
    return SuiteRun(r.returncode, json.loads(report_path.read_text(encoding="utf-8")), r.stdout + r.stderr)


def suite_cases(report: dict) -> list[dict]:
    """Case rows of a suite report: browser `checks`, negative `families[].cases`."""
    if "checks" in report:
        return report["checks"]
    return [c for f in report["families"] for c in f["cases"]]


def load_catalog(root: Path = ROOT) -> dict:
    return json.loads((root / CATALOG_REL).read_text(encoding="utf-8"))
