"""audit-regression-proof runner (Story 1.1, AD-19): closed `baseline-cli` tests must fail on alpha.1.

Run from the directory that holds the copied PR `tests/` (never from the PR checkout):
  python -m tests.ledger.proof --python <baseline venv python> --baseline-root <worktree>
                               --tests-dir <copy>/tests --out <dir>
Standard library only. Exit 0 = proven (or 0 entries to prove), 1 = not proven.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

from .constants import (
    BASELINE_COMMIT,
    CLI_TIMEOUT_SEC,
    ENV_CALL_LOG,
    ENV_FRAMEWORK_ROOT,
    ENV_OUTCOMES,
    GIT_TIMEOUT_SEC,
    OUTCOME_FAILED_ASSERTION,
    OUTCOME_PASSED,
    PROOF_BASELINE,
    PROOF_RUN_TIMEOUT_SEC,
    finding_marker,
)
from .cli import PACKAGE_DIR_NAME, package_tree_digest
from .store import entries, read_ledger

FAKE_RELEASE_SELFTEST = "tests/test_ledger_fake_release.py::test_fake_release_init_apply_exits_zero"
LEDGER_FILE = "audit-regression-ledger.json"


def _under(path: str | None, root: Path) -> bool:
    return bool(path) and Path(str(path)).resolve().is_relative_to(root.resolve())


def _clean_env(extra: dict[str, str]) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "PYTHONHOME")}
    env.update(extra)
    return env


def check_baseline(python: str, baseline_root: Path, ledger: dict[str, Any]) -> list[str]:
    """Right commit, and the baseline interpreter imports uxui_cli from the baseline worktree."""
    errors: list[str] = []
    if ledger.get("baselineCommit") != BASELINE_COMMIT:
        errors.append(f"ledger baselineCommit {ledger.get('baselineCommit')!r} != {BASELINE_COMMIT}")
    head = subprocess.run(["git", "-C", str(baseline_root), "rev-parse", "HEAD"], capture_output=True, encoding="utf-8", timeout=GIT_TIMEOUT_SEC)
    if head.returncode != 0 or head.stdout.strip() != BASELINE_COMMIT:
        errors.append(f"baseline worktree HEAD is {head.stdout.strip() or head.stderr.strip()!r}, expected {BASELINE_COMMIT}")
    with tempfile.TemporaryDirectory(prefix="uxui-proof-probe-") as neutral:
        probe = subprocess.run(
            [python, "-c", "import uxui_cli.main as m, os; print(os.path.abspath(m.__file__))"],
            cwd=neutral, env=_clean_env({}), capture_output=True, encoding="utf-8", timeout=CLI_TIMEOUT_SEC,
        )
    if probe.returncode != 0 or not _under(probe.stdout.strip(), baseline_root):
        errors.append(f"baseline interpreter imports uxui_cli.main from {probe.stdout.strip() or probe.stderr.strip()!r}")
    return errors


def run_nodes(python: str, baseline_root: Path, tests_dir: Path, out: Path, label: str, nodes: list[str]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Run node ids with the baseline pytest; return (plugin payload, call log records)."""
    call_log, outcomes = out / f"{label}-calls.jsonl", out / f"{label}-outcomes.json"
    for stale in (call_log, outcomes):
        stale.unlink(missing_ok=True)
    env = _clean_env({ENV_FRAMEWORK_ROOT: str(baseline_root), ENV_CALL_LOG: str(call_log), ENV_OUTCOMES: str(outcomes)})
    proc = subprocess.run(
        [python, "-m", "pytest", "-p", "no:cacheprovider", "-p", "tests.ledger.outcome_plugin", "-rA",
         f"--junitxml={out / f'{label}-junit.xml'}", *nodes],
        cwd=str(tests_dir.parent), env=env, capture_output=True, encoding="utf-8", timeout=PROOF_RUN_TIMEOUT_SEC,
    )
    (out / f"{label}-pytest.log").write_text(proc.stdout + "\n" + proc.stderr, encoding="utf-8")
    payload = json.loads(outcomes.read_text(encoding="utf-8")) if outcomes.is_file() else {"outcomes": {}}
    calls = [json.loads(x) for x in call_log.read_text(encoding="utf-8").splitlines() if x.strip()] if call_log.is_file() else []
    return payload, calls


def _baseline_module(call: dict[str, Any], baseline_root: Path, baseline_digest: str) -> bool:
    """The CLI ran baseline code: from the worktree, or from an `install_copy` with identical `.py` bytes."""
    return _under(call.get("module"), baseline_root) or call.get("moduleTreeDigest") == baseline_digest


def judge(
    nodes: list[str], payload: dict[str, Any], calls: list[dict[str, Any]], baseline_root: Path, expected: str,
    *, findings: dict[str, list[str]],
) -> list[str]:
    """Errors unless every node has `expected` outcome and every CLI call is clean and from the baseline.

    `findings`: node -> IDs of the entries listing it. A `failed-assertion` counts only when the failure
    message carries `finding_marker(ID)` of each of them: the finding's own assertion failed, not setup.
    """
    errors: list[str] = []
    baseline_digest = package_tree_digest(baseline_root / PACKAGE_DIR_NAME)
    outcomes = payload.get("outcomes") or {}
    messages = payload.get("messages") or {}
    for node in nodes:
        got = outcomes.get(node, "not collected")
        if got != expected:
            errors.append(f"{node}: outcome {got!r}, expected {expected!r}")
        elif expected == OUTCOME_FAILED_ASSERTION:
            missing = [i for i in findings.get(node, []) if finding_marker(i) not in messages.get(node, "")]
            if missing or not findings.get(node):
                errors.append(f"{node}: failed assertion is not the finding's own (message lacks {missing or 'a finding ID'})")
        if expected == OUTCOME_FAILED_ASSERTION and not any(c.get("test") == node for c in calls):
            errors.append(f"{node}: made no CLI call through the helper")
    if payload.get("uxuiCliModule") and not _under(payload["uxuiCliModule"], baseline_root):
        errors.append(f"pytest process imported uxui_cli from {payload['uxuiCliModule']} (outside baseline worktree)")
    for call in calls:
        if call.get("usageRejected"):
            errors.append(f"{call.get('test')}: argparse rejected `uxui {' '.join(call.get('args', []))}` (flag missing in alpha.1)")
        if not _baseline_module(call, baseline_root, baseline_digest):
            errors.append(f"{call.get('test')}: CLI module {call.get('module')!r} is outside the baseline worktree")
    return errors


def baseline_findings(ledger: dict[str, Any]) -> dict[str, list[str]]:
    """Node id -> IDs of the closed `baseline-cli` entries whose `tests` list it."""
    found: dict[str, list[str]] = {}
    for entry_id, e in sorted(entries(ledger).items()):
        if e.get("status") == "closed" and e.get("proof") == PROOF_BASELINE:
            for t in e.get("tests") or []:
                found.setdefault(t, []).append(entry_id)
    return found



def _parse(argv: list[str] | None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(prog="python -m tests.ledger.proof")
    ap.add_argument("--python", required=True)
    ap.add_argument("--baseline-root", type=Path, required=True)
    ap.add_argument("--tests-dir", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    return ap.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse(argv)
    root, tests_dir = args.baseline_root.resolve(), args.tests_dir.resolve()
    args.out.mkdir(parents=True, exist_ok=True)
    if tests_dir.name != "tests":
        print(f"FAIL: --tests-dir must be a directory named 'tests' (node ids start with tests/), got {tests_dir}")
        return 1
    ledger = read_ledger(tests_dir / LEDGER_FILE)
    errors = check_baseline(args.python, root, ledger)
    if errors:
        print("\n".join(f"FAIL: {e}" for e in errors))
        return 1
    payload, calls = run_nodes(args.python, root, tests_dir, args.out, "selftest", [FAKE_RELEASE_SELFTEST])
    errors = judge([FAKE_RELEASE_SELFTEST], payload, calls, root, OUTCOME_PASSED, findings={})
    print(f"fake_release self-test on {BASELINE_COMMIT[:7]}: {'OK' if not errors else 'FAILED'} ({len(calls)} CLI calls)")
    if errors:
        print("\n".join(f"FAIL: {e}" for e in errors))
        return 1
    findings = baseline_findings(ledger)
    nodes = sorted(findings)
    if not nodes:
        # Still write the evidence file: the release gate reads it and must judge "no baseline-cli entries".
        (args.out / "baseline-evidence.json").write_text(json.dumps({"baseline": {}}, indent=2) + "\n", encoding="utf-8")
        print("0 mục baseline-cli cần chứng minh")
        return 0
    payload, calls = run_nodes(args.python, root, tests_dir, args.out, "proof", nodes)
    errors = judge(nodes, payload, calls, root, OUTCOME_FAILED_ASSERTION, findings=findings)
    (args.out / "baseline-evidence.json").write_text(
        json.dumps({"baseline": payload.get("outcomes") or {}}, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    for node in nodes:
        print(f"{node}: {(payload.get('outcomes') or {}).get(node, 'not collected')}")
    print(f"{len(nodes)} baseline-cli tests, {len(calls)} CLI calls: {'PROVEN' if not errors else 'NOT PROVEN'}")
    if errors:
        print("\n".join(f"FAIL: {e}" for e in errors))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
