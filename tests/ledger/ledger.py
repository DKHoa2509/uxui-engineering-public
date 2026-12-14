"""Ledger validation: JSON Schema, byte format and structural rules against collected tests (AD-19).

Every function returns a list of error strings; an empty list means the ledger is valid.
"""
from __future__ import annotations

import ast
import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Iterable

from jsonschema import Draft202012Validator

from .constants import (
    BASELINE_COMMIT,
    COLLECT_TIMEOUT_SEC,
    FINDING_ID_RE,
    MINIMUM_RELEASE,
    PROOF_BASELINE,
    PROOF_POST_FIX,
    SCHEMA_PATH,
    normalize_name,
)
from .store import LedgerFormatError, entries, format_errors, parse_ledger_bytes

ALLOWED_CLI_MODULE = "uxui_cli.main"


def node_function_name(node_id: str) -> str:
    """Function name of a pytest node id, without parametrization."""
    return node_id.rsplit("::", 1)[-1].split("[", 1)[0]


def schema_errors(data: dict[str, Any], schema_path: Path = SCHEMA_PATH) -> list[str]:
    schema = json.loads(Path(schema_path).read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema)
    return [
        f"schema: {'/'.join(map(str, e.path)) or '<root>'}: {e.message}"
        for e in sorted(validator.iter_errors(data), key=lambda e: list(map(str, e.path)))
    ]


def load_and_validate(path: Path) -> tuple[dict[str, Any], list[str]]:
    raw = Path(path).read_bytes()
    try:
        data = parse_ledger_bytes(raw)
    except LedgerFormatError as exc:
        return {}, [f"ledger format: {exc}"]
    errors = format_errors(raw, data) + schema_errors(data)
    if data.get("baselineCommit") != BASELINE_COMMIT:
        errors.append(f"baselineCommit must be {BASELINE_COMMIT}, got {data.get('baselineCommit')!r}")
    return data, errors


def collect_node_ids(repo_root: Path, tests_rel: str = "tests", marker: str | None = None) -> list[str]:
    """Node ids from `pytest --collect-only -q` (only `-m marker` when given), current interpreter, from repo_root."""
    select = ["-m", marker] if marker else []
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider", *select, tests_rel],
        cwd=str(repo_root),
        capture_output=True,
        encoding="utf-8",
        timeout=COLLECT_TIMEOUT_SEC,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"pytest --collect-only failed (exit {proc.returncode}):\n{proc.stdout}\n{proc.stderr}")
    return sorted({line.strip() for line in proc.stdout.splitlines() if "::" in line})


def _dynamic_import_target(call: ast.Call) -> str | None:
    """Module named by `importlib.import_module("m")` / `import_module("m")` / `__import__("m")`, else None."""
    func = call.func
    name = func.attr if isinstance(func, ast.Attribute) else func.id if isinstance(func, ast.Name) else ""
    if name not in ("import_module", "__import__") or not call.args:
        return None
    first = call.args[0]
    return first.value if isinstance(first, ast.Constant) and isinstance(first.value, str) else None


def _forbidden_imports(module_path: Path) -> list[str]:
    tree = ast.parse(module_path.read_text(encoding="utf-8"), filename=str(module_path))
    bad: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.split(".")[0] == "uxui_cli" and alias.name != ALLOWED_CLI_MODULE:
                    bad.append(alias.name)
        elif isinstance(node, ast.Call) and _dynamic_import_target(node) is not None:
            target = _dynamic_import_target(node) or ""
            if target.split(".")[0] == "uxui_cli" and target != ALLOWED_CLI_MODULE:
                bad.append(target)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            if node.module == "uxui_cli":
                bad.extend(f"uxui_cli.{a.name}" for a in node.names if a.name != "main")
            elif node.module.split(".")[0] == "uxui_cli" and node.module != ALLOWED_CLI_MODULE:
                bad.append(node.module)
    return sorted(set(bad))


def entry_tests(entry: dict[str, Any]) -> list[str]:
    """`tests` (proof tests) and `fixTests` (post-fix tests on PR code) of one entry."""
    return list(entry.get("tests") or []) + list(entry.get("fixTests") or [])


def _entry_test_errors(entry_id: str, entry: dict[str, Any], collected: set[str], root: Path) -> list[str]:
    errors: list[str] = []
    tests = entry.get("tests") or []
    if entry.get("status") == "closed" and not tests:
        errors.append(f"{entry_id}: closed entry has no tests")
    if entry.get("status") != "closed" and entry.get("fixTests"):
        errors.append(f"{entry_id}: open entry lists fixTests")
    if entry.get("proof") == PROOF_POST_FIX and not str(entry.get("proofReason") or "").strip():
        errors.append(f"{entry_id}: post-fix-only entry has no proofReason")
    wanted = normalize_name(entry_id)
    for node_id in entry_tests(entry):
        if node_id not in collected:
            errors.append(f"{entry_id}: test {node_id} is not in pytest --collect-only output")
        if wanted not in normalize_name(node_function_name(node_id)):
            errors.append(f"{entry_id}: test {node_id} name does not contain the entry ID")
        if entry.get("proof") == PROOF_BASELINE and node_id in tests:
            module = root / node_id.split("::", 1)[0]
            if module.is_file():
                for name in _forbidden_imports(module):
                    errors.append(
                        f"{entry_id}: baseline-cli test {node_id} imports {name}; only {ALLOWED_CLI_MODULE} is allowed"
                    )
    return errors


def finding_ids_in_name(name: str) -> list[str]:
    return [f"{m.group(1).upper()}-{m.group(2)}" for m in FINDING_ID_RE.finditer(name.lower())]


def structure_errors(data: dict[str, Any], collected: Iterable[str], root: Path) -> list[str]:
    """Structural rules of Story 1.1; `root` is the directory node ids are relative to."""
    collected_set = set(collected)
    ents = entries(data)
    errors = [f"{i}: minimum-set ID missing from ledger" for i in sorted(MINIMUM_RELEASE) if i not in ents]
    for entry_id in sorted(ents):
        errors.extend(_entry_test_errors(entry_id, ents[entry_id], collected_set, Path(root)))
    listed = {(i, t) for i, e in ents.items() for t in entry_tests(e)}
    for node_id in sorted(collected_set):
        for found in finding_ids_in_name(node_function_name(node_id)):
            if (found, node_id) not in listed:
                errors.append(f"{found}: test {node_id} carries the finding ID but is not listed in the ledger entry")
    return errors
