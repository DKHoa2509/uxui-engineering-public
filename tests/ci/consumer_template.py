"""Run the steps of the Consumer CI template like GitHub Actions does, with `gh` and `pip` stubbed (Story 1.9b).

Each `run:` step runs in `bash --noprofile --norc -eo pipefail` (the Actions default for `shell: bash`) with
the job `env`, the step `env`, `RUNNER_TEMP` and `GITHUB_ENV`; lines a step appends to `GITHUB_ENV` reach
the later steps. The first step that exits non-zero stops the job, as on a runner. `gh` is a stub that
"downloads" one given file; `python [-I|-P] -m pip ...` is logged and does nothing; every other `python` call runs
the real interpreter. Nothing touches the network.
"""
from __future__ import annotations

import os
import shlex
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

# One template step: a few shell builtins plus one interpreter start for the hash.
STEP_TIMEOUT_SEC = 60
PIP_LOG, GH_LOG = "pip.log", "gh.log"
# Name of the step the simulation stops after (the verify step needs a real Consumer repo).
INSTALL_STEP = "Install the checked wheel"
# Value given to a `${{ github.token }}` expression of a step env (the stub `gh` ignores it).
FAKE_TOKEN = "stub-read-only-token"

GH_STUB = """#!/usr/bin/env bash
printf '%s\\n' "$*" >> "$STUB_LOG_DIR/gh.log"
dir=""
while [ "$#" -gt 0 ]; do
  if [ "$1" = "--dir" ]; then dir="$2"; shift; fi
  shift
done
[ -n "$FAKE_ASSET" ] || { echo "no asset matches" >&2; exit 1; }
mkdir -p "$dir"
cp "$FAKE_ASSET" "$dir/$FAKE_ASSET_NAME"
"""

PYTHON_STUB = """#!/usr/bin/env bash
flags=""
while [ "$1" = "-I" ] || [ "$1" = "-P" ]; do flags="$flags$1 "; shift; done
if [ "$1" = "-m" ] && [ "$2" = "pip" ]; then
  set -- $flags"$@"
  printf '%s\\n' "$*" >> "$STUB_LOG_DIR/pip.log"
  exit 0
fi
exec {real} "$@"
"""


@dataclass
class TemplateRun:
    steps_run: list[str] = field(default_factory=list)
    failed_step: str | None = None
    exit_code: int = 0
    stderr: str = ""
    pip_calls: list[str] = field(default_factory=list)
    gh_calls: list[str] = field(default_factory=list)
    github_env: dict[str, str] = field(default_factory=dict)


def _stub_bin(base: Path) -> Path:
    bindir = base / "bin"
    bindir.mkdir(parents=True)
    for name, text in (("gh", GH_STUB), ("python", PYTHON_STUB.format(real=shlex.quote(sys.executable)))):
        path = bindir / name
        path.write_text(text, encoding="utf-8", newline="\n")
        path.chmod(0o755)
    return bindir


def _read_lines(path: Path) -> list[str]:
    return path.read_text(encoding="utf-8").splitlines() if path.is_file() else []


def _step_env(step: dict[str, Any]) -> dict[str, str]:
    return {k: FAKE_TOKEN if "github.token" in str(v) else str(v) for k, v in (step.get("env") or {}).items()}


def run_template(wf: dict[str, Any], base: Path, *, env: dict[str, str], asset: Path | None, asset_name: str = "",
                 stop_after: str = INSTALL_STEP) -> TemplateRun:
    """Run the `run:` steps of the template's only job up to `stop_after`; `env` overrides the job env."""
    job = next(iter(wf["jobs"].values()))
    bindir, logs, runner_temp = _stub_bin(base), base / "logs", base / "runner-temp"
    logs.mkdir()
    runner_temp.mkdir()
    github_env = base / "github-env"
    github_env.touch()
    exported: dict[str, str] = {}
    result = TemplateRun()
    for index, step in enumerate(job["steps"]):
        if "run" not in step:
            continue
        name = step.get("name", f"step {index}")
        script = base / f"step-{index}.sh"
        script.write_text(step["run"], encoding="utf-8", newline="\n")
        step_env = {
            "PATH": f"{bindir}{os.pathsep}{os.environ.get('PATH', '')}",
            "HOME": str(base),
            **{k: str(v) for k, v in (job.get("env") or {}).items()},
            **env,
            **exported,
            **_step_env(step),
            "RUNNER_TEMP": str(runner_temp),
            "GITHUB_ENV": str(github_env),
            "STUB_LOG_DIR": str(logs),
            "FAKE_ASSET": str(asset) if asset is not None else "",
            "FAKE_ASSET_NAME": asset_name,
        }
        proc = subprocess.run([shutil.which("bash") or "bash", "--noprofile", "--norc", "-eo", "pipefail", str(script)],
                              cwd=str(base), env=step_env, capture_output=True, encoding="utf-8", errors="replace",
                              timeout=STEP_TIMEOUT_SEC, shell=False)
        result.steps_run.append(name)
        exported.update(line.split("=", 1) for line in _read_lines(github_env) if "=" in line)
        if proc.returncode != 0:
            result.failed_step, result.exit_code, result.stderr = name, proc.returncode, proc.stderr
            break
        if name == stop_after:
            break
    result.pip_calls, result.gh_calls, result.github_env = _read_lines(logs / PIP_LOG), _read_lines(logs / GH_LOG), exported
    return result
