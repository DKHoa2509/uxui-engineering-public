"""Host adapter packages under `adapters/` (Claude Code, Codex, Gemini CLI, MCP), moved from
`tools/build_adapters.py` (Story 8.1; AD-15, AD-16).

`build_adapter_files` is pure: it takes the canonical Skill texts and the Workflow contract and returns the
files to write plus the directories the writer empties first. `tools/build_adapters.py` does the writing.
Story 8.2 (TP-07): only the Skills the Workflow contract lists are projected (a stray `skills/<dir>` is never
copied), the report line counts them, and every marker names the contract as source.
Story 8.3 (SA-09): `codex/skills/<name>/agents/openai.yaml` for every `explicit-write` Skill.
Story 8.6 (FR-28, SA-02): the Claude Code adapter gains `bin/uxui`, `bin/uxui.cmd` (executable) and `README.md`.
Story 8.8 (FR-29; SA-03, SA-04): the Claude Code marketplace sits at `claude/.claude-plugin/marketplace.json`; the Codex
marketplace and plugin manifest follow the Codex plugin schema (`runtimeApiRange` moves to `codex/uxui-compat.json`);
every adapter `SKILL.md` is a byte copy of the canonical `skills/<name>/SKILL.md` (hash-equal, AD-16).
Story 8.9 (FR-29; SA-05, SA-15): `gemini-extension.json` holds only keys of the Gemini CLI extension reference
(`runtimeApiRange` moves to `gemini/uxui-compat.json`); one Gemini command per user-invocable Skill; no Antigravity
adapter (no Antigravity code or document reads one: Antigravity gets Skills from the `.agents/skills` Projection
and the Managed block in `AGENTS.md`), so the writer deletes `adapters/antigravity/`.
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from ..kernel import VERSION, InvalidError, comment_marker_line, dump_json
from .adapter_mcp import MCP_ADAPTER_DIR, mcp_adapter_files
from .gemini_spec import GEMINI_COMMAND_GROUP, TOML_SUFFIX, gemini_command_name, user_invocable_skills
from .launcher_render import LAUNCHER_EXECUTABLES, launcher_files
from .skill_render import SKILL_FILE_NAME, render_skill_policy_files
from .workflow_contract import WORKFLOW_CONTRACT_INVALID, WORKFLOW_CONTRACT_REL, contract_skill_names

# Runtime API range every alpha.1 adapter manifest declares.
COMPAT_RANGE = ">=1.0.0 <2.0.0"
# Host adapters that carry a full copy of the canonical Skills, in build order.
SKILL_ADAPTER_HOSTS = ("claude", "codex", "gemini")
ADAPTER_SKILLS_DIR = "skills"
# The Host adapter whose Skill directories carry Codex's `agents/openai.yaml` (Story 8.3).
CODEX_ADAPTER_HOST = "codex"
# Skill directory of each Host adapter under `adapters/` (Story 8.2: the Skill generator deletes stale copies there).
ADAPTER_SKILL_DIRS = tuple(f"{host}/{ADAPTER_SKILLS_DIR}" for host in SKILL_ADAPTER_HOSTS)
# Story 8.3: Host -> its adapter's Skill directory under the Framework root (input of the flag check).
ADAPTER_HOST_SKILL_DIRS = {host: f"adapters/{host}/{ADAPTER_SKILLS_DIR}" for host in SKILL_ADAPTER_HOSTS}
# Story 8.9: one Gemini CLI TOML command (`/uxui:<name>`) per user-invocable Skill of the contract (alpha.1 had 7).
GEMINI_COMMANDS_DIR = f"gemini/commands/{GEMINI_COMMAND_GROUP}"
# The Host adapter that carries the `uxui` launcher in its command folder (Story 8.6).
LAUNCHER_ADAPTER_HOST = "claude"
PLUGIN_NAME = "uxui-engineering"
MAINTAINER = {"name": "UXUI Framework Maintainer"}
# Story 8.8: one marketplace name for both Hosts, so `<plugin>@<marketplace>` is the same id in Claude Code and Codex.
MARKETPLACE_NAME = "uxui-engineering-marketplace"
# Marketplace manifest paths inside each Host adapter (Claude Code: `<root>/.claude-plugin/`; Codex: `.agents/plugins/`).
CLAUDE_MARKETPLACE_REL = "claude/.claude-plugin/marketplace.json"
CODEX_MARKETPLACE_REL = "codex/.agents/plugins/marketplace.json"
# Host -> its marketplace file under `adapters/`: the Hosts whose adapter `tools/host_install_probe.py` installs.
HOST_MARKETPLACE_RELS = {"claude": CLAUDE_MARKETPLACE_REL, "codex": CODEX_MARKETPLACE_REL}
# Codex marketplace entry (https://developers.openai.com/codex/plugins/build): the plugin is the marketplace root
# itself (`./`), offered but not preinstalled, auth asked at install (the plugin needs none), category from the
# documented examples.
CODEX_PLUGIN_SOURCE = {"source": "local", "path": "./"}
CODEX_PLUGIN_POLICY = {"installation": "AVAILABLE", "authentication": "ON_INSTALL"}
CODEX_PLUGIN_CATEGORY = "Productivity"
# Codex plugin manifest: Skill folder relative to the plugin root (`./` prefix required by Codex).
CODEX_SKILLS_PATH = "./skills/"
# Story 8.8: files an older build wrote that no Host reads; the writer deletes them (alpha.1 Claude marketplace path).
RETIRED_ADAPTER_FILES = ("claude/marketplace.json",)
# Story 8.9: adapter folders no Host reads; the writer empties them like `replaced_dirs` and writes nothing back.
RETIRED_ADAPTER_DIRS = ("antigravity",)


@dataclass(frozen=True)
class AdapterBuild:
    """Files under `adapters/` (path -> text), directories to empty before writing, and the build summary.

    `executables` (Story 8.6): files the writer marks executable (the Claude Code launchers).
    `removed_files` (Story 8.8): retired paths the writer deletes when present.
    """

    files: dict[str, str]
    replaced_dirs: tuple[str, ...]
    summary: dict[str, Any]
    report_line: str
    executables: tuple[str, ...] = ()
    removed_files: tuple[str, ...] = ()


def _host_manifests() -> dict[str, Any]:
    return {
        "claude/.claude-plugin/plugin.json": {
            "name": PLUGIN_NAME,
            "version": VERSION,
            "description": "Portable UX/UI Engineering skills & deterministic verifier integration (does not overwrite project runtime lock)",
            "author": MAINTAINER,
            "skills": "./skills",
        },
        "claude/uxui-compat.json": {"host": "claude", "adapterVersion": VERSION, "runtimeApiRange": COMPAT_RANGE},
        CLAUDE_MARKETPLACE_REL: {
            "name": MARKETPLACE_NAME,
            "description": "Custom marketplace for UXUI Engineering Framework v4 portable skills",
            "owner": MAINTAINER,
            "plugins": [{"name": PLUGIN_NAME, "source": "./", "version": VERSION,
                         "description": "Enterprise UX/UI Engineering Framework v4 skills"}],
        },
        "codex/.codex-plugin/plugin.json": {
            "name": PLUGIN_NAME,
            "version": VERSION,
            "description": "Portable UX/UI Engineering skills for Codex CLI (local marketplace)",
            "author": MAINTAINER,
            "skills": CODEX_SKILLS_PATH,
        },
        "codex/uxui-compat.json": {"host": "codex", "adapterVersion": VERSION, "runtimeApiRange": COMPAT_RANGE},
        CODEX_MARKETPLACE_REL: {
            "name": MARKETPLACE_NAME,
            "interface": {"displayName": "UXUI Engineering"},
            "plugins": [{"name": PLUGIN_NAME, "source": CODEX_PLUGIN_SOURCE, "policy": CODEX_PLUGIN_POLICY,
                         "category": CODEX_PLUGIN_CATEGORY}],
        },
        "gemini/gemini-extension.json": {
            "name": PLUGIN_NAME,
            "version": VERSION,
            "description": "UX/UI Engineering Framework v4 extension for Gemini CLI",
        },
        "gemini/uxui-compat.json": {"host": "gemini", "adapterVersion": VERSION, "runtimeApiRange": COMPAT_RANGE},
    }


# Story 7.1b: what a Gemini command says about verify statuses (English only, NFR-7).
GEMINI_DESCRIPTION = ("Invoke canonical {short} workflow (read-only where specified; never fabricate PASS; NO_NEW_ISSUES "
                      "and PARTIAL are not PASS; a repo that uses a Token bridge gets NO_NEW_ISSUES "
                      "(TOKEN_BRIDGE_ACTIVE), never PASS)")


def _gemini_command(short: str, generator: str) -> str:
    return (
        comment_marker_line(generator, ".toml", WORKFLOW_CONTRACT_REL) + "\n"
        f'description = "{GEMINI_DESCRIPTION.format(short=short)}"\n'
        f'prompt = "Load and follow skill `{short}` from the pinned project runtime and run deterministic `uxui` CLI verification. User request: {{{{args}}}}"\n'
    )


def build_adapter_files(canonical_skills: Mapping[str, str], contract: Mapping[str, Any], *,
                        generator: str) -> AdapterBuild:
    """Every adapter file from the canonical Skills (directory name -> SKILL.md text) and the contract.

    Only the contract's Skills are projected, in sorted directory order; a contract Skill missing from
    `canonical_skills` raises `InvalidError` (`WORKFLOW_CONTRACT_INVALID`: run `tools/build_skills.py` first).
    """
    skill_names = contract_skill_names(dict(contract))
    missing = sorted(set(skill_names) - set(canonical_skills))
    if missing:
        raise InvalidError(f"skills/: no SKILL.md for contract Skills {missing}; run tools/build_skills.py first",
                           reason_code=WORKFLOW_CONTRACT_INVALID, paths=[WORKFLOW_CONTRACT_REL])
    # Story 8.8 (AD-16): byte copies of the canonical texts, marker included, so every adapter `SKILL.md` has the
    # hash of `skills/<name>/SKILL.md` (alpha.1 re-stamped the marker, so the copies differed from the canonical file).
    projected = {f"{dname}/{SKILL_FILE_NAME}": canonical_skills[dname] for dname in sorted(skill_names)}
    files = {f"{host}/{ADAPTER_SKILLS_DIR}/{rel}": text for host in SKILL_ADAPTER_HOSTS for rel, text in projected.items()}
    # Story 8.3 (SA-09): Codex reads its no-implicit-invocation policy from the Skill directory; derived from `mode`.
    files.update({f"{CODEX_ADAPTER_HOST}/{ADAPTER_SKILLS_DIR}/{rel}": text
                  for rel, text in sorted(render_skill_policy_files(contract).items())})
    for rel, obj in _host_manifests().items():
        files[rel] = dump_json(obj)
    for name in user_invocable_skills(contract):
        files[f"{GEMINI_COMMANDS_DIR}/{gemini_command_name(name)}{TOML_SUFFIX}"] = _gemini_command(name, generator)
    files.update(mcp_adapter_files(generator))
    files.update({f"{LAUNCHER_ADAPTER_HOST}/{rel}": text for rel, text in launcher_files(generator).items()})
    adapters = [*SKILL_ADAPTER_HOSTS, MCP_ADAPTER_DIR]
    summary = {"status": "PASS", "version": VERSION, "skillCount": len(skill_names), "adapters": adapters,
               "skillHashParity": True}
    return AdapterBuild(
        files=files,
        replaced_dirs=ADAPTER_SKILL_DIRS + (GEMINI_COMMANDS_DIR,) + RETIRED_ADAPTER_DIRS,
        summary=summary,
        report_line=f"Built {len(adapters)} host adapters ({len(skill_names)} skills each, hash-identical)",
        executables=tuple(f"{LAUNCHER_ADAPTER_HOST}/{rel}" for rel in LAUNCHER_EXECUTABLES),
        removed_files=RETIRED_ADAPTER_FILES,
    )
