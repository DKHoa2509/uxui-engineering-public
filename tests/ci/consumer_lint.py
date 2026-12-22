"""Story 3.2 AC 5 (FR-10, FR-20; audit TP-13, TP-10): lint of the Consumer CI template's steps.

`consumer_template_errors(text)` lists every gap (empty = the template meets the rule):
- the CLI comes from the wheel checked by SHA-256 (Story 1.9b): a step compares the wheel's SHA-256 with
  `UXUI_WHEEL_SHA256`, then a later step runs `pip install`, then a later step runs `uxui verify --json`;
- no step runs, `pip install -r`s or imports a path under `vendor/rulebook/` (the Runtime copy of the
  checked repository is data, never code: audit MV-01);
- review H-7 (AD-2): no step can import code of the checked repository in place of the installed code: every
  `python` call is isolated (`-I` or `-P`: no current directory on sys.path) or runs with a working directory under
  `runner.temp`, and every bare `pip` or `uxui` call runs with a working directory under `runner.temp`;
- TP-13: every `pip install` installs only a file under `$RUNNER_TEMP` (the downloaded, checked wheel), never the
  checked-out work tree (`.`, `-e`, a path of the pull request's head): the trust root (verifier code and its
  Trust catalog, Story 3.3) comes from the pinned wheel, never from the repository being verified;
- TP-12: `pip install` resolves nothing by itself: either a requirements file under `$RUNNER_TEMP` with
  `--require-hashes --only-binary :all:`, or the wheel with `--no-deps --no-index`;
- every `uses:` line is pinned to a 40-char SHA with a tag comment, every checkout has
  `persist-credentials: false` and every job has `timeout-minutes` (Story 1.9a checks).
"""
from __future__ import annotations

import re
from typing import Any

import yaml

from .workflows import hardening_errors, uses_pins

RUNTIME_DIR = "vendor/rulebook"
HASH_PIN_VAR = "UXUI_WHEEL_SHA256"
VERIFY_RE = re.compile(r"(?<![\w/.-])uxui\s+verify\b[^\n]*--json")
PIP_INSTALL_RE = re.compile(r"pip\s+install\b")
# Review H-7: a command at command position (line start, after `;`, `&`, `|`, `(` or `$(`). `python` with its leading
# options; a bare `pip`/`uxui` console script.
_CMD_START = r"(?:^|[;&|(]|\$\()\s*"
PYTHON_CALL_RE = re.compile(_CMD_START + r"python3?(?:\.\d+)?((?:\s+-[A-Za-z]+)*)(?![\w.-])", re.MULTILINE)
BARE_TOOL_RE = re.compile(_CMD_START + r"(pip3?|uxui)(?![\w.-])", re.MULTILINE)
# Python options that keep the current directory off sys.path (`-I` isolated, `-P` safe path).
ISOLATING_FLAGS = frozenset("IP")
# Working directories outside the checkout: the runner's temp directory.
NEUTRAL_DIR_MARK = "runner.temp"
# A command that computes a SHA-256 (the pin variable name alone is not a check).
SHA256_RE = re.compile(r"hashlib\.sha256|sha256sum|shasum\s+-a\s*256")
# TP-13: what `pip install` may install: the wheel the job downloaded into the runner's temp directory.
PIP_INSTALL_ARGS_RE = re.compile(r"pip\s+install\b([^\n]*)")
# TP-12: the only two forms, as the options before the one file argument.
LOCKED_INSTALL_OPTIONS = (["--require-hashes", "--only-binary", ":all:", "-r"], ["--no-deps", "--no-index"])
WHEEL_DIR_PREFIXES = ('"$RUNNER_TEMP/', "$RUNNER_TEMP/", '"${RUNNER_TEMP}/', "${RUNNER_TEMP}/")


def _step_text(step: dict[str, Any]) -> str:
    """Everything a step executes or passes on: `run`, `with` and `env` values."""
    return "\n".join(str(step.get(key) or "") for key in ("run", "with", "env"))


def _neutral_dir(job: dict[str, Any], step: dict[str, Any]) -> bool:
    default = ((job.get("defaults") or {}).get("run") or {}).get("working-directory")
    return NEUTRAL_DIR_MARK in str(step.get("working-directory") or default or "")


def checkout_code_errors(job: dict[str, Any], step: dict[str, Any], where: str) -> list[str]:
    """Review H-7 (AD-2): calls of a step that could import a file of the checked repository."""
    if _neutral_dir(job, step):
        return []
    run = str(step.get("run") or "")
    errors = [f"{where} runs python without -I/-P from the checkout" for m in PYTHON_CALL_RE.finditer(run)
              if not ISOLATING_FLAGS & set("".join(f.lstrip("-") for f in m.group(1).split()))]
    errors += [f"{where} runs {m.group(1)} from the checkout (set working-directory under {NEUTRAL_DIR_MARK})"
               for m in BARE_TOOL_RE.finditer(run)]
    return errors


def _split_install_args(args: str) -> tuple[list[str], list[str]]:
    """(options, files) of one `pip install` line; `:all:` is the value of `--only-binary`."""
    words = args.split()
    options = [w for w in words if w.startswith("-") or w == ":all:"]
    return options, [w for w in words if w not in options]


def _first(steps: list[dict[str, Any]], match: Any) -> int | None:
    return next((i for i, s in enumerate(steps) if match(s)), None)


def consumer_template_errors(text: str, label: str = "templates/ci/uxui-verify.yml") -> list[str]:
    wf = yaml.safe_load(text)
    errors = list(uses_pins(text, label)[1]) + hardening_errors(wf, label)
    for name, job in (wf.get("jobs") or {}).items():
        steps = list(job.get("steps") or [])
        for index, step in enumerate(steps):
            body = _step_text(step)
            if RUNTIME_DIR in body:
                errors.append(f"{label}: job {name} step {index} runs, installs or imports a path under {RUNTIME_DIR}/")
            for args in PIP_INSTALL_ARGS_RE.findall(str(step.get("run") or "")):
                options, files = _split_install_args(args)
                if not files or any(not a.startswith(WHEEL_DIR_PREFIXES) for a in files):
                    errors.append(f"{label}: job {name} step {index} pip installs something other than the checked "
                                  "wheel under $RUNNER_TEMP (TP-13: never the repository being verified)")
                if options not in LOCKED_INSTALL_OPTIONS or len(files) != 1:
                    errors.append(f"{label}: job {name} step {index} pip install is not hash-locked (TP-12: "
                                  "--require-hashes --only-binary :all: -r <file>, or --no-deps --no-index <wheel>)")
            errors += checkout_code_errors(job, step, f"{label}: job {name} step {index}")
        check = _first(steps, lambda s: HASH_PIN_VAR in str(s.get("run", "")) and SHA256_RE.search(str(s.get("run", ""))))
        install = _first(steps, lambda s: PIP_INSTALL_RE.search(str(s.get("run", ""))))
        verify = _first(steps, lambda s: VERIFY_RE.search(str(s.get("run", ""))))
        if check is None:
            errors.append(f"{label}: job {name} has no step checking the wheel SHA-256 against {HASH_PIN_VAR}")
        if install is None or (check is not None and install < check):
            errors.append(f"{label}: job {name} does not pip install the wheel after its SHA-256 check")
        if verify is None or (install is not None and verify < install):
            errors.append(f"{label}: job {name} does not run `uxui verify --json` after installing the wheel")
    return errors
