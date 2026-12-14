"""AST scan: tests must not find `uxui` on PATH nor spawn a process whose argv[0] is "uxui" (AD-19)."""
from __future__ import annotations

import ast
from pathlib import Path

_CLI_NAME = "uxui"
# subprocess / os entry points whose first positional argument (or args=) is the argv.
_SPAWN_FUNCS = frozenset(
    {"run", "Popen", "call", "check_call", "check_output", "getoutput", "getstatusoutput", "system", "popen"}
    | {"execv", "execve", "execvp", "execvpe", "execl", "execle", "execlp", "execlpe", "spawnv", "spawnvp"}
)
_SPAWN_MODULES = frozenset({"subprocess", "os", "asyncio"})
_ASYNC_SPAWN = frozenset({"create_subprocess_exec", "create_subprocess_shell"})


def _func_name(node: ast.Call) -> tuple[str | None, str | None]:
    func = node.func
    if isinstance(func, ast.Attribute):
        owner = func.value.id if isinstance(func.value, ast.Name) else None
        return owner, func.attr
    if isinstance(func, ast.Name):
        return None, func.id
    return None, None


def _is_cli_string(node: ast.AST) -> bool:
    if not (isinstance(node, ast.Constant) and isinstance(node.value, str)):
        return False
    first = node.value.strip().split(" ", 1)[0] if node.value.strip() else ""
    return first == _CLI_NAME


def _argv_head(node: ast.Call) -> ast.AST | None:
    target = node.args[0] if node.args else next((k.value for k in node.keywords if k.arg == "args"), None)
    if isinstance(target, (ast.List, ast.Tuple)) and target.elts:
        return target.elts[0]
    return target


def scan_source(source: str, filename: str = "<string>") -> list[str]:
    """Violations in one Python source as 'file:line: message' strings."""
    out: list[str] = []
    for node in ast.walk(ast.parse(source, filename=filename)):
        if not isinstance(node, ast.Call):
            continue
        owner, name = _func_name(node)
        if name == "which" and node.args and _is_cli_string(node.args[0]):
            out.append(f"{filename}:{node.lineno}: shutil.which(\"uxui\") looks the CLI up on PATH")
            continue
        spawn = (owner in _SPAWN_MODULES and name in _SPAWN_FUNCS | _ASYNC_SPAWN) or (owner is None and name in _SPAWN_FUNCS | _ASYNC_SPAWN)
        if spawn:
            head = _argv_head(node)
            if head is not None and _is_cli_string(head):
                out.append(f"{filename}:{node.lineno}: process spawned with argv[0] \"uxui\"; use tests.ledger.cli.run_cli")
    return out


def scan_tree(root: Path) -> list[str]:
    violations: list[str] = []
    for path in sorted(Path(root).rglob("*.py")):
        if "__pycache__" in path.parts:
            continue
        violations.extend(scan_source(path.read_text(encoding="utf-8"), str(path)))
    return violations
