"""Story 2.1b: Host tables, Projection, Managed block body live in `hosts`; config code lives in `config`.

Behavior is unchanged: the moved functions give the same output as the pre-move code, and the Story 2.1a
lifecycle parity run (`tests/test_lifecycle_move_parity.py`, unchanged) still matches.

Covers FR-8; AD-1, AD-8, AD-9, AD-16.
"""
from __future__ import annotations

import ast
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from tests.architecture import collect_edges
from tests.generated.workspace import is_git_checkout
from tests.lifecycle_parity import LIFECYCLE_DIR, imported_from_barrel, lifecycle_module, pre_move_code_root
from uxui_cli import config, hosts

ROOT = Path(__file__).resolve().parents[1]
# Story 2.1c: alpha.1 `ownership.py` markers now live in `uxui_cli/lifecycle/managed_block.py`.
MANAGED_BLOCK = LIFECYCLE_DIR / "managed_block.py"
PACKAGES = ("hosts", "config")
# alpha.1 names Story 2.1b moved out of lifecycle.py (functions had a leading `_`).
MOVED_LIFECYCLE_DEFS = frozenset({"_managed_instruction_body", "_collect_skill_files", "_plan_host_projections"})
MOVED_LIFECYCLE_CONSTANTS = frozenset({"HOST_SKILL_DIRS", "HOST_INSTRUCTION_FILES"})
# Story 8.4: lifecycle takes the Projection with its cover report (`plan_runtime_projection`).
HOSTS_NAMES = frozenset({"HOST_INSTRUCTION_FILES", "HOST_SKILL_DIRS", "managed_instruction_body", "plan_runtime_projection"})
# Story 2.12 (AD-9): `migrate_v1_to_v2` became the in-memory `convert_config`; lifecycle no longer validates itself.
CONFIG_NAMES = frozenset({"build_default_config", "convert_config"})
# Managed block markers, parsing and merging stay on the lifecycle side (AD-8).
MARKER_FUNCS = frozenset({"render_managed_block", "extract_managed_block", "merge_managed_block", "remove_managed_block"})
MARKER_TEXT = "uxui:managed"
FOUNDATION_BARRELS = frozenset({"uxui_cli/kernel/__init__.py", "uxui_cli/frameworkdata/__init__.py"})
MAX_LINES = 300
MAX_CLAUDE_MD_LINES = 150
V1_CONFIG = ROOT / "consumers/enterprise/design.config.json"
SUBPROCESS_TIMEOUT_SEC = 120  # one interpreter start plus a few schema checks

needs_git = pytest.mark.skipif(not is_git_checkout(), reason="needs a git checkout of the Framework")


def _tree(path: Path) -> ast.Module:
    return ast.parse(path.read_text(encoding="utf-8"))


def _top_defs(tree: ast.Module) -> set[str]:
    return {n.name for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}


# --- AC 1: where the code lives ----------------------------------------------------------------

def test_story_2_1b_lifecycle_defines_no_host_table_projection_or_block_body() -> None:
    tree = lifecycle_module()
    assigned = {t.id for n in tree.body for t in getattr(n, "targets", []) if isinstance(t, ast.Name)}
    annotated = {n.target.id for n in tree.body if isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name)}
    assert not _top_defs(tree) & MOVED_LIFECYCLE_DEFS
    assert not (assigned | annotated) & MOVED_LIFECYCLE_CONSTANTS
    assert "## UXUI Engineering Framework (Managed Block)" not in ast.unparse(tree)


def test_story_2_1b_lifecycle_takes_hosts_and_config_through_their_barrels() -> None:
    tree = lifecycle_module()
    assert HOSTS_NAMES <= imported_from_barrel(tree, "hosts")
    assert CONFIG_NAMES <= imported_from_barrel(tree, "config")
    assert HOSTS_NAMES <= set(hosts.__all__)
    assert CONFIG_NAMES <= set(config.__all__)


def test_story_2_1b_migration_module_is_gone_and_config_owns_its_code() -> None:
    assert not (ROOT / "uxui_cli/migration.py").exists()
    for path in sorted((ROOT / "uxui_cli").rglob("*.py")):
        for node in ast.walk(_tree(path)):
            if isinstance(node, ast.ImportFrom):
                assert node.module not in {"migration", "uxui_cli.migration"}, path
    assert {"build_default_config", "convert_config", "validate_design_config", "load_schema"} <= set(config.__all__)


def test_story_2_1b_managed_block_markers_stay_in_lifecycle_not_hosts() -> None:
    # AD-8: parsing and merging Managed block markers is lifecycle's job; hosts only returns the body.
    assert MARKER_FUNCS <= _top_defs(_tree(MANAGED_BLOCK))
    for path in sorted((ROOT / "uxui_cli/hosts").glob("*.py")):
        text = path.read_text(encoding="utf-8")
        assert MARKER_TEXT not in text, path.name
        assert not _top_defs(_tree(path)) & MARKER_FUNCS, path.name


def test_story_2_1b_hosts_functions_are_pure_and_write_nothing(tmp_path: Path) -> None:
    runtime = tmp_path / "runtime"
    (runtime / "skills/uxui-a").mkdir(parents=True)
    (runtime / "skills/uxui-a/SKILL.md").write_bytes(b"# a\n")
    (runtime / "skills/uxui-a/__pycache__").mkdir()
    (runtime / "skills/uxui-a/__pycache__/x.pyc").write_bytes(b"\0")
    before = sorted(p.relative_to(tmp_path).as_posix() for p in tmp_path.rglob("*"))
    planned = hosts.plan_host_projections(["codex", "claude", "antigravity", "unknown"], runtime)
    assert planned == {".agents/skills/uxui-a/SKILL.md": b"# a\n", ".claude/skills/uxui-a/SKILL.md": b"# a\n"}
    assert sorted(p.relative_to(tmp_path).as_posix() for p in tmp_path.rglob("*")) == before
    body = hosts.managed_instruction_body("4.0.0-alpha.1", ["claude"], [])
    assert body.splitlines()[0] == "## UXUI Engineering Framework (Managed Block)"
    assert MARKER_TEXT not in body and str(tmp_path) not in body


# --- AC 2: package structure and imports -------------------------------------------------------

@pytest.mark.parametrize("pkg", PACKAGES)
def test_story_2_1b_package_has_barrel_claude_md_and_small_files(pkg: str) -> None:
    base = ROOT / "uxui_cli" / pkg
    assert (base / "__init__.py").is_file()
    assert len((base / "CLAUDE.md").read_text(encoding="utf-8").splitlines()) <= MAX_CLAUDE_MD_LINES
    for p in sorted(base.glob("*.py")):
        assert len(p.read_text(encoding="utf-8").splitlines()) <= MAX_LINES, p.name


def test_story_2_1b_hosts_and_config_import_only_kernel_and_frameworkdata_barrels() -> None:
    edges = [e for e in collect_edges(ROOT) if e.src.startswith(("uxui_cli/hosts/", "uxui_cli/config/"))]
    assert edges, "the import scan must see the new packages"
    for e in edges:
        own = e.src.rsplit("/", 1)[0] + "/"
        assert e.tgt.startswith(own) or e.tgt in FOUNDATION_BARRELS, f"{e.src}:{e.line} -> {e.module}"


def test_story_2_1b_other_packages_reach_hosts_and_config_only_through_barrels() -> None:
    for e in collect_edges(ROOT):
        for pkg in PACKAGES:
            inside = f"uxui_cli/{pkg}/"
            if e.tgt.startswith(inside) and not e.src.startswith(inside):
                assert e.tgt == f"{inside}__init__.py", f"{e.src}:{e.line} -> {e.module}"


# --- AC 3: same output as the pre-move code ----------------------------------------------------

_DRIVER = r'''
import json, sys
from pathlib import Path
side, runtime, v1_path = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
if side == "before":
    from uxui_cli.migration import validate_design_config
    from uxui_cli.lifecycle import HOST_INSTRUCTION_FILES, HOST_SKILL_DIRS
    from uxui_cli.lifecycle import _managed_instruction_body as body, _plan_host_projections as project
    import uxui_cli.migration as mod
else:
    from uxui_cli.config import validate_design_config
    from uxui_cli.hosts import HOST_INSTRUCTION_FILES, HOST_SKILL_DIRS
    # Story 8.7 (FR-32) replaced the body on purpose (tests/test_managed_block_complete.py); the alpha.1 body is
    # kept, for recovery only, as `legacy_managed_instruction_body`.
    from uxui_cli.hosts import legacy_managed_instruction_body as body, plan_host_projections as project
    import uxui_cli.config as mod
v1 = json.loads(v1_path.read_text(encoding="utf-8"))
# Story 8.4 (AD-16) changed Gemini CLI's folder and dropped the bundled-Skill fallback on purpose (covered by
# tests/test_skill_projection_minimal.py); the comparison keeps the parts it did not change.
out = {"module": mod.__file__,
       "tables": [{k: v for k, v in HOST_SKILL_DIRS.items() if k != "gemini"}, HOST_INSTRUCTION_FILES]}
# Story 2.12 (AD-9) changed the config half on purpose (no `rulebookVersion`, conversion in memory only; covered
# by tests/test_config_is_source.py); the comparison keeps the parts it did not change.
out["validate"] = [validate_design_config(v1), validate_design_config({"schemaVersion": 3})]
out["body"] = [body("4.0.0-alpha.1", ["claude", "codex"], ["saas-erp-crm"]), body("1.0.0", [], [])]
hosts = ["claude", "codex", "antigravity"]
proj = project(hosts, runtime)
out["projection"] = {k: v.hex() for k, v in sorted(proj.items())}
print(json.dumps(out, sort_keys=True))
'''


def _run_side(side: str, code_root: Path, tmp: Path, runtime: Path) -> dict:
    driver = tmp / "driver.py"
    driver.write_text(_DRIVER, encoding="utf-8")
    cwd = tmp / f"cwd-{side}"
    cwd.mkdir()
    env = dict(os.environ, PYTHONPATH=os.pathsep.join(filter(None, [str(code_root), os.environ.get("PYTHONPATH")])))
    proc = subprocess.run(
        [sys.executable, str(driver), side, str(runtime), str(V1_CONFIG)],
        cwd=cwd, env=env, capture_output=True, encoding="utf-8", timeout=SUBPROCESS_TIMEOUT_SEC,
    )
    assert proc.returncode == 0, proc.stderr
    out = json.loads(proc.stdout)
    assert Path(out.pop("module")).resolve().is_relative_to(code_root.resolve()), "driver ran the wrong code"
    return out


@needs_git
@pytest.mark.history_parity
def test_story_2_1b_moved_functions_match_pre_move_code(tmp_path: Path) -> None:
    runtime = tmp_path / "runtime"
    (runtime / "skills/uxui-a/sub").mkdir(parents=True)
    (runtime / "skills/uxui-a/SKILL.md").write_bytes(b"---\nname: uxui-a\n---\r\nbody\n")
    (runtime / "skills/uxui-a/sub/ref.md").write_bytes("tiếng Việt\n".encode("utf-8"))
    before = _run_side("before", pre_move_code_root(tmp_path / "pre-move"), tmp_path, runtime)
    after = _run_side("after", ROOT, tmp_path, runtime)
    assert after == before
    # The comparison reaches the moved paths of both Skill folders.
    assert {k.split("/")[0] for k in after["projection"]} == {".agents", ".claude"}
    # Story 8.4 (AD-16): Gemini CLI joins `.agents/skills`; a Runtime tree without skills/ projects nothing.
    assert hosts.plan_host_projections(["gemini"], runtime) == hosts.plan_host_projections(["codex"], runtime)
    assert hosts.plan_host_projections(["claude"], runtime / "no-such-runtime") == {}
