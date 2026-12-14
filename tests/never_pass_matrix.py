"""Story 7.5b: run one case with every flag value, every config key value and every Token bridge key value of
`tests/never_pass_tables.py`, and name each run that breaks the rule (never `PASS`; the error a combination must give).

`problems` returns `["<flag or key>: <what>"]`, empty when every run holds; `expect_kept(env)` is the case's own check
of a run that is neither refused nor `ERROR` (e.g. its gap is still there).
"""
from __future__ import annotations

import copy
from collections.abc import Callable
from typing import Any

import pytest

from tests.never_pass_repos import Case, read_doc, run_case, write_doc
from tests.never_pass_tables import (BRIDGE_VALUES, CONFIG_VALUES, FLAG_ARGS, LOOSER_VALUES, partial_scope,
                                     refused)
from tests.token_bridge_fixtures import BRIDGE_REL

PASS, ERROR = "PASS", "ERROR"
EACH = "{each}"
EXIT_ERROR = 2
Expect = Callable[[tuple[str, ...], dict[str, Any]], str | None]


def gap_codes(env: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {g["code"]: g for g in env.get("conformanceGaps") or []}


def _flag_problem(argv: tuple[str, ...], code: int, env: dict[str, Any], expect: Expect) -> str | None:
    if "--package" in argv:
        return None if env.get("mode") == "package" else f"mode {env.get('mode')!r}, not the package run"
    if env["status"] == PASS:
        return "PASS"
    if refused(argv):
        got = (code, env["status"], env.get("reasonCode"))
        return None if got == (EXIT_ERROR, ERROR, "INVALID_SCOPE") else f"{got}, not INVALID_SCOPE"
    if env["status"] == ERROR:
        return f"ERROR {env.get('reasonCode')} {env.get('error')}"
    gaps = gap_codes(env)
    if partial_scope(argv) and env["status"] != "FAIL":  # a changed file with an Issue: FAIL (Story 3.5)
        details = str(gaps.get("SCOPE_EXCLUDED", {}).get("detail", "")).split(",")
        return None if "partial-scope" in details else "no partial-scope gap"
    if "--config" in argv and "EXTERNAL_CONFIG" not in gaps:
        return "no EXTERNAL_CONFIG gap"
    return expect(argv, env)


def flag_problems(capsys: pytest.CaptureFixture[str], case: Case, expect: Expect) -> list[str]:
    out = []
    names = [s["name"] for s in read_doc(case.config).get("scopes", [])]
    for flag, runs in FLAG_ARGS.items():
        for argv in (tuple(a.replace(EACH, n) for a in r) for r in runs for n in (names if EACH in r else [EACH])):
            code, env = run_case(capsys, case, argv)
            found = _flag_problem(argv, code, env, expect)
            if found:
                out.append(f"{flag} {' '.join(argv)}: {found}")
    return out


def key_problems(capsys: pytest.CaptureFixture[str], case: Case, expect: Expect) -> list[str]:
    """Every config key value, every looser value (`CONFIG_INVALID`) and every Token bridge key value, one at a time."""
    out: list[str] = []
    base = read_doc(case.config)
    for key, mutations in CONFIG_VALUES.items():
        for mutate in mutations:
            write_doc(case.config, mutate(copy.deepcopy(base)))
            code, env = run_case(capsys, case)
            if env["status"] == PASS:
                out.append(f"config {key}: PASS")
            elif env["status"] != ERROR and (found := expect((), env)):
                out.append(f"config {key}: {found}")
    for key, mutate in LOOSER_VALUES.items():
        write_doc(case.config, mutate(copy.deepcopy(base)))
        code, env = run_case(capsys, case)
        if (code, env["status"], env.get("reasonCode")) != (EXIT_ERROR, ERROR, "CONFIG_INVALID"):
            out.append(f"config {key} looser: {env['status']} {env.get('reasonCode')}")
    write_doc(case.config, base)
    bridge = case.repo / BRIDGE_REL
    saved = read_doc(bridge)
    for key, mutations in BRIDGE_VALUES.items():
        for mutate in mutations:
            write_doc(bridge, mutate(copy.deepcopy(saved)))
            if run_case(capsys, case)[1]["status"] == PASS:
                out.append(f"token bridge {key}: PASS")
    write_doc(bridge, saved)
    return out
