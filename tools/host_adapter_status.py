#!/usr/bin/env python3
"""Write or check the Host adapter status result (Story 8.9, FR-29; audit SA-05, SA-15, DOC-02).

  python tools/host_adapter_status.py --out docs/status/host-adapters.json [--install host-install.json]
  python tools/host_adapter_status.py --validate docs/status/host-adapters.json

Write mode: one check per Host adapter, in the format of `tools/host-adapter-status.schema.json` (check name, status,
reproduce command, OS, Python version, `GITHUB_RUN_ID`). Claude Code and Codex: `PASS` only when the install probe
result (`--install`, tools/host_install_probe.py) has a `PASS` run for the Host and the run is a CI run
(`GITHUB_RUN_ID` set); a local install, a missing result or a probe `NOT_RUN` gives `NOT_RUN`, a probe `FAIL` gives
`FAIL`. Gemini CLI: no install run exists, so the spec check of `adapters/gemini/` gives `SCHEMA_ONLY` (`FAIL` on a
spec error). Antigravity has no Host adapter, so no check. Exit 1 when a check is `FAIL`.
Check mode: exit 1 (errors printed) when the file breaks the schema or a `PASS` lacks its install run.
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import sys
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

from common import ROOT, dump, write
from uxui_cli.hosts import (HOST_DISPLAY_NAMES, HOST_MARKETPLACE_RELS, contract_skill_names, gemini_adapter_errors,
                             read_workflow_contract)

SCHEMA_PATH = ROOT / "tools" / "host-adapter-status.schema.json"
SCHEMA_VERSION = 1
KIND = "host-adapter-status"
PASS, SCHEMA_ONLY, NOT_RUN, FAIL = "PASS", "SCHEMA_ONLY", "NOT_RUN", "FAIL"
# Hosts whose adapter the probe installs for real, and Hosts with only a spec check (no Host CLI in CI).
INSTALL_HOSTS = tuple(HOST_MARKETPLACE_RELS)
SCHEMA_HOSTS = ("gemini",)
# GitHub Actions sets this in every job; its absence means the run was not a CI run.
RUN_ID_ENV = "GITHUB_RUN_ID"
PROBE_CMD = "python tools/host_install_probe.py --hosts {host} --out host-install.json"
STATUS_CMD = "python tools/host_adapter_status.py --out host-adapters.json"


def _env() -> dict[str, Any]:
    return {"os": platform.system(), "python": platform.python_version(), "runId": os.environ.get(RUN_ID_ENV) or None}


def install_check(host: str, probe: dict[str, Any] | None, env: dict[str, Any]) -> dict[str, Any]:
    """Check of an installable Host from its probe record (`None`: no record)."""
    run = None
    if probe is None:
        status, reason = NOT_RUN, "no install run for this Host"
    else:
        run = {k: probe.get(k) for k in ("status", "cliVersion", "skillCount", "reason")}
        if probe.get("status") == PASS and env["runId"]:
            status, reason = PASS, None
        elif probe.get("status") == PASS:
            status, reason = NOT_RUN, f"the install passed outside CI (no {RUN_ID_ENV}); only a CI run counts"
        elif probe.get("status") == FAIL:
            status, reason = FAIL, probe.get("reason")
        else:
            status, reason = NOT_RUN, probe.get("reason") or "the install did not run"
    return {"check": f"host-adapter-install:{host}", "host": host, "hostName": HOST_DISPLAY_NAMES[host],
            "status": status, "reason": reason,
            "reproduce": f"{PROBE_CMD.format(host=host)} && {STATUS_CMD} --install host-install.json",
            **env, "installRun": run, "schemaCheck": None}


def schema_check(host: str, errors: list[str], env: dict[str, Any]) -> dict[str, Any]:
    """Check of a Host whose adapter only passes a spec check."""
    return {"check": f"host-adapter-schema:{host}", "host": host, "hostName": HOST_DISPLAY_NAMES[host],
            "status": FAIL if errors else SCHEMA_ONLY,
            "reason": "; ".join(errors) if errors else "no install run: the Host CLI is not installed in CI",
            "reproduce": STATUS_CMD, **env, "installRun": None, "schemaCheck": {"errors": errors}}


def build_status(root: Path, install: dict[str, Any] | None, env: dict[str, Any]) -> dict[str, Any]:
    contract = read_workflow_contract(root)
    probes = {h["host"]: h for h in (install or {}).get("hosts", [])}
    checks = [install_check(h, probes.get(h), env) for h in INSTALL_HOSTS]
    checks += [schema_check(h, gemini_adapter_errors(root, contract), env) for h in SCHEMA_HOSTS]
    return {"schemaVersion": SCHEMA_VERSION, "kind": KIND, "contractSkillCount": len(contract_skill_names(contract)),
            "checks": checks}


def status_errors(doc: Any) -> list[str]:
    """Schema errors, plus a `PASS` whose install run is missing, not `PASS`, or lists another Skill count."""
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    errors = [f"{'/'.join(map(str, e.absolute_path)) or '<root>'}: {e.message}"
              for e in Draft202012Validator(schema).iter_errors(doc)]
    if errors:
        return errors
    for c in doc["checks"]:
        run = c["installRun"]
        if c["status"] == PASS and (run is None or run["status"] != PASS or run["skillCount"] != doc["contractSkillCount"]):
            errors.append(f"{c['check']}: PASS without a real install run listing {doc['contractSkillCount']} Skills")
    hosts = [c["host"] for c in doc["checks"]]
    errors += [f"host {h!r} has more than one check" for h in sorted({h for h in hosts if hosts.count(h) > 1})]
    return errors


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python tools/host_adapter_status.py")
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--out", type=Path)
    mode.add_argument("--validate", type=Path)
    ap.add_argument("--install", type=Path, default=None, help="result file of tools/host_install_probe.py")
    args = ap.parse_args(argv)
    if args.validate:
        errors = status_errors(json.loads(args.validate.read_text(encoding="utf-8")))
        print("\n".join(errors) or f"OK: {args.validate}")
        return 1 if errors else 0
    install = json.loads(args.install.read_text(encoding="utf-8")) if args.install else None
    doc = build_status(ROOT, install, _env())
    errors = status_errors(doc)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    write(args.out, dump(doc))
    for c in doc["checks"]:
        print(f"{c['hostName']}: {c['status']}" + (f" ({c['reason']})" if c["reason"] else ""))
    return 1 if any(c["status"] == FAIL for c in doc["checks"]) else 0


if __name__ == "__main__":
    sys.exit(main())
