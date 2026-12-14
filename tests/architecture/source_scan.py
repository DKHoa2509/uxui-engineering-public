"""AST scans of `uxui_cli/` for AD-2/AD-5 invariants (Story 1.2a).

- `git` subprocesses: only `kernel.git` may start them.
- Exit codes: only `kernel` may name or return one.
- Reason code literals: every code the package can emit is a member of the kernel enum.
"""
from __future__ import annotations

import ast

_SUBPROCESS_FUNCS = frozenset({"run", "Popen", "call", "check_call", "check_output", "getoutput", "getstatusoutput"})
# `os` functions that start a process (`exec*` / `spawn*` matched by prefix).
_OS_PROCESS_FUNCS = frozenset({"system", "popen"})
_OS_PROCESS_PREFIXES = ("exec", "spawn", "posix_spawn")
_ASYNC_PROCESS_FUNCS = frozenset({"create_subprocess_exec", "create_subprocess_shell"})
_GIT_EXES = ("git", "git.exe")
# Functions whose int return value is a process exit code.
_EXIT_FUNC_NAMES = ("main", "serve")
# Calls that end the process with their argument as exit code (`exit`/`quit` builtins, `os._exit`).
_EXIT_CALL_NAMES = frozenset({"exit", "quit", "_exit", "SystemExit"})


def _module_aliases(tree: ast.AST, module: str) -> set[str]:
    """Local names bound to `module` (`import subprocess as sp` -> {"sp"})."""
    names = {module}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(a.asname or a.name for a in node.names if a.name == module)
    return names


def _imported_names(tree: ast.AST, module: str, wanted: frozenset[str] | None = None) -> set[str]:
    """Local names of `from module import x [as y]` (any x when `wanted` is None)."""
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module == module:
            names.update(a.asname or a.name for a in node.names if wanted is None or a.name in wanted)
    return names


def _is_process_call(call: ast.Call, mods: dict[str, set[str]], direct: set[str]) -> bool:
    """A call that starts a process: subprocess.*, os.system/popen/exec*/spawn*, asyncio subprocesses."""
    f = call.func
    if isinstance(f, ast.Name):
        return f.id in direct
    if not (isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name)):
        return False
    owner = f.value.id
    if owner in mods["subprocess"]:
        return f.attr in _SUBPROCESS_FUNCS
    if owner in mods["os"]:
        return f.attr in _OS_PROCESS_FUNCS or f.attr.startswith(_OS_PROCESS_PREFIXES)
    return owner in mods["asyncio"] and f.attr in _ASYNC_PROCESS_FUNCS


def _is_git_word(text: str) -> bool:
    words = text.strip().split()
    exe = words[0].replace("\\", "/").rsplit("/", 1)[-1].lower() if words else ""
    return exe.strip("\"'") in _GIT_EXES


def _is_git_argv(node: ast.AST) -> bool:
    """A list/tuple literal whose first element is the string `git` (or a path to it)."""
    if not isinstance(node, (ast.List, ast.Tuple)) or not node.elts:
        return False
    first = node.elts[0]
    return isinstance(first, ast.Constant) and isinstance(first.value, str) and _is_git_word(first.value)


def git_subprocess_calls(source: str) -> list[int]:
    """Line numbers that build or start a `git` process outside `kernel.git`.

    Any argv literal starting with `git` counts, wherever it is (argv kept in a variable is still
    an argv), and so does a process call (any `subprocess` alias, `os.system`/`popen`/`exec*`/
    `spawn*`, asyncio subprocesses) whose first argument holds a command string starting with `git`.
    """
    tree = ast.parse(source)
    mods = {m: _module_aliases(tree, m) for m in ("subprocess", "os", "asyncio")}
    direct = (_imported_names(tree, "subprocess", _SUBPROCESS_FUNCS) | _imported_names(tree, "asyncio", _ASYNC_PROCESS_FUNCS)
              | {n for n in _imported_names(tree, "os") if n in _OS_PROCESS_FUNCS or n.startswith(_OS_PROCESS_PREFIXES)})
    lines: set[int] = set()
    for n in ast.walk(tree):
        if _is_git_argv(n):
            lines.add(n.lineno)
        elif isinstance(n, ast.Call) and n.args and _is_process_call(n, mods, direct):
            # `os.spawn*(mode, file, ...)` names the program in its second argument.
            spawn = "spawn" in ast.unparse(n.func)
            command = n.args[1] if spawn and len(n.args) > 1 else n.args[0]
            if any(isinstance(c, ast.Constant) and isinstance(c.value, str) and _is_git_word(c.value) for c in ast.walk(command)):
                lines.add(n.lineno)
    return sorted(lines)


def shell_true_calls(source: str) -> list[int]:
    return [
        n.lineno
        for n in ast.walk(ast.parse(source))
        if isinstance(n, ast.Call)
        and any(k.arg == "shell" and not (isinstance(k.value, ast.Constant) and k.value.value is False) for k in n.keywords)
    ]


def _int_const(node: ast.AST | None) -> bool:
    if isinstance(node, ast.Constant):
        return isinstance(node.value, int) and not isinstance(node.value, bool)
    if isinstance(node, ast.IfExp):
        return _int_const(node.body) or _int_const(node.orelse)
    return False


def self_exit_codes(source: str) -> list[str]:
    """Places where non-kernel code decides an exit code itself instead of `kernel.exit_code`."""
    tree = ast.parse(source)
    exit_aliases = _imported_names(tree, "sys", frozenset({"exit"})) | _imported_names(tree, "os", frozenset({"_exit"}))
    found: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Raise) and isinstance(node.exc, ast.Name) and node.exc.id == "SystemExit":
            found.append(f"{node.lineno}: raises SystemExit without kernel.exit_code")
        elif isinstance(node, ast.Name) and node.id.startswith("EXIT_"):
            found.append(f"{node.lineno}: names {node.id}")
        elif isinstance(node, ast.alias) and node.name.startswith("EXIT_"):
            found.append(f"{node.lineno}: imports {node.name}")
        elif isinstance(node, ast.Call):
            for k in node.keywords:
                if k.arg == "exit_code":
                    found.append(f"{node.lineno}: passes exit_code=")
            f = node.func
            name = f.attr if isinstance(f, ast.Attribute) else f.id if isinstance(f, ast.Name) else None
            if (name in _EXIT_CALL_NAMES or name in exit_aliases) and node.args and _int_const(node.args[0]):
                found.append(f"{node.lineno}: exits with a literal code")
        elif isinstance(node, ast.ClassDef):
            for stmt in node.body:
                targets = stmt.targets if isinstance(stmt, ast.Assign) else [getattr(stmt, "target", None)]
                if any(isinstance(t, ast.Name) and t.id == "exit_code" for t in targets):
                    found.append(f"{stmt.lineno}: class {node.name} declares exit_code")
        elif isinstance(node, ast.Dict):
            for k, v in zip(node.keys, node.values):
                if isinstance(k, ast.Constant) and k.value == "exitCode" and _int_const(v):
                    found.append(f"{node.lineno}: literal exitCode")
        elif isinstance(node, ast.FunctionDef) and node.name.startswith(_EXIT_FUNC_NAMES):
            for sub in ast.walk(node):
                if isinstance(sub, ast.Return) and _int_const(sub.value):
                    found.append(f"{sub.lineno}: {node.name} returns a literal exit code")
    return found


def reason_code_literals(source: str) -> list[tuple[int, str]]:
    """Reason code strings: `reason_code=`, class `reason_code = ...`, `reasonCode` and `code` dict values."""
    out: list[tuple[int, str]] = []

    def take(node: ast.AST | None, line: int) -> None:
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            out.append((line, node.value))

    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Call):
            for k in node.keywords:
                if k.arg == "reason_code":
                    take(k.value, node.lineno)
        elif isinstance(node, ast.ClassDef):
            for stmt in node.body:
                if isinstance(stmt, (ast.Assign, ast.AnnAssign)):
                    targets = stmt.targets if isinstance(stmt, ast.Assign) else [stmt.target]
                    if any(isinstance(t, ast.Name) and t.id == "reason_code" for t in targets):
                        take(stmt.value, stmt.lineno)
        elif isinstance(node, ast.Dict):
            for k, v in zip(node.keys, node.values):
                if isinstance(k, ast.Constant) and k.value in ("reasonCode", "code"):
                    take(v, node.lineno)
    return out
