"""Story 2.1c: `uxui_cli/lifecycle.py` and `uxui_cli/ownership.py` split unchanged into the `lifecycle` package.

Structure only; the behavior of the commands is tested in `tests/test_lifecycle_move_parity.py` and the lifecycle tests.

Covers FR-1, FR-2, FR-5, FR-6; AD-1, AD-6, AD-7, AD-8, AD-22.
"""
from __future__ import annotations

import ast
import json
from pathlib import Path

import pytest

from tests.architecture import CHILD_BARRELS, MODULE_ALIASES, TEMP_EDGES, collect_edges
from tests.conftest import _make_sample_web_repo
from tests.ledger.cli import run_cli
from tests.lifecycle_parity import LIFECYCLE_DIR, lifecycle_files
from uxui_cli import lifecycle
from uxui_cli.context import detect_stack, seed_config
from uxui_cli.lifecycle import inspect

ROOT = Path(__file__).resolve().parents[1]
FLAT_MODULES = ("uxui_cli/lifecycle.py", "uxui_cli/ownership.py")
MAX_LINES = 300
MAX_CLAUDE_MD_LINES = 150
# AC 1: one module per concern, one file per write command, read-only `inspect` subpackage.
REQUIRED_FILES = (
    "__init__.py", "CLAUDE.md", "lock.py", "journal.py", "artifact.py", "backup.py", "ownership.py",
    "managed_block.py", "inspect/__init__.py", "commands/__init__.py", "commands/init.py",
    "commands/update.py", "commands/rollback.py", "commands/uninstall.py",
)
COMMAND_FILES = {"init_project": "init.py", "update_project": "update.py", "rollback_project": "rollback.py",
                 "uninstall_project": "uninstall.py"}
CONTEXT_DIR = ROOT / "uxui_cli" / "context"
INSPECT_EXPORTS = frozenset({"ACTIVE_TX_REL", "MANAGED_MANIFEST_REL", "VENDOR_REL", "detect_managed_drift",
                             "load_managed_manifest", "REPAIR_COMMAND", "journal_problem"})  # last two: Story 2.8
LIFECYCLE_MAY_IMPORT = frozenset({f"uxui_cli/{p}/__init__.py" for p in ("kernel", "frameworkdata", "hosts", "config")})
INSPECT_BARREL = "uxui_cli/lifecycle/inspect/__init__.py"


def _defs(tree: ast.AST) -> dict[str, ast.FunctionDef]:
    return {n.name: n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.col_offset == 0}


def _package_defs() -> dict[str, tuple[Path, ast.FunctionDef]]:
    out: dict[str, tuple[Path, ast.FunctionDef]] = {}
    for p in lifecycle_files():
        for name, node in _defs(ast.parse(p.read_text(encoding="utf-8"))).items():
            assert name not in out, f"{name} defined twice"
            out[name] = (p, node)
    return out


# --- AC 1: where the code lives ----------------------------------------------------------------

def test_story_2_1c_flat_modules_are_gone_and_package_has_every_module() -> None:
    for rel in FLAT_MODULES:
        assert not (ROOT / rel).exists(), rel
        assert rel not in MODULE_ALIASES, rel
    for rel in REQUIRED_FILES:
        assert (LIFECYCLE_DIR / rel).is_file(), rel


def test_story_2_1c_every_code_file_within_300_lines_and_claude_md_within_150() -> None:
    for p in lifecycle_files():
        assert len(p.read_text(encoding="utf-8").splitlines()) <= MAX_LINES, p.relative_to(ROOT).as_posix()
    assert len((LIFECYCLE_DIR / "CLAUDE.md").read_text(encoding="utf-8").splitlines()) <= MAX_CLAUDE_MD_LINES


def test_story_2_1c_each_write_command_has_its_own_file_and_status_doctor_left_lifecycle() -> None:
    defs = _package_defs()
    for name, file in COMMAND_FILES.items():
        assert defs[name][0] == LIFECYCLE_DIR / "commands" / file, name
    # Story 4.1a moved `project_status`/`project_doctor` from `inspect` to `context`; `inspect` keeps the
    # read-only Consumer repo paths and Ownership manifest readers they use.
    for name in ("project_status", "project_doctor"):
        assert name not in defs, name
        assert (CONTEXT_DIR / f"{name.removeprefix('project_')}.py").is_file(), name
    assert set(inspect.__all__) == INSPECT_EXPORTS


# --- AC 2: barrels and imports -------------------------------------------------------------------

def test_story_2_1c_lifecycle_imports_only_kernel_frameworkdata_hosts_config_barrels() -> None:
    edges = [e for e in collect_edges(ROOT) if e.src.startswith("uxui_cli/lifecycle/")]
    assert edges, "the import scan must see the package"
    for e in edges:
        assert e.tgt.startswith("uxui_cli/lifecycle/") or e.tgt in LIFECYCLE_MAY_IMPORT, f"{e.src}:{e.line} -> {e.module}"


def test_story_2_1c_outside_code_reaches_lifecycle_only_through_its_barrels() -> None:
    allowed = {"uxui_cli/lifecycle/__init__.py", INSPECT_BARREL}
    for e in collect_edges(ROOT):
        if e.tgt.startswith("uxui_cli/lifecycle/") and not e.src.startswith("uxui_cli/lifecycle/"):
            assert e.tgt in allowed, f"{e.src}:{e.line} -> {e.module}"
            if e.src.startswith(("uxui_cli/mcp/", "uxui_cli/context/")):
                assert e.tgt == INSPECT_BARREL, f"{e.src}:{e.line} -> {e.module}: mcp/context import only lifecycle.inspect"


def test_story_2_1c_cli_and_mcp_do_not_take_status_and_doctor_from_lifecycle() -> None:
    # Story 4.1a: `cli` calls the `context` services. Story 4.1b: `mcp_server.py` became the `mcp` package.
    cli = [ROOT / "uxui_cli/main.py", *sorted((ROOT / "uxui_cli/cli").rglob("*.py"))]  # `main.py` + the `cli` split
    for rel in (*(p.relative_to(ROOT).as_posix() for p in cli), *(p.relative_to(ROOT).as_posix() for p in sorted((ROOT / "uxui_cli/mcp").glob("*.py")))):
        tree = ast.parse((ROOT / rel).read_text(encoding="utf-8"))
        sources = {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)
                   for a in n.names if a.name in ("project_status", "project_doctor")}
        assert sources <= {"context"}, (rel, sources)
    assert "project_status" not in lifecycle.__all__ and "project_doctor" not in lifecycle.__all__
    assert CHILD_BARRELS["uxui_cli.lifecycle.inspect"][1] == frozenset({"cli", "mcp", "context"})


def test_story_2_1c_no_temporary_edge_left_for_lifecycle_and_no_context_or_release_import() -> None:
    assert not [t for t in TEMP_EDGES if "lifecycle" in t[0] or "lifecycle" in t[1] or t[2] == "2.1c"]
    for e in collect_edges(ROOT):
        if e.src.startswith("uxui_cli/lifecycle/"):
            assert not e.tgt.startswith(("uxui_cli/context", "uxui_cli/release")), f"{e.src}:{e.line} -> {e.module}"


def test_story_2_1c_init_takes_detected_stack_as_parameter(tmp_path: Path) -> None:
    repo = _make_sample_web_repo(tmp_path)
    fake = {**detect_stack(repo), "frameworks": ["from-the-caller"]}
    plan = lifecycle.init_project(repo, hosts=["claude"], detected_stack=fake, config_seed=seed_config(fake), apply=False)
    assert plan["detectedStack"] is fake
    with pytest.raises(TypeError):
        lifecycle.init_project(repo, hosts=["claude"], apply=False)  # no default: the caller must pass it


def test_story_2_1c_cli_init_envelope_keeps_detected_stack(tmp_path: Path) -> None:
    repo = _make_sample_web_repo(tmp_path)
    r = run_cli("init", "--project", str(repo), "--agents", "claude", "--json")
    assert r.returncode == 0, r.stderr
    assert json.loads(r.stdout)["detectedStack"] == detect_stack(repo)
