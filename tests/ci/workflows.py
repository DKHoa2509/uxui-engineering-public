"""Read the CI and release workflow files and report hardening gaps (Story 1.9a; FR-20, AD-18; audit TP-10, TP-11, MV-13).

Every check returns a list of error strings; an empty list means the file meets the rule. The checks
take text or parsed YAML so tests can also feed them a broken sample and see them fail.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Iterator

import yaml

ROOT = Path(__file__).resolve().parents[2]
WORKFLOW_DIR = ROOT / ".github/workflows"
TEMPLATE_DIR = ROOT / "templates/ci"
DEPENDABOT = ROOT / ".github/dependabot.yml"
RELEASE_WORKFLOW = WORKFLOW_DIR / "release.yml"
CHECKOUT_ACTION = "actions/checkout"

# `uses: owner/repo[/path]@<40 hex commit SHA> # vX.Y.Z` (the tag the SHA was taken from).
USES_RE = re.compile(r"^\s*(?:-\s+)?uses:\s*(?P<ref>\S+)(?P<rest>.*)$")
PINNED_RE = re.compile(r"^(?P<action>[\w.-]+/[\w./-]+)@(?P<sha>[0-9a-f]{40})$")
TAG_COMMENT_RE = re.compile(r"^\s+#\s*(?P<tag>v\d+\.\d+\.\d+)\s*$")
# Values a run: script must take from env, never from `${{ }}` (script injection, TP-11, Epic 1 review L7):
# workflow inputs, any `github.event.*` field (PR title/body/head ref, issue text ...), `github.head_ref`,
# and step/job outputs (they can carry any of those). `github.event_name` is not `github.event.`.
UNTRUSTED_EXPR_RE = re.compile(
    r"\$\{\{[^}]*(?:\binputs\.|\bgithub\.event\.|\bgithub\.head_ref\b|\b(?:steps|needs)\.[\w-]+\.outputs\b)",
    re.IGNORECASE,
)


def workflow_files() -> list[Path]:
    """Every workflow of this repo and every Consumer CI template, sorted."""
    return sorted(WORKFLOW_DIR.glob("*.yml")) + sorted(TEMPLATE_DIR.glob("*.yml"))


def load_workflow(path: Path) -> dict[str, Any]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def tag_tuple(tag: str) -> tuple[int, ...]:
    return tuple(int(x) for x in tag.lstrip("v").split("."))


def uses_pins(text: str, label: str) -> tuple[list[tuple[str, str, str]], list[str]]:
    """(action, sha, tag) of every `uses:` line, and one error per line that is not SHA-pinned with a tag comment."""
    pins: list[tuple[str, str, str]] = []
    errors: list[str] = []
    for number, line in enumerate(text.splitlines(), start=1):
        m = USES_RE.match(line)
        if not m:
            continue
        pinned, comment = PINNED_RE.match(m.group("ref")), TAG_COMMENT_RE.match(m.group("rest"))
        if not pinned or not comment:
            errors.append(f"{label}:{number}: `{line.strip()}` is not pinned to a 40-char commit SHA with a `# vX.Y.Z` comment")
            continue
        pins.append((pinned.group("action"), pinned.group("sha"), comment.group("tag")))
    return pins, errors


def _steps(job: dict[str, Any]) -> Iterator[dict[str, Any]]:
    yield from job.get("steps") or []


def hardening_errors(wf: dict[str, Any], label: str) -> list[str]:
    """Workflow `concurrency` group, `timeout-minutes` on every job, `persist-credentials: false` on every checkout."""
    errors: list[str] = []
    group = (wf.get("concurrency") or {}).get("group") if isinstance(wf.get("concurrency"), dict) else wf.get("concurrency")
    if not group:
        errors.append(f"{label}: workflow has no concurrency group")
    for name, job in (wf.get("jobs") or {}).items():
        if not job.get("timeout-minutes"):
            errors.append(f"{label}: job {name} has no timeout-minutes")
        for step in _steps(job):
            if str(step.get("uses", "")).split("@", 1)[0] == CHECKOUT_ACTION:
                if (step.get("with") or {}).get("persist-credentials") is not False:
                    errors.append(f"{label}: job {name} checks out without persist-credentials: false")
    return errors


def run_input_expressions(wf: dict[str, Any], label: str) -> list[str]:
    """Every `run:` script that interpolates an untrusted value (`UNTRUSTED_EXPR_RE`) with `${{ }}` (TP-11)."""
    errors: list[str] = []
    for name, job in (wf.get("jobs") or {}).items():
        for index, step in enumerate(_steps(job)):
            if UNTRUSTED_EXPR_RE.search(str(step.get("run", ""))):
                errors.append(f"{label}: job {name} step {index} puts an untrusted expression into run:")
    return errors


def needs_of(job: dict[str, Any]) -> list[str]:
    needs = job.get("needs") or []
    return [needs] if isinstance(needs, str) else list(needs)


def upstream_jobs(jobs: dict[str, Any], name: str) -> set[str]:
    """Every job `name` waits for, directly or through other jobs."""
    seen: set[str] = set()
    todo = needs_of(jobs[name])
    while todo:
        cur = todo.pop()
        if cur not in seen:
            seen.add(cur)
            todo.extend(needs_of(jobs[cur]))
    return seen


def run_text(job: dict[str, Any]) -> str:
    """All `run:` scripts of a job, in step order."""
    return "\n".join(str(step.get("run", "")) for step in _steps(job))
