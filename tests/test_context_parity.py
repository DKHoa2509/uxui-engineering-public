"""Story 4.1a AC 3: `status`, `doctor`, `context` (and `rules`) Envelopes unchanged by the move into `context`.

The pre-story side is a clone of this repository at `PRE_STORY_COMMIT` (parent of Story 4.1a) with its own
`_data` payload; the post side is this checkout. Both run through `tests.ledger.cli.run_cli` on the same copy
of each Reference consumer (`consumers/*`), once as shipped and once after `init --apply`. Normalized: only
`runId`, `timestamp` and the absolute paths of the two code roots and the run directory. Story 2.12 changed one
value on purpose: `installedVersion` without a Lock (pre side: the config's `rulebookVersion`; now null).
Story 4.4 added `runtimeTrust` to the `context` and `rules` results (AD-4): the check asserts its value (the CLI's
own payload: `cli-bundled` without a Lock, `local-dev` after `init`, `catalog` on a release commit) and takes it off
before comparing. R1 release prep (`4.0.0-alpha.2`): each side prints its own VERSION, so both compare every
Framework version they may print as one token (`tests.story_parity.mask_versions`). Story 5.1 (AD-9, AD-25): `context`
reads the config as converted in memory, so the pre side's gap on the ignored alpha.1 `rulebookVersion` of a schema 1
config (`ALPHA1_PIN_GAP`) is gone on purpose; the Reference consumer configs load without error. Story 5.2 (FR-24,
MV-11): `detectedStack` loses the 500-file cap fields and gains workspace fields, `context` and `doctor` gain
`appScopeProfiles` (`tests.story_parity.stack_view` asserts and sets them aside).
Story 9.1 (FR-26) changed the Rules a `--task` selects on purpose: the post side's selection is checked against `rules.match_task_hint`, then the
selection fields are masked on both sides (`tests.story_parity.mask_context_env`). Story 9.4 (FR-27) made the Rule
entries of `context` a summary by default: the post side runs `context` with `--full` (alpha.1 entries) and drops the
added `ruleDetail` field after checking it. Story 5.5 (FR-54): `policyPrecedence` has 3 tiers and the Rules list the
mandatory floor first; `projectRules` / `mandatoryFloorRuleCount` are added (`tests.story_parity.precedence_view`).
Story 5.8 (FR-24): `doctor` adds `ADAPTER_UNUSABLE` / `HOST_NOT_AVAILABLE` findings (Host CLIs on PATH depend on the
machine); `tests.story_parity.doctor_view` asserts and sets them aside, with the status and exit they changed.

A later story that changes one of these Envelopes on purpose moves `PRE_STORY_COMMIT` forward or retires
this test in its own change (same rule as `tests/lifecycle_parity`).
Story 8.6 added `cliResolution` to `doctor` (FR-28): both sides run with `UXUI_BIN` naming a CLI outside the project
(so no `CLI_NOT_RESOLVABLE` finding); the check asserts this checkout resolved it and takes the field off.
Story 7.1b (FR-51) changed the `FND-001` text on purpose: `tests.story_parity.story_7_1b_view` on both sides.

Covers FR-14; AD-1, AD-23.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

import pytest

from tests.generated.workspace import is_git_checkout
from tests.frameworkdata.trust import own_payload_trust
from tests.ledger.cli import run_cli
from tests.story_parity.frontend_architecture import previous_context, previous_total
from tests.story_parity.story_7_1b_view import story_7_1b_view
from tests.story_parity import (CODE_TOKEN, code_root_at, code_version, doctor_exit, doctor_view, mask_context_env,
                                mask_versions, precedence_view, stack_view)
from uxui_cli.kernel import VERSION

ROOT = Path(__file__).resolve().parents[1]
# Last commit with the flat `uxui_cli/context.py` on `feat/r1`: the merge of Epic 3 (first parent of the Epic 4
# merge). Story 4.1a was written on `a7517e5`; Stories 2.6c, 2.7, 3.1 and 3.2 later changed these Envelopes on
# purpose (`environment.os`, verify, Journal), so the pre side moved forward to the commit holding all of them.
PRE_STORY_COMMIT = "773800e7a7af466addb39f5cc2faa281128ffeb0"
CONSUMERS_DIR = ROOT / "consumers"
REFERENCE_CONSUMERS = sorted(p.name for p in CONSUMERS_DIR.iterdir() if (p / "design.config.json").is_file())
# Only these differ between two runs of the same code (AC 3).
VOLATILE_KEYS = frozenset({"runId", "timestamp"})
PLACEHOLDER = "<volatile>"
RUN_TOKEN = "<RUN>"  # absolute path of the run directory
COMMANDS: tuple[tuple[str, ...], ...] = (
    ("status", "--project", "{p}", "--json"),
    ("doctor", "--project", "{p}", "--json"),
    ("context", "--project", "{p}", "--json"),
    ("context", "--project", "{p}", "--task", "accessibility form", "--json"),
    ("rules", "--project", "{p}", "--level", "MUST", "--task", "tokens", "--json"),
    ("rules", "--project", "{p}", "--id", "a11y-001", "--json"),
)
# Story 2.12 (AD-9): `--agents` on a repo with a config is CONFIG_IS_SOURCE; the config's Hosts (defaults) are used.
INIT_APPLY = ("init", "--project", "{p}", "--apply", "--json")
# Story 2.12 (AD-9): without a Lock, `installedVersion` no longer falls back to the config's alpha.1
# `rulebookVersion`; the pre side's value is checked, then compared as null.
INSTALLED_VERSION_KEY = "installedVersion"
RUNTIME_TRUST_KEY = "runtimeTrust"  # Story 4.4: added to `context` and `rules`
RUNTIME_TRUST_COMMANDS = frozenset({"context", "rules"})
# Story 9.4: the post side asks `context` for the alpha.1 Rule entries; `ruleDetail` says which it got.
FULL_RULES_FLAG = "--full"
RULE_DETAIL_KEY, RULE_DETAIL_FULL = "ruleDetail", "full"

needs_git = pytest.mark.skipif(not is_git_checkout(), reason="needs a git checkout of the Framework with its history")


@pytest.fixture(scope="module")
def pre_code(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return code_root_at(PRE_STORY_COMMIT, tmp_path_factory.mktemp("code-pre-4-1a"), payload=True)


def _normalize(value: Any, roots: dict[str, str]) -> Any:
    if isinstance(value, dict):
        return {k: (PLACEHOLDER if k in VOLATILE_KEYS else _normalize(v, roots)) for k, v in value.items()}
    if isinstance(value, list):
        return [_normalize(v, roots) for v in value]
    if isinstance(value, str):
        for path, token in roots.items():
            value = value.replace(path, token)
    return value


def _roots(code: Path, run_root: Path) -> dict[str, str]:
    paths = {str(code): CODE_TOKEN, str(code.resolve()): CODE_TOKEN, str(run_root): RUN_TOKEN, str(run_root.resolve()): RUN_TOKEN}
    return dict(sorted(paths.items(), key=lambda kv: len(kv[0]), reverse=True))  # longest first (macOS /private)


CLI_RESOLUTION_KEY = "cliResolution"  # Story 8.6
# Story 8.11: the alpha.1 project scan of `.claude-plugin/skills` / `.codex-plugin/skills` and its field are gone.
REMOVED_DOCTOR_KEY = "duplicateSkillConflicts"


def _outside_cli(tmp: Path) -> str:
    """Story 8.6: an executable outside the project for `UXUI_BIN` (never started: doctor reads the file system)."""
    cli = tmp / "cli-install" / "uxui"
    cli.parent.mkdir(parents=True, exist_ok=True)
    cli.write_text("#!/bin/sh\n", encoding="utf-8")
    cli.chmod(0o755)
    return str(cli)


def _run(code: Path, run_root: Path, project: Path, argv: tuple[str, ...]) -> tuple[int, Any]:
    proc = run_cli(*[a.replace("{p}", str(project)) for a in argv], cwd=run_root, code_root=code,
                   env={"PYTHONDONTWRITEBYTECODE": "1", "UXUI_BIN": _outside_cli(run_root.parent)})
    try:
        data: Any = json.loads(proc.stdout)
    except json.JSONDecodeError:
        data = {"unparsedStdout": proc.stdout, "stderr": proc.stderr}
    return proc.returncode, _normalize(data, _roots(code, run_root))


# Story 5.1: the pre side's `context` gap for the alpha.1 Pin field the schema 1 file still pins to `3.0.0-rc.1`.
ALPHA1_PIN_GAP = "config schema error: rulebookVersion: '3.0.0-rc.1' was expected"


def _without_pin_gap(envelope: Any) -> Any:
    if isinstance(envelope, dict) and isinstance(envelope.get("gaps"), list):
        return {**envelope, "gaps": [g for g in envelope["gaps"] if g != ALPHA1_PIN_GAP]}
    return envelope


def _without_config_version(value: Any, config_version: str) -> Any:
    if isinstance(value, dict):
        out = {k: _without_config_version(v, config_version) for k, v in value.items()}
        if out.get(INSTALLED_VERSION_KEY) is not None:
            assert out[INSTALLED_VERSION_KEY] == config_version, out[INSTALLED_VERSION_KEY]
            out[INSTALLED_VERSION_KEY] = None
        return out
    if isinstance(value, list):
        return [_without_config_version(v, config_version) for v in value]
    return value


def test_story_4_1a_reference_consumers_exist() -> None:
    assert REFERENCE_CONSUMERS == ["enterprise", "marketing"]


@needs_git
@pytest.mark.parametrize("initialized", [False, True], ids=["as-shipped", "after-init"])
@pytest.mark.parametrize("consumer", REFERENCE_CONSUMERS)
@pytest.mark.history_parity
def test_story_4_1a_status_doctor_context_envelopes_match_pre_story_code(
    pre_code: Path, tmp_path: Path, consumer: str, initialized: bool,
) -> None:
    run_root = tmp_path / "run"
    project = Path(shutil.copytree(CONSUMERS_DIR / consumer, run_root / consumer))
    if initialized:
        code, env = _run(ROOT, run_root, project, INIT_APPLY)
        assert code == 0, env
    pre_versions = (code_version(pre_code), VERSION)  # its own; after `init` also the Runtime this checkout installed
    for argv in COMMANDS:
        before = _run(pre_code, run_root, project, argv)
        if not initialized:
            config_version = json.loads((project / "design.config.json").read_text(encoding="utf-8"))["rulebookVersion"]
            before = (before[0], _without_config_version(before[1], config_version))
        before = (before[0], precedence_view(stack_view(_without_pin_gap(before[1]), after=False), after=False))
        after = _run(ROOT, run_root, project, (*argv, FULL_RULES_FLAG) if argv[0] == "context" else argv)
        after = (after[0], stack_view(after[1], after=True))  # Story 5.2: new stack and App scope Profile fields
        after = (after[0], precedence_view(after[1], after=True))  # Story 5.5: 3 tiers, floor first
        if argv[0] == "doctor":
            assert after[1].pop(CLI_RESOLUTION_KEY)["resolved"]["step"] == "env", after  # Story 8.6
            assert before[1].pop(REMOVED_DOCTOR_KEY) == [] and REMOVED_DOCTOR_KEY not in after[1], before  # Story 8.11
            # Story 5.8: config findings set aside, alpha.1 status and exit of the rest
            assert after[0] == doctor_exit(after[1]), after
            view = doctor_view(after[1])
            after = (doctor_exit(view), view)
        if argv[0] == "context":
            assert after[1].pop(RULE_DETAIL_KEY) == RULE_DETAIL_FULL, argv
        if argv[0] in RUNTIME_TRUST_COMMANDS:
            assert after[1].pop(RUNTIME_TRUST_KEY) == (own_payload_trust() if initialized else "cli-bundled"), argv
        task = argv[argv.index("--task") + 1] if "--task" in argv else None  # Story 9.1: selection masked
        before = (before[0], mask_context_env(before[1], task, post=False))
        after = (after[0], mask_context_env(after[1], task, post=True))
        # Each side ships its own Rules before init. After init they read the same installed data.
        if not initialized and argv[0] == "context" and not task:
            after = (after[0], previous_context(after[1]))
        if not initialized and argv[0] == "rules":
            after = (after[0], previous_total(after[1]))
        before, after = mask_versions(before, pre_versions), mask_versions(after, (VERSION,))
        before, after = story_7_1b_view(before), story_7_1b_view(after)  # Story 7.1b: the `FND-001` text
        assert "unparsedStdout" not in before[1], (argv, before)
        assert after == before, argv
