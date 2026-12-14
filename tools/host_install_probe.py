#!/usr/bin/env python3
"""Install the Claude Code and Codex Host adapters for real and count the Skills each Host lists (Story 8.8, FR-29).

Run by `.github/workflows/host-install.yml` (not part of the core PR gate) and by hand:
  python tools/host_install_probe.py --out result.json [--hosts claude,codex] [--expect-version claude=X]
    [--preflight-timeout-sec N] [--step-timeout-sec N] [--work DIR]

Every Host CLI runs with a temporary `HOME`, `CLAUDE_CONFIG_DIR` and `CODEX_HOME` under `--work` (default: a new
temp dir), stdin closed and no credential of the parent (tools/host_install_steps.py). Steps per Host: print the
version and add the marketplace (pre-check), install the plugin, list its Skills. A Host is `PASS` only when every
step ran and the Skills it lists are exactly the Workflow contract's; `NOT_RUN` (with the reason) when the
environment stopped a step (CLI missing, login asked, input awaited, network); `FAIL` otherwise. The steps after a
`NOT_RUN` or `FAIL` step do not run. Exit 1 when a Host is `FAIL` (a version other than `--expect-version`
included), else 0; read the result file for `NOT_RUN`.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import Any

from common import ROOT
from host_install_steps import NOT_RUN as STEP_NOT_RUN
from host_install_steps import FAILED, OK, Step, clean_env, parent_auth_env_names, run_jsonrpc_step, run_step
from uxui_cli.hosts import HOST_MARKETPLACE_RELS, contract_skill_names, read_workflow_contract

RESULT_SCHEMA_VERSION = 1
# Host statuses in the result file (step outcomes are lower case, tools/host_install_steps.py).
PASS, FAIL, NOT_RUN = "PASS", "FAIL", "NOT_RUN"
HOSTS = tuple(HOST_MARKETPLACE_RELS)
# Default limits; the workflow passes its own named constants. Pre-check: version and marketplace add.
DEFAULT_PREFLIGHT_TIMEOUT_SEC = 60
DEFAULT_STEP_TIMEOUT_SEC = 180
VERSION_RE = re.compile(r"\d+\.\d+\.\d+")
# `claude plugin details <id>` prints `Skills (N)  name, name, ...` in its component inventory.
CLAUDE_SKILLS_RE = re.compile(r"^\s*Skills \((\d+)\)[ \t]*(.*)$", re.M)
# Codex app-server request ids.
CODEX_INIT_ID, CODEX_SKILLS_ID = 1, 2


def _marketplace(rel: str) -> tuple[Path, str, str]:
    """(adapter dir, marketplace name, plugin name) from the generated marketplace file under `adapters/`."""
    path = ROOT / "adapters" / rel
    doc = json.loads(path.read_text(encoding="utf-8"))
    host_dir = ROOT / "adapters" / rel.split("/", 1)[0]
    return host_dir, doc["name"], doc["plugins"][0]["name"]


def _claude_skills(stdout: str) -> list[str] | None:
    m = CLAUDE_SKILLS_RE.search(stdout)
    if not m:
        return None
    names = [n.strip() for n in m.group(2).split(",") if n.strip()]
    return names if len(names) == int(m.group(1)) else None


def _codex_skills(result: Any, plugin_id: str) -> list[str] | None:
    if not isinstance(result, dict) or not isinstance(result.get("data"), list):
        return None
    names = {s["name"] for entry in result["data"] for s in entry.get("skills", [])
             if isinstance(s, dict) and s.get("pluginId") == plugin_id and isinstance(s.get("name"), str)}
    return sorted(names)


def host_steps(host: str, cli: str, project: Path) -> tuple[list[Step], Callable[[Step], list[str] | None], str]:
    """Steps of `host` (pre-check first), the parser of the listing step's data, and the plugin id."""
    adapter, market, plugin = _marketplace(HOST_MARKETPLACE_RELS[host])
    plugin_id = f"{plugin}@{market}"
    steps = [Step("version", [cli, "--version"]), Step("marketplace-add", [cli, "plugin", "marketplace", "add", str(adapter)])]
    if host == "claude":
        steps += [Step("install", [cli, "plugin", "install", plugin_id]),
                  Step("list-skills", [cli, "plugin", "details", plugin_id])]
        return steps, lambda s: _claude_skills(s.data or ""), plugin_id
    steps += [Step("install", [cli, "plugin", "add", plugin_id, "--json"]),
              Step("list-skills", [cli, "app-server"])]
    steps[-1].data = [
        {"jsonrpc": "2.0", "id": CODEX_INIT_ID, "method": "initialize",
         "params": {"clientInfo": {"name": "uxui-host-install-probe", "version": str(RESULT_SCHEMA_VERSION)}}},
        {"jsonrpc": "2.0", "method": "initialized"},
        {"jsonrpc": "2.0", "id": CODEX_SKILLS_ID, "method": "skills/list",
         "params": {"cwds": [str(project)], "forceReload": True}},
    ]
    return steps, lambda s: _codex_skills(s.data, plugin_id), plugin_id


def _strip_plugin(names: list[str], plugin: str) -> list[str]:
    prefix = plugin.split("@", 1)[0] + ":"
    return sorted(n[len(prefix):] if n.startswith(prefix) else n for n in names)


def probe_host(host: str, cli: str, expected: list[str], *, work: Path, expect_version: str | None,
               preflight_timeout: float, step_timeout: float) -> dict[str, Any]:
    home, codex_home, project = work / host / "home", work / host / "codex-home", work / host / "project"
    for d in (home, codex_home, project):
        d.mkdir(parents=True, exist_ok=True)
    env = clean_env(home, codex_home)
    steps, parse, plugin_id = host_steps(host, cli, project)
    out: dict[str, Any] = {"host": host, "cliVersion": None, "expectedVersion": expect_version, "pluginId": plugin_id,
                           "status": None, "reason": None, "skillCount": None, "skills": None,
                           "home": str(home), "codexHome": str(codex_home)}
    for i, step in enumerate(steps):
        limit = preflight_timeout if i < 2 else step_timeout
        if step.name == "list-skills" and host == "codex":
            run_jsonrpc_step(step, step.data, CODEX_SKILLS_ID, env=env, cwd=project, timeout=limit)
        else:
            run_step(step, env=env, cwd=project, timeout=limit)
        if step.outcome != OK:
            out["status"] = NOT_RUN if step.outcome == STEP_NOT_RUN else FAIL
            out["reason"] = f"{step.name}: {step.reason}"
            break
        if step.name == "version":
            found = VERSION_RE.search(step.data or "")
            out["cliVersion"] = found.group(0) if found else None
            if expect_version and out["cliVersion"] != expect_version:
                step.outcome = FAILED
                out["status"], out["reason"] = FAIL, f"version: {out['cliVersion']} != pinned {expect_version}"
                break
    if out["status"] is None:
        listed = parse(steps[-1])
        if listed is None:
            out["status"], out["reason"] = FAIL, "list-skills: the Host output has no Skill list"
        else:
            names = _strip_plugin(listed, plugin_id)
            out["skillCount"], out["skills"] = len(names), names
            if names == sorted(expected):
                out["status"] = PASS
            else:
                missing, extra = sorted(set(expected) - set(names)), sorted(set(names) - set(expected))
                out["status"] = FAIL
                out["reason"] = f"list-skills: {len(names)} Skills, contract has {len(expected)}; missing {missing}, extra {extra}"
    out["steps"] = [s.report() for s in steps]
    return out


def _parse(argv: list[str] | None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(prog="python tools/host_install_probe.py")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--hosts", default=",".join(HOSTS))
    ap.add_argument("--expect-version", action="append", default=[], metavar="HOST=VERSION")
    ap.add_argument("--cli", action="append", default=[], metavar="HOST=PATH", help="Host CLI to run (default: name on PATH)")
    ap.add_argument("--preflight-timeout-sec", type=float, default=DEFAULT_PREFLIGHT_TIMEOUT_SEC)
    ap.add_argument("--step-timeout-sec", type=float, default=DEFAULT_STEP_TIMEOUT_SEC)
    ap.add_argument("--work", type=Path, default=None)
    return ap.parse_args(argv)


def _pairs(items: list[str]) -> dict[str, str]:
    return dict(item.split("=", 1) for item in items)


def main(argv: list[str] | None = None) -> int:
    args = _parse(argv)
    hosts = [h for h in args.hosts.split(",") if h]
    unknown = sorted(set(hosts) - set(HOSTS))
    if unknown:
        print(f"unknown host(s) {unknown}; known: {list(HOSTS)}", file=sys.stderr)
        return 2
    expected = contract_skill_names(read_workflow_contract(ROOT))
    work = (args.work or Path(tempfile.mkdtemp(prefix="uxui-host-install-"))).resolve()
    versions, clis = _pairs(args.expect_version), _pairs(args.cli)
    results = [probe_host(h, clis.get(h, h), expected, work=work, expect_version=versions.get(h),
                          preflight_timeout=args.preflight_timeout_sec, step_timeout=args.step_timeout_sec)
               for h in hosts]
    doc = {"schemaVersion": RESULT_SCHEMA_VERSION, "contractSkillCount": len(expected),
           "parentAuthEnv": parent_auth_env_names(), "hosts": results}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(doc, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    for r in results:
        print(f"{r['host']} {r['cliVersion'] or '?'}: {r['status']}" + (f" ({r['reason']})" if r["reason"] else ""))
    return 1 if any(r["status"] == FAIL for r in results) else 0


if __name__ == "__main__":
    sys.exit(main())
