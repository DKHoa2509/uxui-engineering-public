"""Story 8.6 (FR-28; AD-2, AD-5, AD-23): what `doctor` reports about running the `uxui` CLI from the Consumer repo.

- `cli_resolution`: walks `hosts.CLI_RESOLUTION_ORDER` with the file system only (exists, executable, real path,
  `kernel.check_cli_location`) and never starts a candidate.
- `mcp_server_findings`: reads, never runs, every Host MCP config `hosts.HOST_MCP_CONFIG_FILES` lists.
- `host_probes`: the alpha.1 Host CLI version probes, now through `kernel.host_version` and never for an executable
  inside the project.
A finding only names `CLI_NOT_RESOLVABLE`; its status and exit code never apply to `doctor` (AD-5).
"""
from __future__ import annotations

import os
import shutil
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from ..hosts import (CLI_RESOLUTION_ORDER, HOST_CLI_COMMANDS, HOST_MCP_CONFIG_FILES, LAUNCHER_MARK, LAUNCHER_MARK_SCAN_BYTES,
                     UXUI_BIN_ENV, McpServerDecl, cli_candidates, cli_resolution_text, mcp_server_decls)
from ..kernel import INSIDE_PROJECT, UxuiError, check_cli_location, host_version, project_roots

CLI_NOT_RESOLVABLE = "CLI_NOT_RESOLVABLE"
SEVERITY = "P0"  # the first step of every Skill cannot run
DETAIL_NOT_FOUND = "not-found"
DETAIL_MCP_INSIDE = "mcp-server-inside-project"
# A Host MCP config that is a symlink to a file outside the project roots, or one that cannot be read (review fix).
DETAIL_MCP_CONFIG_EXTERNAL = "mcp-config-symlink-external"
# `outcome` of each step in `cliResolution.tried`.
OUTCOME_NOT_SET, OUTCOME_NOT_FOUND, OUTCOME_RESOLVED = "not-set", "not-found", "resolved"
PATH_ENV = "PATH"
# A directory argument counts as code only when Python could run it (`python dir`).
PY_DIR_ENTRY = "__main__.py"


def _executable(path: str) -> bool:
    return os.path.isfile(path) and os.access(path, os.X_OK)


def _is_launcher(path: str) -> bool:
    """A Claude Code launcher (the mark in its first bytes): never a CLI, as the launcher itself decides."""
    try:
        with open(path, "rb") as fh:
            return LAUNCHER_MARK.encode("ascii") in fh.read(LAUNCHER_MARK_SCAN_BYTES)
    except OSError:
        return False


def cli_resolution(root: Path, env: Mapping[str, str], home: str, *, windows: bool) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """(`cliResolution` of the Envelope, `CLI_NOT_RESOLVABLE` findings)."""
    tried = {s.step: OUTCOME_NOT_FOUND for s in CLI_RESOLUTION_ORDER}
    if not env.get(UXUI_BIN_ENV):
        tried[CLI_RESOLUTION_ORDER[0].step] = OUTCOME_NOT_SET
    skipped: list[dict[str, str]] = []
    resolved: dict[str, str] | None = None
    for cand in cli_candidates(env, home, windows=windows):
        if not _executable(cand.path) or _is_launcher(cand.path):
            continue
        loc = check_cli_location(Path(cand.path), root)
        if loc.refused:
            skipped.append({"step": cand.step, "path": cand.path, "realPath": str(loc.real_path)})
            if tried[cand.step] == OUTCOME_NOT_FOUND:
                tried[cand.step] = INSIDE_PROJECT
            continue
        resolved = {"step": cand.step, "path": cand.path, "realPath": str(loc.real_path)}
        if loc.ignored_dir is not None:
            resolved["ignoredDirectory"] = loc.ignored_dir
        tried[cand.step] = OUTCOME_RESOLVED
        break
    steps = [{"step": s.step, "description": s.description, "outcome": tried[s.step]} for s in CLI_RESOLUTION_ORDER]
    findings = [{"severity": SEVERITY, "code": CLI_NOT_RESOLVABLE, "detail": INSIDE_PROJECT, **s,
                 "message": f"Skipped uxui CLI candidate {s['path']} (step {s['step']}): its real path {s['realPath']} "
                            "lies inside the project or its git root; it is never started"} for s in skipped]
    if resolved is None:
        findings.append({"severity": SEVERITY, "code": CLI_NOT_RESOLVABLE, "detail": DETAIL_NOT_FOUND, "tried": steps,
                         "message": f"No uxui CLI outside the project resolves. Tried in order: {cli_resolution_text()}"})
    return {"order": [s.step for s in CLI_RESOLUTION_ORDER], "resolved": resolved, "tried": steps,
            "skipped": skipped}, findings


def _on_path(command: str, root: Path, env: Mapping[str, str]) -> str | None:
    """What a Host started in `root` runs for `command`: a path relative to `root`, or the first PATH match."""
    if os.sep in command or "/" in command:
        path = command if os.path.isabs(command) else str(root / command)
        return path if os.path.exists(path) else None
    for d in env.get(PATH_ENV, "").split(os.pathsep):
        base = Path(d) if d and os.path.isabs(d) else root / d
        if _executable(str(base / command)):
            return str(base / command)
    return None


def _code_paths(decl: McpServerDecl, root: Path, env: Mapping[str, str]) -> list[str]:
    command = _on_path(decl.command, root, env)
    paths = [command] if command is not None else []
    for arg in decl.args:
        p = Path(arg) if os.path.isabs(arg) else root / arg
        if p.is_file() or (p.is_dir() and (p / PY_DIR_ENTRY).is_file()):
            paths.append(str(p))
    return paths


def _external_config(host: str, rel: str, target: str) -> dict[str, Any]:
    return {"severity": SEVERITY, "code": CLI_NOT_RESOLVABLE, "detail": DETAIL_MCP_CONFIG_EXTERNAL, "host": host,
            "configFile": rel, "target": target,
            "message": f"MCP config {rel} ({host}) is a symlink to {target}, outside the project or unreadable; "
                       "doctor cannot check the MCP servers the Host would start from it"}


def _symlink_target(cfg: Path, roots: tuple[Path, ...]) -> tuple[Path | None, str]:
    """(real file to parse, or None when the symlink leaves `roots`, is dangling or loops; its text for findings)."""
    try:
        real = cfg.resolve(strict=True)
    except (OSError, RuntimeError):
        return None, os.path.realpath(cfg)
    inside = any(real.is_relative_to(r) for r in roots)
    return (real if inside and real.is_file() else None), str(real)


def _linked(cfg: Path, root: Path, rel: str) -> bool:
    """The config file, or a directory on its way (`.codex/` -> elsewhere), is a symlink."""
    if cfg.is_symlink():
        return True
    try:
        return cfg.exists() and cfg.resolve() != root.resolve() / rel
    except (OSError, RuntimeError):
        return True


def mcp_server_findings(root: Path, env: Mapping[str, str]) -> list[dict[str, Any]]:
    """A finding per declared MCP server whose command or a path argument resolves into the project or its git root
    (same rule and exception as the launcher). Read only; a config that does not parse is left to its Host.
    A config that is a symlink is followed when its target lies inside the project roots; any other symlink gets
    a `mcp-config-symlink-external` finding (a repo cannot hide a server behind it)."""
    findings: list[dict[str, Any]] = []
    roots: tuple[Path, ...] | None = None
    for host, rels in HOST_MCP_CONFIG_FILES.items():
        for rel in rels:
            cfg = root / rel
            if _linked(cfg, root, rel):
                roots = roots if roots is not None else project_roots(root)[0]
                target, shown = _symlink_target(cfg, roots)
                if target is None:
                    findings.append(_external_config(host, rel, shown))
                    continue
                cfg = target
            elif not cfg.is_file():
                continue
            try:
                decls = mcp_server_decls(host, rel, cfg.read_text(encoding="utf-8"))
            except (ValueError, UnicodeDecodeError, OSError):
                continue
            for d in decls:
                inside = [str(loc.real_path) for p in _code_paths(d, root, env)
                          if (loc := check_cli_location(Path(p), root)).refused]
                if inside:
                    findings.append({"severity": SEVERITY, "code": CLI_NOT_RESOLVABLE, "detail": DETAIL_MCP_INSIDE,
                                     "host": host, "configFile": rel, "server": d.name, "paths": inside,
                                     "message": f"MCP server '{d.name}' of {rel} ({host}) runs code inside the project "
                                                f"or its git root: {', '.join(inside)}; its results do not come from "
                                                "the uxui CLI install"})
    return findings


def host_probes(root: Path, env: Mapping[str, str]) -> dict[str, dict[str, Any]]:
    """alpha.1 `hosts` field; an executable inside the project is reported, never asked (AD-2)."""
    out: dict[str, dict[str, Any]] = {}
    for cmd in HOST_CLI_COMMANDS:
        path = shutil.which(cmd, path=env.get(PATH_ENV))
        if not path:
            out[cmd] = {"available": False, "path": None, "version": None}
        elif check_cli_location(Path(path), root).refused:
            out[cmd] = {"available": False, "path": path, "version": None, "skipped": INSIDE_PROJECT}
        else:
            try:
                out[cmd] = {"available": True, "path": path, "version": host_version(Path(path))}
            except UxuiError as e:
                out[cmd] = {"available": False, "path": path, "version": None, "error": str(e)}
    return out
