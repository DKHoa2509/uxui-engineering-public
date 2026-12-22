"""hosts barrel: Host tables, Projection, Managed block body, Workflow contract, Skill and adapter generators (AD-16).

Import only from here (`from uxui_cli.hosts import ...`). Functions return content (paths, bytes, text);
none writes to the Consumer repo. Managed block markers, parsing and merging stay in `lifecycle` (AD-8).
Story 4.1b: the Skill catalog services `run_skills_list` and `run_skill_read` (one typed request each),
called by `cli` and `mcp`.
Story 8.1: the build-time Skill and Host adapter generators moved here from `tools/` (AD-15): the Workflow contract
reader, the Skill content, the Host adapter files and the Skill check. `tools/build_skills.py`,
`tools/build_adapters.py` and `tools/validate_skills.py` only call these and write the result.
Story 8.2: the Workflow contract (schema version 2, JSON Schema owned here) is the only source of the Skill catalog;
`plan_skill_tree` tells the Skill generator which `skills/` directories to create, update or delete.
Story 8.3: activation gating (`description_errors`, the no-implicit-invocation flags derived from `mode`,
`HOST_IMPLICIT_INVOCATION_FLAGS`, `invocation_flag_errors`).
Story 8.4: the Projection goes into the smallest set of Skill directories covering the selected Hosts
(`project_skills`, pure; `plan_skill_cover`); `duplicate_skill_sources` backs `doctor`'s `DUPLICATE_SKILL_SOURCE`.
Story 8.6: the `uxui` CLI resolution order (`CLI_RESOLUTION_ORDER`, pure `cli_candidates`), the Host MCP config files and
their pure parser, and the Claude Code launchers (`launcher_files`).
Story 8.7: the Managed block body (three sections and the Token bridge sentence; `managed_body_errors`), its Skill rows
from the target Runtime's Workflow contract (`read_runtime_skill_catalog`) and the smallest set of instruction files
carrying it (`plan_instruction_cover`, pure; `duplicate_instruction_sources` backs `DUPLICATE_INSTRUCTION_SOURCE`).
Story 8.9: the Gemini CLI extension spec (`gemini_manifest_errors`, `gemini_command_errors`, one command per
user-invocable Skill); no Antigravity adapter.
Story 8.10: references inside Skill texts (`skill_path_errors`, `skill_command_errors`, `skill_rule_errors` take the
installed tree, the CLI command table and the Rule IDs as parameters; `skill_task_hint_errors`,
`description_budget_errors` run inside `check_skills`).
Story 8.11: user-level Skill directories and Claude Code plugin records per Host (`HOST_USER_SKILL_DIRS`, pure
`user_skill_dirs`, `claude_plugin_files`, `claude_plugin_skill_dirs`); `user_duplicate_skill_sources` backs `doctor`'s
user-level `DUPLICATE_SKILL_SOURCE`.
This package imports only `kernel` and `frameworkdata` (barrels).
"""
from __future__ import annotations

from .adapter_render import (ADAPTER_HOST_SKILL_DIRS, ADAPTER_SKILL_DIRS, CLAUDE_MARKETPLACE_REL, CODEX_MARKETPLACE_REL,
                             HOST_MARKETPLACE_RELS, AdapterBuild, build_adapter_files)
from .gemini_spec import (GEMINI_COMMAND_GROUP, GEMINI_MANIFEST_KEYS, gemini_adapter_errors, gemini_command_errors,
                          gemini_command_name, gemini_manifest_errors, user_invocable_skills)
from .cli_resolution import (
    CLI_RESOLUTION_ORDER,
    UXUI_BIN_ENV,
    CliCandidate,
    McpServerDecl,
    ResolutionStep,
    cli_candidates,
    cli_resolution_text,
    mcp_server_decls,
)
from .launcher_render import CMD_LAUNCHER, LAUNCHER_EXECUTABLES, POSIX_LAUNCHER, launcher_files
from .launcher_text import LAUNCHER_EXIT, LAUNCHER_MARK, LAUNCHER_MARK_SCAN_BYTES, not_resolvable_message
from .launcher_windows import PS_BEGIN, PS_EXE, render_powershell_script
from .instruction_cover import (
    InstructionCover,
    duplicate_instruction_sources,
    instruction_imports,
    plan_instruction_cover,
)
from .managed_block import (
    BODY_TITLE,
    NO_UI_SENTENCE,
    SECTION_CLI,
    SECTION_NO_UI,
    SECTION_SKILLS,
    SECTION_TOKEN_BRIDGE,
    TOKEN_BRIDGE_SENTENCE,
    legacy_managed_instruction_body,
    managed_instruction_body,
)
from .managed_block_check import contract_managed_body_errors, managed_body_errors, vietnamese_letters
from .projection import (
    SkillProjection,
    collect_skill_files,
    plan_host_projections,
    plan_runtime_projection,
    project_skills,
    projection_flag_errors,
    read_runtime_skill_tree,
    runtime_skill_files,
)
from .user_skill_sources import (
    HOST_USER_PLUGIN_SOURCES,
    HOST_USER_SKILL_DIRS,
    ClaudePluginFiles,
    UserSkillDir,
    UserSkillDuplicate,
    claude_plugin_files,
    claude_plugin_skill_dirs,
    user_duplicate_skill_sources,
    user_skill_dirs,
)
from .skill_cover import SkillCover, duplicate_skill_sources, minimal_skill_dirs, plan_skill_cover
from .skill_refs import (
    CliCommandTable,
    description_budget_errors,
    skill_command_errors,
    skill_path_errors,
    skill_path_refs,
    skill_rule_errors,
    skill_task_hint_errors,
)
from .skill_check import SkillCheckError, check_skills, read_canonical_skills, read_text_tree
from .activation import description_errors, implicit_invocation_disabled, invocation_flag_errors
from .skill_render import SKILL_SPECS, render_skill, render_skill_policy_files, render_skills
from .skill_tree import SkillTreePlan, plan_skill_tree, read_skill_dirs
from .skills import (
    SKILL_NAME_RE,
    InvalidSkillName,
    SkillReadRequest,
    SkillsListRequest,
    list_skills_data,
    run_skill_read,
    run_skills_list,
    skills_runtime,
)
from .skill_rows import SkillRow, read_runtime_skill_catalog, skill_catalog
from .table import (
    ALL_SKILL_DIRS,
    HOST_CLI_COMMANDS,
    HOST_COMMANDS,
    HOST_DISPLAY_NAMES,
    HOST_MCP_CONFIG_FILES,
    HOST_IMPLICIT_INVOCATION_FLAGS,
    HOST_INSTRUCTION_FILES,
    HOST_INSTRUCTION_READS,
    HOST_ONLY_SKILL_FILES,
    HOST_SKILL_DIRS,
    HOST_SKILL_READ_DIRS,
)
from .workflow_contract import (
    CONTRACT_METADATA_FIELDS,
    WORKFLOW_CONTRACT_REL,
    contract_description_budget,
    contract_skill_names,
    contract_skills,
    parse_workflow_contract,
    read_workflow_contract,
    skill_metadata_values,
    workflow_contract_errors,
    workflow_contract_schema,
)

__all__ = [
    # Story 5.8
    "HOST_COMMANDS",
    # Story 8.11
    "HOST_USER_PLUGIN_SOURCES",
    "HOST_USER_SKILL_DIRS",
    "ClaudePluginFiles",
    "UserSkillDir",
    "UserSkillDuplicate",
    "claude_plugin_files",
    "claude_plugin_skill_dirs",
    "user_duplicate_skill_sources",
    "user_skill_dirs",
    # Story 8.10
    "CliCommandTable",
    "description_budget_errors",
    "skill_command_errors",
    "skill_path_errors",
    "skill_path_refs",
    "skill_rule_errors",
    "skill_task_hint_errors",
    # Story 8.7
    "HOST_INSTRUCTION_READS",
    "InstructionCover",
    "SkillRow",
    "duplicate_instruction_sources",
    "instruction_imports",
    "NO_UI_SENTENCE",
    "SECTION_CLI",
    "SECTION_NO_UI",
    "SECTION_SKILLS",
    "SECTION_TOKEN_BRIDGE",
    "TOKEN_BRIDGE_SENTENCE",
    "legacy_managed_instruction_body",
    "managed_body_errors",
    "plan_instruction_cover",
    "read_runtime_skill_catalog",
    "skill_catalog",
    "vietnamese_letters",
    # Story 8.6
    "CLI_RESOLUTION_ORDER",
    "CMD_LAUNCHER",
    "HOST_CLI_COMMANDS",
    "HOST_MCP_CONFIG_FILES",
    "LAUNCHER_EXECUTABLES",
    "LAUNCHER_EXIT",
    "LAUNCHER_MARK",
    "LAUNCHER_MARK_SCAN_BYTES",
    "POSIX_LAUNCHER",
    "PS_BEGIN",
    "PS_EXE",
    "UXUI_BIN_ENV",
    "CliCandidate",
    "McpServerDecl",
    "ResolutionStep",
    "cli_candidates",
    "cli_resolution_text",
    "launcher_files",
    "mcp_server_decls",
    "not_resolvable_message",
    "render_powershell_script",
    "ALL_SKILL_DIRS",
    "HOST_DISPLAY_NAMES",
    "HOST_ONLY_SKILL_FILES",
    "HOST_SKILL_READ_DIRS",
    "SkillCover",
    "SkillProjection",
    "duplicate_skill_sources",
    "minimal_skill_dirs",
    "plan_runtime_projection",
    "plan_skill_cover",
    "project_skills",
    "read_runtime_skill_tree",
    "runtime_skill_files",
    "ADAPTER_HOST_SKILL_DIRS",
    "ADAPTER_SKILL_DIRS",
    "CLAUDE_MARKETPLACE_REL",
    "CODEX_MARKETPLACE_REL",
    "HOST_MARKETPLACE_RELS",
    "AdapterBuild",
    "GEMINI_COMMAND_GROUP",
    "GEMINI_MANIFEST_KEYS",
    "gemini_adapter_errors",
    "gemini_command_errors",
    "gemini_command_name",
    "gemini_manifest_errors",
    "user_invocable_skills",
    "CONTRACT_METADATA_FIELDS",
    "HOST_IMPLICIT_INVOCATION_FLAGS",
    "HOST_INSTRUCTION_FILES",
    "HOST_SKILL_DIRS",
    "SKILL_NAME_RE",
    "SKILL_SPECS",
    "InvalidSkillName",
    "SkillCheckError",
    "SkillReadRequest",
    "SkillTreePlan",
    "SkillsListRequest",
    "WORKFLOW_CONTRACT_REL",
    "build_adapter_files",
    "check_skills",
    "collect_skill_files",
    "contract_managed_body_errors",
    "contract_description_budget",
    "contract_skill_names",
    "contract_skills",
    "description_errors",
    "implicit_invocation_disabled",
    "invocation_flag_errors",
    "list_skills_data",
    "managed_instruction_body",
    "parse_workflow_contract",
    "plan_skill_tree",
    "plan_host_projections",
    "projection_flag_errors",
    "read_canonical_skills",
    "read_skill_dirs",
    "read_text_tree",
    "read_workflow_contract",
    "render_skill",
    "render_skill_policy_files",
    "render_skills",
    "run_skill_read",
    "run_skills_list",
    "skill_metadata_values",
    "skills_runtime",
    "workflow_contract_errors",
    "workflow_contract_schema",
]
