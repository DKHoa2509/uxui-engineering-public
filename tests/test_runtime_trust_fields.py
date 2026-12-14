"""Story 3.3 AC 3 (FR-10, AD-4) and AC 6: `runtimeTrust` in every verify Envelope; one reader of Runtime data.

In-process: `init_project` / `run_verify` get the Trust catalog as a parameter (`tests.frameworkdata.trust`), the
way the console entry point passes it. The AST scan covers every module of `uxui_cli/` outside `frameworkdata`.
"""
from __future__ import annotations

import ast
import json
from pathlib import Path
from typing import Any, Callable

import pytest

from tests.conftest import _make_sample_web_repo
from tests.frameworkdata.trust import own_payload_trust, trusting
from tests.generated.workspace import commit_all, git
from tests.runtime_trust.project import JOURNAL_REL, RAW_COLOR_CSS, edit_lock
from uxui_cli.kernel import VERSION
from uxui_cli.lifecycle import init_project
from uxui_cli.verify import run_verify
from tests.fixtures.init_inputs import stack_inputs

ROOT = Path(__file__).resolve().parents[1]
CATALOG = trusting()
# Statuses of a run that read a trusted Runtime (Story 3.3 AC 3); everything else carries null.
LEVEL_STATUSES = {"PASS", "FAIL", "PARTIAL", "N/A", "NOT_RUN"}


def _installed(tmp_path: Path) -> Path:
    repo = _make_sample_web_repo(tmp_path)
    init_project(repo, hosts=["claude"], **stack_inputs(repo), apply=True, trust_catalog=CATALOG)
    return repo


def _append(repo: Path, rel: str, text: str) -> None:
    path = repo / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text((path.read_text(encoding="utf-8") if path.exists() else "") + text, encoding="utf-8")


def _pass(repo: Path) -> dict[str, Any]:
    return {}


def _fail(repo: Path) -> dict[str, Any]:
    _append(repo, "src/app.css", RAW_COLOR_CSS)
    return {}


def _not_run_unsupported(repo: Path) -> dict[str, Any]:
    # Story 6.2: one unsupported file no longer stops the run; every File UI unsupported does (NO_SUPPORTED_FILES).
    for path in sorted((repo / "src").iterdir()):
        path.unlink()
    _append(repo, "src/widget.vue", "<template />\n")  # Story 6.3: `.tsx` is read by the JSX adapter
    return {}


def _not_applicable(repo: Path) -> dict[str, Any]:
    git(repo, "init", "-q")
    commit_all(repo, "base")
    return {"scope": "changed"}


def _not_run_after_read(repo: Path) -> dict[str, Any]:
    # Story 6.2: a CSS-only or HTML-only run is checked now; no File UI left is NOT_RUN / NO_SUPPORTED_FILES.
    for path in sorted((repo / "src").iterdir()):
        path.unlink()
    return {}


def _blocked_pin(repo: Path) -> dict[str, Any]:
    edit_lock(repo, runtimeDigest="0" * 64)
    return {}


def _blocked_journal(repo: Path) -> dict[str, Any]:
    _append(repo, JOURNAL_REL, "{}\n")
    return {}


def _error_config(repo: Path) -> dict[str, Any]:
    (repo / "design.config.json").unlink()
    return {}


BRANCHES: dict[str, tuple[Callable[[Path], dict[str, Any]], str]] = {
    "pass": (_pass, "PASS"),
    "fail": (_fail, "FAIL"),
    "not-run-unsupported": (_not_run_unsupported, "NOT_RUN"),
    "n/a": (_not_applicable, "N/A"),
    "not-run-after-read": (_not_run_after_read, "NOT_RUN"),
    "blocked-pin": (_blocked_pin, "BLOCKED"),
    "blocked-journal": (_blocked_journal, "BLOCKED"),
    "error": (_error_config, "ERROR"),
}


@pytest.mark.parametrize("branch", sorted(BRANCHES))
def test_story_3_3_ac3_runtime_trust_is_present_and_null_without_a_trusted_runtime(tmp_path: Path, branch: str) -> None:
    repo = _installed(tmp_path)
    setup, status = BRANCHES[branch]
    env, _code = run_verify(repo, trust_catalog=CATALOG, **setup(repo))
    assert env["status"] == status, env
    assert "runtimeTrust" in env and "runtimeVersion" in env, env
    if status in LEVEL_STATUSES:
        assert env["runtimeTrust"] == own_payload_trust() and env["runtimeVersion"] == VERSION, env
        assert isinstance(env["rulesNotStaticallyChecked"], int), env
    else:
        assert env["runtimeTrust"] is None and env["runtimeVersion"] is None, env
        assert env["rulesNotStaticallyChecked"] is None, env


def test_story_3_3_ac3_package_verify_envelope_has_null_runtime_trust(tmp_path: Path) -> None:
    repo = _make_sample_web_repo(tmp_path)
    env, _code = run_verify(repo, package_mode=True, package_verify=lambda: ({"mode": "package", "status": "PASS"}, 0))
    assert env["runtimeTrust"] is None, env


def test_story_3_3_ac3_envelope_schema_declares_runtime_trust_and_its_null() -> None:
    schema = json.loads((ROOT / "uxui_cli/kernel/verify-envelope.schema.json").read_text(encoding="utf-8"))
    assert "runtimeTrust" in schema["required"]
    assert set(schema["properties"]["runtimeTrust"]["enum"]) == {"catalog", "local-dev", "cli-bundled", None}
    assert schema["properties"]["runtimeVersion"]["type"] == ["string", "null"]


# --- AC 6: only `frameworkdata` reads Runtime data ------------------------------------------------------------

# Path getters of Runtime data and the project Runtime directory; only `frameworkdata` uses them.
RUNTIME_PATH_NAMES = frozenset({"bundled_runtime_dir", "bundled_runtime", "framework_file", "framework_dir",
                                "project_runtime_dir", "VENDOR_RUNTIME_REL"})
RUNTIME_PATH_SEGMENTS = ("vendor/rulebook", "_data")
# Packages that keep path access, each for a stated reason:
EXEMPT = {
    "uxui_cli/frameworkdata/": "the one reader (`open_runtime`)",
    "uxui_cli/lifecycle/": "write pipeline: stages, installs and checks the Runtime it writes (AD-21)",
    "uxui_cli/release/": "generator and Verify gói read the Framework source and the payload, not a project (AD-3)",
    "uxui_cli/_data/": "the payload itself",
}


def _runtime_path_uses(path: Path, rel: str) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=rel)
    hits: list[str] = []
    for node in ast.walk(tree):
        name = node.id if isinstance(node, ast.Name) else node.attr if isinstance(node, ast.Attribute) else None
        if isinstance(node, ast.ImportFrom):
            hits += [f"{rel}:{node.lineno}: imports {a.name}" for a in node.names if a.name in RUNTIME_PATH_NAMES]
        elif name in RUNTIME_PATH_NAMES:
            hits.append(f"{rel}:{node.lineno}: uses {name}")
        elif isinstance(node, (ast.BinOp, ast.Call)):
            consts = [n.value for n in ast.iter_child_nodes(node) if isinstance(n, ast.Constant) and isinstance(n.value, str)]
            if any(seg in c for c in consts for seg in RUNTIME_PATH_SEGMENTS):
                hits.append(f"{rel}:{node.lineno}: opens a path under {RUNTIME_PATH_SEGMENTS}")
    return hits


def test_story_3_3_ac6_no_module_outside_frameworkdata_opens_runtime_paths() -> None:
    found: list[str] = []
    for path in sorted((ROOT / "uxui_cli").rglob("*.py")):
        rel = path.relative_to(ROOT).as_posix()
        if "__pycache__" in rel or rel.startswith(tuple(EXEMPT)):
            continue
        found += _runtime_path_uses(path, rel)
    assert found == []


def test_story_3_3_ac6_frameworkdata_has_one_trust_function_and_never_imports_lifecycle() -> None:
    defs: dict[str, list[str]] = {}
    for path in sorted((ROOT / "uxui_cli/frameworkdata").glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                assert "lifecycle" not in (node.module or ""), path.name
            if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
                defs.setdefault(node.name, []).append(path.name)
    assert defs["runtime_trust"] == ["trust.py"] and defs["TrustCatalog"] == ["trust.py"]
    # A second catalog or grading function would carry one of these names; `lock._with_trust` only writes a Lock field.
    trust_defs = [n for n, files in defs.items() if ("catalog" in n.lower() or n.lower().endswith("runtime_trust"))
                  and files != ["trust.py"]]
    assert trust_defs == [], trust_defs
    catalogs = sorted(p.name for p in (ROOT / "uxui_cli/frameworkdata").glob("trust-catalog*.json"))
    assert catalogs == ["trust-catalog.json", "trust-catalog.schema.json"]
