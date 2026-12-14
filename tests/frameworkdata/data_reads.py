"""AST scan: who names the bundled data package `uxui_cli/_data` (Story 1.6a, AD-3).

Only `uxui_cli/frameworkdata` may read `_data`. A module "reads" it when it imports `uxui_cli._data`
(absolute or relative) or holds a string constant that is a path or dotted name with a `_data`
segment. Docstrings are prose, not reads, and are skipped.
"""
from __future__ import annotations

import ast
import re
from pathlib import Path

# A `_data` segment of a POSIX/Windows path or a dotted module name.
_DATA_SEGMENT_RE = re.compile(r"(?:^|[/\\.])_data(?:$|[/\\.])")
# The one package allowed to read `_data`, plus the data package itself (its marker docstring).
ALLOWED_PREFIXES = ("uxui_cli/frameworkdata/", "uxui_cli/_data/")
SCANNED_ROOTS = ("uxui_cli", "tools")


def _docstring_ids(tree: ast.AST) -> set[int]:
    out: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.body:
            first = node.body[0]
            if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and isinstance(first.value.value, str):
                out.add(id(first.value))
    return out


def data_reads(source: str, rel: str) -> list[str]:
    """`rel:line: ...` for every import of `_data` or string naming a `_data` path in `source`."""
    tree = ast.parse(source, filename=rel)
    docs = _docstring_ids(tree)
    found: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names = [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            names = [f"{node.module or ''}.{a.name}" for a in node.names] + [node.module or ""]
        elif isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docs:
            names = [node.value]
        else:
            continue
        hits = [n for n in names if n == "_data" or _DATA_SEGMENT_RE.search(n)]
        if hits:
            found.append(f"{rel}:{node.lineno}: names the bundled data package ({hits[0]!r})")
    return found


def repo_data_reads(root: Path) -> list[str]:
    out: list[str] = []
    for top in SCANNED_ROOTS:
        for path in sorted((root / top).rglob("*.py")):
            rel = path.relative_to(root).as_posix()
            if "__pycache__" in rel or rel.startswith(ALLOWED_PREFIXES):
                continue
            out.extend(data_reads(path.read_text(encoding="utf-8"), rel))
    return out


# Story 1.6b (AD-3, AD-4): Framework data is read through `frameworkdata` functions, never by joining
# paths onto `kernel.FRAMEWORK_ROOT`. Only the package that defines it, the data gate and the
# re-export shell `uxui_cli/constants.py` may name it.
FRAMEWORK_ROOT_NAME = "FRAMEWORK_ROOT"
FRAMEWORK_ROOT_ALLOWED = ("uxui_cli/kernel/", "uxui_cli/frameworkdata/", "uxui_cli/_data/", "uxui_cli/constants.py")


def framework_root_uses(source: str, rel: str) -> list[str]:
    """`rel:line: ...` for every import, name or attribute `FRAMEWORK_ROOT` in `source` (prose is skipped)."""
    found: list[str] = []
    for node in ast.walk(ast.parse(source, filename=rel)):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            hit = any(a.name.split(".")[-1] == FRAMEWORK_ROOT_NAME for a in node.names)
        elif isinstance(node, ast.Name):
            hit = node.id == FRAMEWORK_ROOT_NAME
        elif isinstance(node, ast.Attribute):
            hit = node.attr == FRAMEWORK_ROOT_NAME
        else:
            continue
        if hit:
            found.append(f"{rel}:{node.lineno}: uses {FRAMEWORK_ROOT_NAME}; read Framework data through frameworkdata")
    return found


def repo_framework_root_uses(root: Path) -> list[str]:
    out: list[str] = []
    for top in SCANNED_ROOTS:
        for path in sorted((root / top).rglob("*.py")):
            rel = path.relative_to(root).as_posix()
            if "__pycache__" in rel or rel.startswith(FRAMEWORK_ROOT_ALLOWED):
                continue
            out.extend(framework_root_uses(path.read_text(encoding="utf-8"), rel))
    return out
