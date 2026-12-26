"""Story 4.1a: the `context` package with typed-request services for `status`, `doctor`, `context`, `rules`.

AC 1: package layout, AD-1 imports, `project_status` / `project_doctor` gone from `lifecycle`, tests import
them from the `context` barrel, flat `uxui_cli/context.py` and its alias entry gone.
AC 2: `cli` builds a typed request and calls a `context` service; no default and no finding logic in `cli`.
AC 3 (Envelopes) is `tests/test_mcp_cli_parity.py` and `tests/test_mcp_replay_public.py`.

Covers FR-14; AD-1, AD-23.
"""
from __future__ import annotations

import argparse
import ast
import dataclasses
import json
from pathlib import Path

import pytest

from tests.architecture import CHILD_BARRELS, MODULE_ALIASES, TEMP_EDGES, collect_edges
from tests.conftest import _make_sample_web_repo
from tests.lifecycle_parity import lifecycle_files
from tests.ledger.cli import run_cli
from uxui_cli import context
from uxui_cli.frameworkdata import bundled_runtime_dir, open_bundled_runtime
from uxui_cli.lifecycle import inspect
from uxui_cli.main import build_parser

ROOT = Path(__file__).resolve().parents[1]
CONTEXT_DIR = ROOT / "uxui_cli" / "context"
# The CLI: the `uxui_cli/main.py` entry and the `cli` package it re-exports (split out of `main.py`).
CLI_FILES = [ROOT / "uxui_cli/main.py", *sorted((ROOT / "uxui_cli/cli").rglob("*.py"))]
MAX_LINES = 300
MAX_CLAUDE_MD_LINES = 150
# AD-1: what `context` may import (besides its own modules).
CONTEXT_MAY_IMPORT = frozenset(
    {f"uxui_cli/{p}/__init__.py" for p in ("rules", "config", "hosts", "tokens", "frameworkdata", "kernel")}
    | {"uxui_cli/lifecycle/inspect/__init__.py"}
)
MOVED_NAMES = ("project_status", "project_doctor")
REQUESTS = {"status": context.StatusRequest, "doctor": context.DoctorRequest, "context": context.ContextRequest,
            "rules": context.RulesRequest}
SERVICES = {"status": "run_status", "doctor": "run_doctor", "context": "run_context", "rules": "run_rules"}
# alpha.1 CLI defaults (`uxui_cli/main.py` before Story 4.1a), now declared on the request types.
ALPHA1_DEFAULTS = {
    "status": {"project": Path(".")},
    "doctor": {"project": Path("."), "config_rel": "design.config.json"},  # Story 5.8 `doctor --config` (CLI only)
    "context": {"project": Path("."), "task": None, "app_scope": None,  # Story 5.4 `--app-scope` (None: R1)
                "strict_pin": True,
                "full": False},  # Story 9.4 added the summary (alpha.1 Rule entries with `full`)
    "rules": {"project": Path("."), "profile": None, "task": None, "level": None, "rule_id": None,
              "cursor": None, "page_size": 50},  # Story 4.4 added the Rule page (first page, 50 per page)
}
# Output flag of every command: how the Envelope is printed, not a service parameter.
OUTPUT_ONLY_DESTS = frozenset({"json", "help"})


def _code_files() -> list[Path]:
    return sorted(p for p in CONTEXT_DIR.rglob("*.py") if "__pycache__" not in p.parts)


def _subparser(name: str) -> argparse.ArgumentParser:
    sub = next(a for a in build_parser()._actions if isinstance(a, argparse._SubParsersAction))
    return sub.choices[name]


# --- AC 1: package, imports, where status and doctor live ------------------------------------------

def test_story_4_1a_context_package_has_barrel_claude_md_and_small_files() -> None:
    assert not (ROOT / "uxui_cli/context.py").exists()
    assert (CONTEXT_DIR / "__init__.py").is_file()
    assert len((CONTEXT_DIR / "CLAUDE.md").read_text(encoding="utf-8").splitlines()) <= MAX_CLAUDE_MD_LINES
    for p in _code_files():
        assert len(p.read_text(encoding="utf-8").splitlines()) <= MAX_LINES, p.relative_to(ROOT).as_posix()


def test_story_4_1a_barrel_exports_services_and_request_types() -> None:
    for name in [*SERVICES.values(), "StatusRequest", "DoctorRequest", "ContextRequest", "RulesRequest", *MOVED_NAMES]:
        assert name in context.__all__ and hasattr(context, name), name
    assert "find_repo_root" not in context.__all__ and not hasattr(context, "find_repo_root")


def test_story_4_1a_context_imports_only_allowed_barrels() -> None:
    edges = [e for e in collect_edges(ROOT) if e.src.startswith("uxui_cli/context/")]
    assert edges
    for e in edges:
        assert e.tgt.startswith("uxui_cli/context/") or e.tgt in CONTEXT_MAY_IMPORT, f"{e.src}:{e.line} -> {e.module}"


def test_story_4_1a_lifecycle_no_longer_defines_status_or_doctor() -> None:
    for p in lifecycle_files():
        tree = ast.parse(p.read_text(encoding="utf-8"))
        defs = {n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
        assert not defs & set(MOVED_NAMES), p.relative_to(ROOT).as_posix()
    assert not set(MOVED_NAMES) & set(inspect.__all__)
    assert not [t for t in TEMP_EDGES if "context" in t[0] or "context" in t[1] or t[2] == "4.1a"]
    assert CHILD_BARRELS["uxui_cli.lifecycle.inspect"][1] == frozenset({"cli", "mcp", "context"})


def test_story_4_1a_flat_context_module_left_the_alias_table() -> None:
    assert "uxui_cli/context.py" not in MODULE_ALIASES


def test_story_4_1a_tests_and_entry_points_import_status_and_doctor_from_the_context_barrel() -> None:
    # Story 4.1b: `mcp_server.py` became the `mcp` package, which calls the `run_*` services instead.
    files = [*sorted((ROOT / "tests").rglob("*.py")), *CLI_FILES, *sorted((ROOT / "uxui_cli/mcp").glob("*.py"))]
    seen = 0
    for p in files:
        if "__pycache__" in p.parts or "fake-consumer" in p.parts:
            continue
        for n in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
            if isinstance(n, ast.ImportFrom) and any(a.name in MOVED_NAMES for a in n.names):
                seen += 1
                assert n.module in ("uxui_cli.context", "context"), f"{p.relative_to(ROOT)}:{n.lineno} {n.module}"
    assert seen >= 2  # tests/test_v4_mcp.py, tests/test_v4_recovery.py


# --- AC 2: cli builds typed requests and calls the services ------------------------------------------

def test_story_4_1a_request_types_carry_the_alpha1_defaults() -> None:
    for cmd, cls in REQUESTS.items():
        assert dataclasses.is_dataclass(cls)
        defaults = {f.name: f.default for f in dataclasses.fields(cls)}
        assert defaults == ALPHA1_DEFAULTS[cmd], cmd


def test_story_4_1a_cli_declares_no_default_for_a_service_parameter() -> None:
    for cmd, cls in REQUESTS.items():
        fields = {f.name for f in dataclasses.fields(cls)}
        for action in _subparser(cmd)._actions:
            if action.dest in OUTPUT_ONLY_DESTS:
                continue
            assert action.dest in fields, (cmd, action.dest)
            assert action.default is argparse.SUPPRESS, (cmd, action.dest, action.default)
    assert tuple(_subparser("rules")._option_string_actions["--level"].choices) == context.RULE_LEVELS


def test_story_4_1a_cli_calls_each_service_with_its_request_type() -> None:
    tree = ast.Module(body=[s for p in CLI_FILES for s in ast.parse(p.read_text(encoding="utf-8")).body], type_ignores=[])
    calls = {ast.unparse(n.func) for n in ast.walk(tree) if isinstance(n, ast.Call)}
    for cmd, service in SERVICES.items():
        assert service in calls, cmd
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    for cls in REQUESTS.values():
        assert cls.__name__ in names
    # No status/doctor assembly and no wrapped alpha.1 function in cli.
    for name in (*MOVED_NAMES, "resolve_context", "query_rules"):
        assert name not in names, name
    src = "".join(p.read_text(encoding="utf-8") for p in CLI_FILES)
    assert "findings" not in src and '"HEALTHY"' not in src and "rule-index.json" not in src


def test_story_4_1a_services_return_the_alpha1_functions_results(tmp_path: Path) -> None:
    repo = _make_sample_web_repo(tmp_path)
    st = context.run_status(context.StatusRequest(project=repo))
    assert {k: v for k, v in st.items() if k != "timestamp"} == \
        {k: v for k, v in context.project_status(repo).items() if k != "timestamp"}
    doc = context.run_doctor(context.DoctorRequest(project=repo))
    assert doc["findings"] == context.project_doctor(repo)["findings"]
    assert context.doctor_is_healthy(doc) is (doc["status"] == "HEALTHY")
    # Story 9.4: `full` returns the alpha.1 function's result plus `ruleDetail`.
    full = context.run_context(context.ContextRequest(project=repo, task="form", full=True))
    assert full.pop("ruleDetail") == "full"
    assert full == context.resolve_context(repo, task="form", strict_pin=True)
    rules = context.run_rules(context.RulesRequest(project=repo, level="MUST", task="tokens"))
    assert rules.pop("runtimeTrust") == "cli-bundled"  # Story 4.4: trust of the Runtime read
    assert rules == context.query_rules(runtime=open_bundled_runtime(), level="MUST", task="tokens")
    assert context.rules_runtime(repo).source == bundled_runtime_dir()  # Story 3.3: no Lock, `cli-bundled`


def test_story_4_1a_cli_without_project_uses_the_request_default(tmp_path: Path) -> None:
    repo = _make_sample_web_repo(tmp_path)
    for cmd in ("status", "context", "rules"):
        r = run_cli(cmd, "--json", cwd=repo)
        assert r.returncode == 0, (cmd, r.stdout, r.stderr)
        data = json.loads(r.stdout)
        if cmd != "rules":
            assert Path(data["projectRoot"]).resolve() == repo.resolve()


@pytest.mark.parametrize("argv", [("status", "--no-such-flag"), ("doctor", "--no-such-flag"),
                                  ("context", "--no-such-flag"), ("rules", "--level", "OPTIONAL")])
def test_story_4_1a_cli_keeps_usage_errors(argv: tuple[str, ...]) -> None:
    r = run_cli(*argv)
    assert r.returncode == 2 and "usage:" in r.stderr


def test_story_4_1a_request_from_keeps_field_defaults_for_missing_options() -> None:
    req = context.request_from(context.RulesRequest, {"level": "MUST", "command": "rules", "json": True})
    assert req == context.RulesRequest(level="MUST")
    assert context.request_from(context.ContextRequest, {}) == context.ContextRequest()
