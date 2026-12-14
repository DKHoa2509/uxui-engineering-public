"""Source of the `lifecycle` package for structural checks written against the flat alpha.1 module.

Story 2.1c turned `uxui_cli/lifecycle.py` and `uxui_cli/ownership.py` into the package `uxui_cli/lifecycle/`.
Checks of Stories 1.6b, 2.1a and 2.1b keep their meaning when they read every file of the package:
`lifecycle_module()` joins the top-level statements of all files into one AST module.
"""
from __future__ import annotations

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LIFECYCLE_DIR = ROOT / "uxui_cli" / "lifecycle"


def lifecycle_files() -> list[Path]:
    return sorted(p for p in LIFECYCLE_DIR.rglob("*.py") if "__pycache__" not in p.parts)


def lifecycle_text() -> str:
    return "\n".join(p.read_text(encoding="utf-8") for p in lifecycle_files())


def lifecycle_module() -> ast.Module:
    body = [stmt for p in lifecycle_files() for stmt in ast.parse(p.read_text(encoding="utf-8")).body]
    return ast.Module(body=body, type_ignores=[])


def imported_from_barrel(tree: ast.AST, package: str) -> set[str]:
    """Names imported by relative imports of `package` (`from ..frameworkdata import x` in the package)."""
    return {
        a.name for n in ast.walk(tree)
        if isinstance(n, ast.ImportFrom) and n.module == package and n.level >= 1 for a in n.names
    }
