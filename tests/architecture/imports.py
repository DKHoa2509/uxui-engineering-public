"""AST import graph of `uxui_cli/`, `tools/`, `tests/` and the AD-1 checker (Story 1.2a).

Every `import` statement is read, including imports inside function bodies, and so are
`importlib.import_module("...")` / `__import__("...")` calls with a string literal. A flat module name
(`import common`) that names a `tools/` script is an edge to that script from any file: package code
can reach `tools/` through `sys.path`. An import of a `uxui_cli` module that has no file (deleted
or renamed, Story 3.1) is an edge to `MISSING_TARGET` and always fails. Collection touches the file system; `check_edges` and `check_rules` work on strings only so tests can feed fakes.
"""
from __future__ import annotations

import ast
import re
from dataclasses import dataclass, field
from pathlib import Path

from uxui_cli.frameworkdata import is_built_payload_path

SCANNED_ROOTS = ("uxui_cli", "tools", "tests")
# Target of an import of a `uxui_cli` module that has no file (e.g. a module a story deleted; Story 3.1).
MISSING_TARGET = "<missing>"
_STORY_ID_RE = re.compile(r"^\d+\.\d+[a-z]?$")


@dataclass(frozen=True)
class Edge:
    src: str  # repo-relative POSIX path of the importing file
    tgt: str  # repo-relative POSIX path of the imported module file
    module: str  # dotted name of the imported module
    line: int


@dataclass(frozen=True)
class Rules:
    spine: dict[str, frozenset[str]]
    foundation: dict[str, frozenset[str]]
    child_barrels: dict[str, tuple[str, frozenset[str]]]
    aliases: dict[str, tuple[str, bool]]
    temp_edges: tuple[tuple[str, str, str], ...]
    temp_edges_must_be_empty: bool = False
    existing_files: frozenset[str] = field(default_factory=frozenset)


def _module_name(rel: str) -> str:
    parts = rel[:-3].split("/")
    return ".".join(parts[:-1] if parts[-1] == "__init__" else parts)


def _exists(path: Path) -> bool:
    # Exact-case match: macOS and Windows file systems would map `kernel.VERSION` to version.py.
    return path.is_file() and path.name in {c.name for c in path.parent.iterdir()}


def _resolve(root: Path, dotted: str, src_rel: str) -> str | None:
    """Repo-relative file of a dotted module name, or None for stdlib / third party."""
    parts = dotted.split(".")
    if parts[0] not in SCANNED_ROOTS:
        # tools/ scripts import each other as flat modules; from anywhere else a flat import of a
        # tools/ name only resolves through a sys.path edit, and it is still an import of tools/.
        if len(parts) == 1 and _exists(root / "tools" / f"{parts[0]}.py"):
            return f"tools/{parts[0]}.py"
        return None
    base = root.joinpath(*parts)
    if _exists(base / "__init__.py") and base.name in {c.name for c in base.parent.iterdir()}:
        return "/".join(parts) + "/__init__.py"
    if _exists(base.with_suffix(".py")):
        return "/".join(parts) + ".py"
    return None


def _bound_names(init: Path) -> set[str]:
    """Top-level names a package `__init__.py` binds (imports, assignments, defs)."""
    names: set[str] = set()
    for stmt in ast.parse(init.read_text(encoding="utf-8")).body:
        if isinstance(stmt, (ast.Import, ast.ImportFrom)):
            names.update((a.asname or a.name).split(".")[0] for a in stmt.names)
        elif isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.add(stmt.name)
        elif isinstance(stmt, (ast.Assign, ast.AnnAssign)):
            targets = stmt.targets if isinstance(stmt, ast.Assign) else [stmt.target]
            names.update(t.id for t in targets if isinstance(t, ast.Name))
    return names


def _missing(root: Path, rel: str, node: ast.AST) -> list[str]:
    """Dotted `uxui_cli` modules `node` imports that have no file: `import uxui_cli.gone`,
    `from uxui_cli.gone import x`, `from uxui_cli import gone` (name neither a module nor bound by the barrel)."""
    out: list[str] = []
    if isinstance(node, ast.Import):
        out = [a.name for a in node.names if a.name.split(".")[0] == "uxui_cli" and _resolve(root, a.name, rel) is None]
    elif isinstance(node, ast.ImportFrom) and node.level == 0 and (node.module or "").split(".")[0] == "uxui_cli":
        base = node.module or ""
        base_file = _resolve(root, base, rel)
        if base_file is None:
            return [base]
        if base_file.endswith("__init__.py"):
            bound = _bound_names(root / base_file)
            out = [f"{base}.{a.name}" for a in node.names
                   if a.name != "*" and a.name not in bound and _resolve(root, f"{base}.{a.name}", rel) is None]
    return out


def _targets(root: Path, rel: str, node: ast.AST) -> list[tuple[str, str]]:
    names: list[str] = []
    if isinstance(node, ast.Import):
        names = [a.name for a in node.names]
    elif isinstance(node, ast.ImportFrom):
        if node.level:
            pkg = _module_name(rel).split(".")
            if not rel.endswith("__init__.py"):
                pkg = pkg[:-1]
            pkg = pkg[: len(pkg) - (node.level - 1)]
            base = ".".join(pkg + ([node.module] if node.module else []))
        else:
            base = node.module or ""
        for alias in node.names:
            sub = f"{base}.{alias.name}" if alias.name != "*" else ""
            names.append(sub if sub and _resolve(root, sub, rel) else base)
    out: list[tuple[str, str]] = []
    for dotted in names:
        tgt = _resolve(root, dotted, rel)
        if tgt is not None:
            out.append((dotted, tgt))
    return out


# Call forms that import a module named by their first argument.
_DYNAMIC_IMPORT_FUNCS = frozenset({"import_module", "__import__"})


def _dynamic_import(node: ast.Call, funcs: frozenset[str]) -> ast.Import | ast.ImportFrom | None:
    """`importlib.import_module("a.b")`, `import_module(".b", package=...)`, `__import__("a")` as an import node."""
    f = node.func
    name = f.attr if isinstance(f, ast.Attribute) else f.id if isinstance(f, ast.Name) else None
    if name not in funcs or not node.args:
        return None
    arg = node.args[0]
    if not (isinstance(arg, ast.Constant) and isinstance(arg.value, str) and arg.value.strip(".")):
        return None
    dotted = arg.value
    level = len(dotted) - len(dotted.lstrip("."))
    if level:
        mod, _, leaf = dotted[level:].rpartition(".")
        return ast.ImportFrom(module=mod or None, names=[ast.alias(name=leaf)], level=level, lineno=node.lineno)
    return ast.Import(names=[ast.alias(name=dotted)], lineno=node.lineno)


def edges_of_source(root: Path, rel: str, source: str) -> list[Edge]:
    """Import edges of one file whose repo-relative path is `rel` (tests feed synthetic sources)."""
    edges: list[Edge] = []
    tree = ast.parse(source, filename=rel)
    funcs = _DYNAMIC_IMPORT_FUNCS | {  # `from importlib import import_module as im`
        a.asname for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module == "importlib"
        for a in n.names if a.name == "import_module" and a.asname
    }
    for node in ast.walk(tree):
        imp = _dynamic_import(node, funcs) if isinstance(node, ast.Call) else node
        if isinstance(imp, (ast.Import, ast.ImportFrom)):
            for dotted, tgt in _targets(root, rel, imp):
                if tgt != rel:
                    edges.append(Edge(rel, tgt, dotted, imp.lineno))
            edges.extend(Edge(rel, MISSING_TARGET, dotted, imp.lineno) for dotted in _missing(root, rel, imp))
    return edges


def collect_edges(root: Path) -> list[Edge]:
    edges: list[Edge] = []
    for top in SCANNED_ROOTS:
        for path in sorted((root / top).rglob("*.py")):
            rel = path.relative_to(root).as_posix()
            # Built payload (`uxui_cli/_data`, Story 1.6a) is data shipped to consumers, not CLI code.
            if "__pycache__" in rel or "/fake-consumer/" in rel or is_built_payload_path(rel):
                continue
            edges.extend(edges_of_source(root, rel, path.read_text(encoding="utf-8")))
    return edges


def classify(rel: str, module: str, rules: Rules) -> tuple[str, str]:
    """(node, kind) of a module file. kind: barrel | alias | child | deep | tools | tests | unmapped."""
    if rel.startswith("tools/"):
        return "tools", "tools"
    if rel.startswith("tests/"):
        return "tests", "tests"
    if rel in rules.aliases:
        return rules.aliases[rel][0], "alias"
    parts = rel.split("/")
    if len(parts) == 2:
        return rel, "unmapped"
    pkg = parts[1]
    if len(parts) == 3 and parts[2] == "__init__.py":
        return pkg, "barrel"
    if module in rules.child_barrels:
        return rules.child_barrels[module][0], "child"
    return pkg, "deep"


def _src_node(rel: str, rules: Rules) -> str:
    node, _ = classify(rel, _module_name(rel) if rel.endswith(".py") else rel, rules)
    return node


def _same_package(src: str, tgt: str) -> bool:
    s, t = src.split("/"), tgt.split("/")
    return s[0] == t[0] == "uxui_cli" and len(s) > 2 and len(t) > 2 and s[1] == t[1]


def _node_allowed(src: str, tgt: str, rules: Rules) -> bool:
    if src == tgt:
        return True
    if src in rules.foundation:
        return tgt in rules.foundation[src]
    if tgt in rules.foundation:
        return True
    return tgt in rules.spine.get(src, frozenset())


def check_edges(edges: list[Edge], rules: Rules) -> list[str]:
    temp = {(s, t) for s, t, _ in rules.temp_edges}
    errors: list[str] = []
    for e in edges:
        where = f"{e.src}:{e.line} -> {e.module}"
        if e.tgt == MISSING_TARGET:
            errors.append(f"{where}: imported module does not exist (deleted or renamed); import its barrel")
            continue
        src_node = _src_node(e.src, rules)
        tgt_node, kind = classify(e.tgt, e.module, rules)
        if kind == "tests" or (kind == "tools" and src_node == "tools"):
            continue  # tests and tools import their own helpers freely
        if kind == "tools":
            if src_node != "tests":
                errors.append(f"{where}: package code must never import tools/")
            continue
        if kind == "unmapped":
            errors.append(f"{where}: flat module missing from the alias table")
            continue
        if _same_package(e.src, e.tgt):
            continue
        if kind == "deep":
            errors.append(f"{where}: deep import into {tgt_node}; import its barrel")
            continue
        if src_node == "tests":
            continue
        if kind == "child":
            allowed = rules.child_barrels[e.module][1]
            if src_node not in allowed:
                errors.append(f"{where}: child barrel importable only from {sorted(allowed)}")
            continue
        if not _node_allowed(src_node, tgt_node, rules) and (e.src, e.tgt) not in temp:
            errors.append(f"{where}: edge {src_node} -> {tgt_node} is not in the AD-1 diagram")
    return errors


def check_rules(edges: list[Edge], rules: Rules) -> list[str]:
    """Bookkeeping of the alias table and the temporary edge list."""
    errors: list[str] = []
    present = {(e.src, e.tgt) for e in edges}
    for src, tgt, story in rules.temp_edges:
        if not _STORY_ID_RE.fullmatch(story or ""):
            errors.append(f"temporary edge {src} -> {tgt} has no story ID")
        if (src, tgt) not in present:
            errors.append(f"temporary edge {src} -> {tgt} no longer appears in code; remove it")
    if rules.temp_edges_must_be_empty and rules.temp_edges:
        errors.append(f"VERSION reached R1 release but {len(rules.temp_edges)} temporary edges remain")
    for rel in rules.aliases:
        if rel not in rules.existing_files:
            errors.append(f"alias entry {rel} names a deleted module; remove it")
    return errors


def shell_errors(rel: str, source: str, node: str) -> list[str]:
    """A shell may hold a docstring, `from __future__`, re-exports from the node barrel, `__all__`."""
    barrel_rel = {f".{node}", f"uxui_cli.{node}"}
    errors: list[str] = []
    for i, stmt in enumerate(ast.parse(source).body):
        if i == 0 and isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Constant):
            continue
        if isinstance(stmt, ast.ImportFrom):
            name = ("." * stmt.level) + (stmt.module or "")
            if name == "__future__" or name in barrel_rel:
                continue
        if isinstance(stmt, ast.Assign) and [getattr(t, "id", None) for t in stmt.targets] == ["__all__"]:
            continue
        errors.append(f"{rel}:{stmt.lineno}: shell holds more than re-exports from the {node} barrel")
    return errors
