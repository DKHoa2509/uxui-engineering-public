"""`doctor`: read-only findings, duplicate Skill sources, Host CLI probes (A-06).

alpha.1 `project_doctor` and its helpers, moved unchanged in Story 2.1c (`lifecycle.inspect`) and Story 4.1a (`context`).
Story 8.6 (FR-28, AD-2): `cliResolution` and the `CLI_NOT_RESOLVABLE` findings (`cli_check`); the Host CLI probes go
through `kernel` and never ask an executable inside the project.
Story 8.7 (FR-32, AD-16): `DUPLICATE_INSTRUCTION_SOURCE` findings (`instruction_check`).
Story 8.11 (FR-31; AD-16, AD-23; SA-13): `DUPLICATE_SKILL_SOURCE` also for a Skill an installed Host reads both in the
project and in a user-level Skill folder or enabled Claude Code plugin (`user_skill_check`). The alpha.1 scan of
`.claude-plugin/skills` and `.codex-plugin/skills` inside the project (and its Envelope field
`duplicateSkillConflicts`) is gone: no Host reads Skills there.
Story 5.8 (FR-24; E2E-03): `--config`, `ADAPTER_UNUSABLE` / `HOST_NOT_AVAILABLE` findings (`doctor_config`) and
`appScopeProfiles`.
Story 7.1a (FR-51, AD-14): `tokenBridgeDigest`, the Token bridge content digest verify compares (`doctor_config`).
Story 7.3a (FR-57): `tokenRolesUnmapped`, the contrast pair roles each App scope using the Token bridge leaves unmapped.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from ..frameworkdata import LOCK_REL, TrustCatalog, lock_api_problem, open_bundled_runtime, open_runtime, read_lock
from ..tokens import CONTRAST_PAIRS_REL, ContrastPair, contrast_pairs
from ..hosts import HOST_DISPLAY_NAMES, HOST_SKILL_READ_DIRS, duplicate_skill_sources
from ..kernel import SUPPORTED_API_RANGE, VERSION, UxuiError, env_info, find_repo_root, now_utc
from ..lifecycle.inspect import REPAIR_COMMAND, journal_problem
from ..config import PROJECT_CONFIG_FILE
from .cli_check import cli_resolution, host_probes, mcp_server_findings
from .doctor_config import adapter_findings, host_findings, load_doctor_config, token_bridge_digest, token_roles_unmapped
from .instruction_check import instruction_duplicate_findings
from .scope_profiles import APP_SCOPE_PROFILES_FIELD, app_scope_profiles, proposed_scope_profiles
from .stack import detect_stack
from .stack_scan import ProjectScan, scan_project
from .status import project_status
from .user_skill_check import user_duplicate_findings


# No command rewrites a damaged config, Lock or Ownership manifest: their content is the user's to restore.
UNREADABLE_FILE_ADVICE = "correct the file or restore it from version control"


def _skills_in(project_root: Path, rel_dir: str) -> list[str] | None:
    """Names of the Skill directories (holding `SKILL.md`) under `rel_dir`; None when it has none."""
    base = project_root / rel_dir
    names = sorted(sk.parent.name for sk in base.glob("*/SKILL.md")) if base.is_dir() and not base.is_symlink() else []
    return names or None


def _host_dir_duplicates(project_root: Path, hosts: list[str]) -> list[dict[str, Any]]:
    """Story 8.4 (FR-31, SA-13): every installed Host reading the same Skill in two project directories."""
    dirs = sorted({d for h in hosts for d in HOST_SKILL_READ_DIRS.get(h, ())})
    present = {d: names for d in dirs if (names := _skills_in(project_root, d)) is not None}
    return duplicate_skill_sources(hosts, present, HOST_SKILL_READ_DIRS)


def _scope_profiles(root: Path, cfg: dict[str, Any] | None, scan: ProjectScan) -> list[dict[str, Any]]:
    """Story 5.2 (AD-9): Profiles per App scope of the config, else of the proposed App scopes; report only. An
    invalid config (CONFIG_INVALID / INVALID_JSON) is None here: `status` reports it; the proposals are shown."""
    return app_scope_profiles(cfg, scan) if cfg is not None else proposed_scope_profiles(detect_stack(root, scan))


def _contrast_pairs(root: Path) -> tuple[ContrastPair, ...]:
    """Story 7.3a: the contrast pairs of the project's verified Runtime, else of this CLI's own payload."""
    try:
        runtime = open_runtime(root, TrustCatalog(()))
    except UxuiError:  # doctor reports the Runtime problem as a finding; the pairs come from the bundled payload
        runtime = open_bundled_runtime()
    return contrast_pairs(runtime.read_json(CONTRAST_PAIRS_REL))


def project_doctor(project_root: Path, config_arg: str = PROJECT_CONFIG_FILE) -> dict[str, Any]:
    """`config_arg` (Story 5.8): the config the App scope, Source adapter and Host findings read (`--config`)."""
    root = find_repo_root(project_root)
    problems: list[UxuiError] = []
    st = project_status(root, problems=problems)
    # A config, Lock or Ownership manifest that cannot be read is one finding each; the other checks still run.
    findings: list[dict[str, Any]] = [
        {"severity": "P0", "code": e.reason_code, "message": f"{e}; {UNREADABLE_FILE_ADVICE}",
         **({"paths": e.paths} if e.paths else {})} for e in problems]

    damaged = journal_problem(root) if st["incompleteTransaction"] else None
    if damaged is not None:  # Story 2.8 (FR-5, LC-09): write commands cannot recover it; `repair` can
        findings.append({"severity": "P0", "code": "INCOMPLETE_TRANSACTION", "command": REPAIR_COMMAND,
                         "message": f"Transaction Journal is damaged: {damaged}. Write commands cannot recover it; run `{REPAIR_COMMAND}`"})
    elif st["incompleteTransaction"]:
        findings.append({"severity": "P0", "code": "INCOMPLETE_TRANSACTION", "command": REPAIR_COMMAND,
                         "message": f"Incomplete transaction journal found; run `{REPAIR_COMMAND}` to finish or undo it cleanly"})

    if not st["initialized"] and not problems:  # an unreadable file is not a missing one: `init` cannot fix it
        findings.append({"severity": "P1", "code": "UNINITIALIZED", "message": (
            "Project is not initialized; run `uxui init --apply`" if not st["incompleteTransaction"] else
            f"There is no Lock: an interrupted Transaction is open. Run `{REPAIR_COMMAND}` first, then `uxui init --apply` "
            "to install UXUI")})
    elif st["lockManifestSha256"] is not None or st["initialized"]:
        if not st["pinMatch"]:
            findings.append({"severity": "P0", "code": "PIN_MISMATCH", "message": st.get("runtimeIntegrityError") or "vendor/rulebook integrity check failed against .uxui/lock.json"})
        api_problem = lock_api_problem(read_lock(root / LOCK_REL, rel=LOCK_REL))
        if api_problem is not None:
            findings.append({"severity": "P0", "code": "API_INCOMPATIBLE", "message": api_problem})

    if st["managedDrift"]["modified"]:
        findings.append({"severity": "P1", "code": "MANAGED_MODIFIED", "message": f"Managed files locally modified: {st['managedDrift']['modified']}"})
    if st["managedDrift"]["missing"]:
        findings.append({"severity": "P1", "code": "MANAGED_MISSING", "message": f"Managed files missing: {st['managedDrift']['missing']}"})

    for d in _host_dir_duplicates(root, sorted(st["adapters"])):  # Story 8.4: Host + its two directories
        a, b = d["directories"]
        findings.append({"severity": "P1", "code": "DUPLICATE_SKILL_SOURCE", "host": d["host"],
                         "directories": d["directories"], "skills": d["skills"],
                         "message": f"{HOST_DISPLAY_NAMES.get(d['host'], d['host'])} reads {len(d['skills'])} Skill(s) "
                                    f"twice, from {a} and {b}: {', '.join(d['skills'])}"})

    # Story 5.8 (FR-24; E2E-03): Source adapters that read no File UI, configured Hosts missing on PATH.
    cfg = load_doctor_config(root, config_arg)
    scan = scan_project(root)
    if cfg is not None:
        trusted = bool(st["initialized"] and st["pinMatch"])
        findings += [*adapter_findings(cfg, scan.files, trusted_lock=trusted, templates=scan.templates), *host_findings(cfg)]

    env = dict(os.environ)
    home = os.path.expanduser("~")
    findings.extend(user_duplicate_findings(root, sorted(st["adapters"]), home, env))  # Story 8.11

    if st["initialized"]:  # Story 8.7 (FR-32): a Host reading the Managed block in two instruction files
        findings.extend(instruction_duplicate_findings(root, sorted(st["adapters"])))

    resolution, cli_findings = cli_resolution(root, env, home, windows=os.name == "nt")
    findings.extend(cli_findings)
    findings.extend(mcp_server_findings(root, env))
    hosts = host_probes(root, env)
    return {
        "status": "HEALTHY" if not findings else "ISSUES_FOUND",
        "projectRoot": str(root),
        "environment": env_info(),
        "cliVersion": VERSION,
        "supportedApiRange": list(SUPPORTED_API_RANGE),
        "hosts": hosts,
        "cliResolution": resolution,
        "findings": findings,
        APP_SCOPE_PROFILES_FIELD: _scope_profiles(root, cfg, scan),
        "tokenBridgeDigest": token_bridge_digest(root, cfg, config_arg),  # Story 7.1a: copied into `approvedDigest`
        "tokenRolesUnmapped": token_roles_unmapped(root, cfg, _contrast_pairs(root), config_arg),  # Story 7.3a
        "repairPreview": [f"Fix {f['code']}: {f['message']}" for f in findings],
        "networkUsed": False,
        "timestamp": now_utc(),
    }
