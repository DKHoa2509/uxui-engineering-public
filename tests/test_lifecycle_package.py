"""Story 2.1c: `uxui_cli/lifecycle.py` and `uxui_cli/ownership.py` split unchanged into the `lifecycle` package.

Behavior is unchanged: every alpha.1 function keeps its body (checked against the Story 2.1b commit), and the
Story 2.1a lifecycle parity run (`tests/test_lifecycle_move_parity.py`, unchanged) still matches.

Covers FR-1, FR-2, FR-5, FR-6; AD-1, AD-6, AD-7, AD-8, AD-22.
"""
from __future__ import annotations

import ast
import json
from pathlib import Path

import pytest

from tests.architecture import CHILD_BARRELS, MODULE_ALIASES, TEMP_EDGES, collect_edges
from tests.conftest import _make_sample_web_repo
from tests.generated.workspace import git, is_git_checkout
from tests.ledger.cli import run_cli
from tests.lifecycle_parity import LIFECYCLE_DIR, lifecycle_files
from uxui_cli import lifecycle
from uxui_cli.context import detect_stack, seed_config
from uxui_cli.lifecycle import inspect

ROOT = Path(__file__).resolve().parents[1]
# Story 2.1b commit: the last one with the flat `lifecycle.py` and `ownership.py`.
PRE_SPLIT_COMMIT = "53138a64a978f70dbbab0cd8569669501e9381c5"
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
# alpha.1 private names that became shared within the package (leading `_` dropped).
RENAMED = {"_commit_transaction": "commit_transaction", "_stage_consumer_from_payload": "stage_consumer_from_payload",
           "_retain_backup": "retain_backup", "_find_backup_for_version": "find_backup_for_version"}
# Story 2.2 rewrote these on purpose as snapshot -> pure plan -> committer (AD-6); their observable behavior
# is pinned by the unchanged lifecycle parity run and `tests/test_lifecycle_planner*.py` instead.
REWRITTEN_BY_STORY_2_2 = frozenset({
    "init_project", "update_project", "rollback_project", "uninstall_project", "_ensure_supporting_customer_files",
    "load_managed_manifest", "detect_managed_drift", "preview_json_diff",
})
# Story 2.2 follow-up: the slot name is chosen before planning (`new_slot_name`) so `planOperations` can list
# the slot's files; `retain_backup` takes it as a parameter. Pinned by the parity run and
# `tests/test_lifecycle_plan_operations.py`.
REWRITTEN_BY_STORY_2_2_FOLLOW_UP = frozenset({"_retain_backup"})
# Story 2.3: `status` checks the Runtime against either Lock format (`verify_locked_runtime`, Pin = AD-20 digest);
# `save_managed_manifest` schema-checks the `schemaVersion` 2 manifest before writing.
REWRITTEN_BY_STORY_2_3 = frozenset({"project_status", "save_managed_manifest"})
# Story 2.4 (FR-1, FR-9): Managed block merge/removal refuse untracked blocks, ambiguous markers and non-UTF-8
# bytes; drift decodes through the same fail-closed helper.
REWRITTEN_BY_STORY_2_4 = frozenset({"merge_managed_block", "remove_managed_block", "managed_drift"})
# Story 2.6b (LC-03): the commit checks its postconditions before writing the Lock.
REWRITTEN_BY_STORY_2_6B = frozenset({"_commit_transaction"})
# Story 2.6c (LC-19): the lock retries only contention errnos; other OS errors are LOCK_SYSTEM_ERROR.
REWRITTEN_BY_STORY_2_6C = frozenset({"project_lock"})
# Story 2.7 (LC-05, LC-09, LC-10): Journal schemaVersion 2, trust check and directional recovery.
REWRITTEN_BY_STORY_2_7 = frozenset({"recover_incomplete_transaction", "commit_transaction"})
# Story 2.8 (LC-09): `doctor` names a damaged Journal and points to `uxui repair --apply`.
REWRITTEN_BY_STORY_2_8 = frozenset({"project_doctor"})
# Story 2.9 (LC-07, LC-15): `retain_backup` split into `build_slot` / `publish_slot` (published after the Lock);
# a slot is found by its descriptor's `version`, not its directory name.
REWRITTEN_BY_STORY_2_9 = frozenset({"_retain_backup", "_find_backup_for_version"})
# Story 2.11 (LC-08, LC-14, LC-16): the ZIP is read once; member names and file/directory conflicts are checked.
REWRITTEN_BY_STORY_2_11 = frozenset({"validate_and_extract_zip"})
# Story 4.1a: alpha.1 functions now defined in `context` (moved unchanged from `lifecycle.inspect`).
MOVED_TO_CONTEXT_BY_STORY_4_1A = frozenset({"project_doctor"})  # Story 8.11 removed `_detect_duplicate_skill_sources`
# Story 8.6 (AD-2): the Host CLI probe became `context.cli_check.host_probes` through `kernel.host_version`.
REWRITTEN_BY_STORY_8_6 = frozenset({"_probe_host_cli"})
# Story 8.11 (FR-31, SA-13): the alpha.1 `.claude-plugin`/`.codex-plugin` project scan is removed, not moved.
REMOVED_BY_STORY_8_11 = frozenset({"_detect_duplicate_skill_sources"})
CONTEXT_DIR = ROOT / "uxui_cli" / "context"
INSPECT_EXPORTS = frozenset({"ACTIVE_TX_REL", "MANAGED_MANIFEST_REL", "VENDOR_REL", "detect_managed_drift",
                             "load_managed_manifest", "REPAIR_COMMAND", "journal_problem"})  # last two: Story 2.8
LIFECYCLE_MAY_IMPORT = frozenset({f"uxui_cli/{p}/__init__.py" for p in ("kernel", "frameworkdata", "hosts", "config")})
INSPECT_BARREL = "uxui_cli/lifecycle/inspect/__init__.py"

needs_git = pytest.mark.skipif(not is_git_checkout(), reason="needs a git checkout of the Framework")


def _defs(tree: ast.AST) -> dict[str, ast.FunctionDef]:
    return {n.name: n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.col_offset == 0}


def _package_defs(files: list[Path] | None = None) -> dict[str, tuple[Path, ast.FunctionDef]]:
    out: dict[str, tuple[Path, ast.FunctionDef]] = {}
    for p in lifecycle_files() if files is None else files:
        for name, node in _defs(ast.parse(p.read_text(encoding="utf-8"))).items():
            assert name not in out, f"{name} defined twice"
            out[name] = (p, node)
    return out


def _body_dump(fn: ast.FunctionDef) -> str:
    """Signature and body without the docstring (docstrings name the new place of the code)."""
    body = fn.body[1:] if fn.body and isinstance(fn.body[0], ast.Expr) and isinstance(fn.body[0].value, ast.Constant) else fn.body
    return ast.dump(fn.args) + ast.dump(ast.Module(body=body, type_ignores=[]))


class _AlphaToPackage(ast.NodeTransformer):
    """Apply to alpha.1 code the only edits Story 2.1c made: renames, and `detect_stack(root)` -> `detected_stack`."""

    def visit_Name(self, node: ast.Name) -> ast.Name:
        return ast.Name(id=RENAMED.get(node.id, node.id), ctx=node.ctx)

    def visit_Call(self, node: ast.Call) -> ast.AST:
        if isinstance(node.func, ast.Name) and node.func.id == "detect_stack":
            return ast.Name(id="detected_stack", ctx=ast.Load())
        return self.generic_visit(node)


def _without_detected_stack_param(fn: ast.FunctionDef) -> ast.FunctionDef:
    keep = [i for i, a in enumerate(fn.args.kwonlyargs) if a.arg != "detected_stack"]
    fn.args.kwonlyargs = [fn.args.kwonlyargs[i] for i in keep]
    fn.args.kw_defaults = [fn.args.kw_defaults[i] for i in keep]
    return fn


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


@needs_git
@pytest.mark.history_parity
def test_story_2_1c_every_alpha1_function_moved_with_the_same_body() -> None:
    defs = _package_defs()
    moved = _package_defs(sorted(CONTEXT_DIR.glob("*.py")))
    defs.update({name: moved[name] for name in MOVED_TO_CONTEXT_BY_STORY_4_1A})
    for rel in FLAT_MODULES:
        old = ast.parse(git(ROOT, "show", f"{PRE_SPLIT_COMMIT}:{rel}").stdout)
        for name, fn in _defs(old).items():
            new_name = RENAMED.get(name, name)
            if name in REWRITTEN_BY_STORY_2_2 | REWRITTEN_BY_STORY_2_2_FOLLOW_UP | REWRITTEN_BY_STORY_2_3 | REWRITTEN_BY_STORY_2_4 \
                    | REWRITTEN_BY_STORY_2_6B | REWRITTEN_BY_STORY_2_6C | REWRITTEN_BY_STORY_2_7 | REWRITTEN_BY_STORY_2_8 \
                    | REWRITTEN_BY_STORY_2_9 | REWRITTEN_BY_STORY_2_11 | REWRITTEN_BY_STORY_8_6 | REMOVED_BY_STORY_8_11:
                continue
            assert new_name in defs, f"{rel}:{name} missing from the package"
            new_fn = defs[new_name][1]
            if name == "init_project":
                # AD-6: the stack comes in as a keyword parameter (the only signature change).
                assert any(a.arg == "detected_stack" for a in new_fn.args.kwonlyargs)
                new_fn = _without_detected_stack_param(new_fn)
            old_dump, new_dump = _body_dump(_AlphaToPackage().visit(fn)), _body_dump(new_fn)
            assert new_dump == old_dump, f"{rel}:{name} changed while moving"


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
