# uxui_cli/hosts — Host tables, Projection, Managed block body, Skill and adapter generators

Story 2.1b (FR-8; AD-1, AD-8, AD-16). Owns which files each Host reads; never writes to the Consumer repo.
Story 8.1 (FR-56; AD-15, AD-22): owns the Workflow contract and the build-time Skill / Host adapter generators.
Story 8.2 (FR-56, FR-33): the Workflow contract is the only source of the Skill catalog (schema version 2).
Story 8.3 (FR-30; SA-06, SA-09): Skill activation gating: description sentences and no-implicit-invocation flags.
Story 8.4 (FR-31; AD-16; SA-13): the Projection goes into the smallest set of Skill folders covering the selected Hosts.
Story 8.6 (FR-28; AD-2; SA-02): the `uxui` CLI resolution order, the Host MCP config files, the Claude Code launchers.
Story 8.7 (FR-32, FR-28; AD-8, AD-16; SA-14, SA-18): the Managed block body and the smallest set of instruction files.
Story 8.8 (FR-29; AD-16; SA-03, SA-04): Host-installable marketplaces (Claude Code `.claude-plugin/`, Codex schema); adapter `SKILL.md` = canonical bytes.
Story 8.9 (FR-29; AD-15, AD-16; SA-05, SA-15): Gemini CLI adapter keeps to its spec (one command per user-invocable Skill); no Antigravity adapter.
Story 8.11 (FR-31; AD-16, AD-23; SA-13): user-level Skill folders and Claude Code plugin records per Host, each with its checked doc URL.

## Imports (AD-1)

- Imports only `kernel` and `frameworkdata` (barrels). The spine also allows `rules`; no code needs it yet.
- Imported by `lifecycle`, `cli`, `mcp` and `tools/` (Story 8.1 generators) only through this barrel.

## Files

| File | Concern |
|---|---|
| `__init__.py` | Barrel. Import only from here: `from uxui_cli.hosts import ...`. |
| `table.py` | Story 8.4: `HOST_SKILL_READ_DIRS` (Host → every Skill folder it reads, preferred first), `HOST_SKILL_DIRS` (its first), `ALL_SKILL_DIRS` (zone; `.gemini/skills` included for AD-25), `HOST_DISPLAY_NAMES`, `HOST_ONLY_SKILL_FILES` (Codex `agents/openai.yaml`). `HOST_INSTRUCTION_FILES` (Host → instruction file, alpha.1 values). Story 8.7: `HOST_INSTRUCTION_READS` (Host → every instruction file it reads; Antigravity reads `AGENTS.md` and `GEMINI.md`), `IMPORTING_INSTRUCTION_FILES`. Story 8.3: `HOST_IMPLICIT_INVOCATION_FLAGS` (Host → its no-implicit-invocation flag; None for Gemini CLI and Antigravity, which have none) and the only declaration of the flag names. Story 5.8: `HOST_COMMANDS` (Host → CLI command, None for Antigravity, which has no CLI; `doctor` `HOST_NOT_AVAILABLE`). |
| `activation.py` | Story 8.3: `description_errors(name, description)` (a `Use when` and a `Do not use` sentence, ≤ 1024 chars), `implicit_invocation_disabled(entry)` (`mode` is `explicit-write`), `skill_policy_files(entry)` (Codex `agents/openai.yaml`), `invocation_flag_errors(files, contract, host_dirs)` (pure; names Skill, Host and flag; Hosts without a flag are skipped). |
| `projection.py` | Story 8.4: pure `project_skills(runtime_tree, hosts)` → `SkillProjection` (files, cover; a Host-only file only where its Host reads; no bundled fallback), `runtime_skill_files`, reader `read_runtime_skill_tree`, `plan_runtime_projection`, `plan_host_projections` (files only), `collect_skill_files`. Story 8.3: `projection_flag_errors(runtime_root, contract)`. |
| `skill_cover.py` | Story 8.4: `minimal_skill_dirs`, `plan_skill_cover` → `SkillCover` (`report()`: `directories`, `skipped` with reason, unavoidable `duplicates`), `duplicate_skill_sources` (pure check behind `doctor`'s `DUPLICATE_SKILL_SOURCE`). |
| `user_skill_sources.py` | Story 8.11: `HOST_USER_SKILL_DIRS` (Host → `UserSkillDir` base `home`/`claude-config` + rel + doc URL; Antigravity also `~/.gemini/config/skills` and legacy `~/.gemini/antigravity/skills` from its docs), `HOST_USER_PLUGIN_SOURCES` (Claude Code only), pure `user_skill_dirs(hosts, home, env)` (`CLAUDE_CONFIG_DIR`), `claude_plugin_files` (`CLAUDE_CODE_PLUGIN_CACHE_DIR`), `claude_plugin_skill_dirs(installed, settings, project_roots)` (`installPath/skills` of records enabled `true` in user `enabledPlugins`; `project`/`local` scope only for this `projectPath`; malformed → skipped; never a glob), `user_duplicate_skill_sources` → `UserSkillDuplicate`. No disk IO. |
| `managed_block.py` | `managed_instruction_body(runtime_version, hosts, profiles, catalog=())`: the body text only. Story 8.7: four sections (CLI resolution order, `| Skill | Use when |` table over the Projection folders, no-UI rule, Token bridge sentence); `legacy_managed_instruction_body` (alpha.1 six lines, recovery proof only). |
| `managed_block_check.py` | Story 8.7: `managed_body_errors(body)` names each missing section or sentence, an absolute path, Vietnamese letters (`vietnamese_letters`); `contract_managed_body_errors(contract)` runs it for every Host combination (called by `tools/validate_skills.py`). |
| `skill_rows.py` | Story 8.7: `SkillRow(name, use_when)`, `skill_catalog(contract)` (lenient: schema 1 contracts have no description), `read_runtime_skill_catalog(runtime_root)` (the target Runtime's contract, `()` when none; AD-16). |
| `instruction_cover.py` | Story 8.7: pure `instruction_imports(rel, text)` (whole `@file` lines outside code fences; only `CLAUDE.md`), `plan_instruction_cover(hosts, imports, links)` → `InstructionCover` (`report()`: `files`, `skipped` with reason and `coveredBy`, unavoidable `duplicates`), `duplicate_instruction_sources` (behind `doctor`'s `DUPLICATE_INSTRUCTION_SOURCE`). No disk IO. |
| `skills.py` | Story 4.1b: Skill catalog services of `uxui skills list` and MCP `uxui_skills_list` / `uxui_skill_read`: `SkillsListRequest`, `SkillReadRequest` (every default here, AD-23), `run_skills_list`, `run_skill_read` (`InvalidSkillName` for a name outside `SKILL_NAME_RE`), `list_skills_data(runtime)`, `skills_runtime` (Story 3.3: the `OpenedRuntime` of `frameworkdata.open_runtime` when it has Skills, else the CLI payload; Story 4.4: both results carry `runtimeTrust` of that Runtime). Moved from alpha.1 `mcp_server.py` / `main.py`. |
| `workflow_contract.py` | Workflow contract reader (AD-22 owner): `WORKFLOW_CONTRACT_REL`, `parse_workflow_contract(text)`, `read_workflow_contract(root)`, `contract_skill_names`, `contract_skills` (name → entry), `contract_description_budget` (default 6000), `skill_metadata_values(entry)`, `CONTRACT_METADATA_FIELDS`, `workflow_contract_schema()`, `workflow_contract_errors(obj)`. Story 8.2: any schema error or a Skill named twice → `InvalidError` `WORKFLOW_CONTRACT_INVALID` (exit 2). |
| `workflow-contract.schema.json` | Story 8.2: JSON Schema of the contract, `schemaVersion` 2 (package data). Skill entry: `name`, `release`, `mode` (`read-only` / `write` / `explicit-write`), `defaultTaskHint`, `defaultProfile`, `userInvocable`, `description`; root `descriptionBudget`. |
| `skill_specs_alpha.py`, `skill_specs_beta.py` | Story 8.1: Skill bodies (triggers, steps, write scope, examples) by `name`. Story 8.2: no `release`, `mode`, `description` or Task hint here. |
| `skill_render.py` | Skill content: `SKILL_SPECS`, `render_skill(entry, spec, generator, state_machine=)`, `render_skills(contract, generator)` → `{"<name>/SKILL.md": text}` in contract order. Story 8.2: frontmatter and `metadata` from the contract entry, workflow path from `stateMachine`, `--task` = `defaultTaskHint`. Story 8.3: `disable-model-invocation: true` for `explicit-write`; `render_skill_policy_files(contract)` → `{"<name>/agents/openai.yaml": text}`. |
| `skill_tree.py` | Story 8.2 (TP-07): `plan_skill_tree(rendered, on_disk, adapter_copies)` → `SkillTreePlan` (created / updated / deleted / unchanged Skill dirs, stale Host adapter copies, `report_line`). Story 8.3: `read_skill_dirs(skills_root)` (every file of each Skill dir). |
| `adapter_render.py` | Story 8.1: Host adapter files: `build_adapter_files(canonical_skills, contract, generator=, skills_generator=)` → `AdapterBuild` (files under `adapters/`, `replaced_dirs` the writer empties first, summary, report line); `project_skill_text` re-stamps the marker; `ADAPTER_SKILL_DIRS`. Story 8.2: projects only the contract's Skills. Story 8.3: `codex/skills/<name>/agents/openai.yaml` for `explicit-write`; `ADAPTER_HOST_SKILL_DIRS`. Story 8.8: `CLAUDE_MARKETPLACE_REL`, `CODEX_MARKETPLACE_REL`, Codex marketplace/manifest schema, `codex/uxui-compat.json`, `RETIRED_ADAPTER_FILES` (writer deletes), Skill copies byte-equal to `skills/` (no marker re-stamp; catalog marker kind `canonical-copy`). |
| `gemini_spec.py` | Story 8.9: Gemini CLI extension reference (geminicli.com/docs/extensions/reference): `GEMINI_MANIFEST_KEYS`, `gemini_manifest_errors(manifest)`, `gemini_command_errors(files, contract)` (exactly one `commands/uxui/<name>.toml` per user-invocable Skill, `prompt` required), `user_invocable_skills`, `gemini_command_name` (pure); `gemini_adapter_errors(root, contract)` reads `adapters/gemini/` (called by `tools/validate_skills.py`, `tools/host_adapter_status.py`). `adapter_render` writes `gemini/uxui-compat.json` (`runtimeApiRange`), no `skills`/`commands` key, and lists `antigravity` in `replaced_dirs` (deleted, nothing written). |
| `adapter_mcp.py` | Story 8.1: `adapters/mcp/` files (`mcp_adapter_files(generator)`): config example and README. Edit the README wording here. |
| `cli_resolution.py` | Story 8.6: `CLI_RESOLUTION_ORDER` (the only declaration: `UXUI_BIN`, `uxui` on PATH, `~/.local/bin/uxui`), `cli_resolution_text`, pure `cli_candidates(env, home, windows=)`, `mcp_server_decls(host, config_file, text)` (JSON `mcpServers` / TOML `mcp_servers`; ValueError on a parse error). `table.py` gains `HOST_MCP_CONFIG_FILES`, `HOST_CLI_COMMANDS`. |
| `launcher_text.py`, `launcher_posix.py`, `launcher_windows.py`, `launcher_render.py` | Story 8.6: `adapters/claude/bin/uxui` (POSIX `sh`), `bin/uxui.cmd` (Windows PowerShell inside the `.cmd`) and the adapter README, rendered from the order; `LAUNCHER_MARK`, `LAUNCHER_EXIT` (from the Reason code), `launcher_files(generator)`, `LAUNCHER_EXECUTABLES`. Same location rule as `kernel.check_cli_location`. |
| `skill_check.py` | Story 8.1: Skill check: `read_canonical_skills(skills_dir, require_dir=)` (the only reader) and the pure `check_skills(skill_texts, contract)` → `{"status": "PASS", "count", "skills"}`; `SkillCheckError` (alpha.1 messages). Story 8.2: `metadata` and `description` must equal the contract entry. Story 8.3: description gate, `disable-model-invocation` follows `mode`; `read_text_tree(root, rel_dir)`. |
| `skill_refs.py` | Story 8.10 (FR-33; SA-17, SA-20): pure reference checks over Skill texts. `skill_path_errors(texts, tree_paths)` (code spans with a folder or file extension must exist in the installed Consumer repo; `skill_path_refs`), `skill_command_errors(texts, commands)` (`uxui <command> [<sub>] --flag` and bare-flag spans against a `CliCommandTable`), `skill_rule_errors(texts, rule_ids)` (`MED-001`, `RSP-001..004`, `MED-*`); `skill_task_hint_errors(texts, contract)` (`--task` = the Skill's `defaultTaskHint`) and `description_budget_errors(contract)` (summed descriptions ≤ `descriptionBudget`), both run by `check_skills`. |

## Rules

- Functions return content (paths, bytes, text). Writing, Journal and hashing belong to `lifecycle`.
- Managed block markers, parsing and merging stay in `lifecycle` (`uxui_cli/lifecycle/managed_block.py` since Story 2.1c; AD-8).
  No `uxui:managed` marker text here.
- Story 2.1b moved alpha.1 code unchanged. Known alpha.1 gaps kept on purpose, fixed by later stories:
  `gemini` mapped to `.gemini/skills` and `collect_skill_files` fell back to the CLI install's Skills; Story 8.4
  fixed both (AD-16).
- Story 4.1b: `skills.py` reads the project's installed Runtime (never writes). MCP `uxui_skill_read` and the
  `uxui://skills` resource now pick the Runtime like `uxui skills list` (alpha.1 MCP needed `rule-index.json`).
- Story 8.1: `tools/build_skills.py`, `tools/build_adapters.py`, `tools/validate_skills.py` are shells: they call
  this barrel and write or print the result. No Host table or Skill list is declared in `tools/`. The generators
  pass their own path as `generator` (the marker text), so the output bytes equal the pre-move ones.
- Story 8.1: the Skill check takes every input from outside `hosts` as a parameter (later: CLI commands and
  flags, the Consumer repo tree after install, Story 8.10); `hosts` never imports `cli` or `lifecycle`.
- Story 8.10: a Skill names Consumer paths in full (`vendor/rulebook/...`), only real `uxui` commands and flags, only Rule
  IDs of the Rulebook, and only its own `defaultTaskHint` after `--task` (no placeholder). The checks needing the installed
  tree, the CLI command table or the Rule IDs run in `tests/hosts/`; the rest run in `tools/validate_skills.py`.
- Story 8.2: change a Skill's catalog data only in `workflows/workflow-contracts.json`, then run `tools/build_skills.py`
  and `tools/build_adapters.py`. Every marker they write names the contract (`Source: workflows/workflow-contracts.json.`,
  catalog `sources` in `tools/generated-files.json`). `build_skills` deletes `skills/<dir>` and `adapters/<host>/skills/<dir>`
  outside the contract and prints the counts; an invalid contract prints a JSON error and exits 2 before any write.
- Story 8.3: the no-implicit-invocation flags are derived only from the contract `mode` (`explicit-write`); never add a
  flag field to the contract or a Skill body. `tools/validate_skills.py` checks them in the Projection and the adapters.
- The Managed block body never holds an absolute path. Agent-facing text is English.
- Story 8.6: change the resolution order only in `cli_resolution.py`; the launchers, `doctor` and the README follow it.
  The launchers hold no absolute path and never start themselves; doctor never runs a candidate (filesystem only).
- Story 8.7: the block goes once into the smallest set of instruction files covering the Hosts (fewest duplicates, then
  table order). A file that imports (or is a symlink to) another instruction file gets no block; `lifecycle` reads the
  import lines and links and passes them in. The Token bridge sentence is written here until Story 7.1b owns it.
- Files ≤ 300 lines; this file ≤ 150 lines.

Tests: `tests/test_hosts_config_move.py`, `tests/test_mcp_package.py`, `tests/test_mcp_cli_parity.py`,
`tests/test_hosts_generator_move.py`, `tests/test_hosts_generator_parity.py` (Story 8.1),
`tests/test_workflow_contract.py`, `tests/test_skill_generator_contract.py` (Story 8.2),
`tests/test_skill_activation_gate.py`, `tests/test_skill_activation_generator.py`, `tests/test_sa06_skill_descriptions_baseline.py` (Story 8.3),
`tests/test_skill_projection_minimal.py`, `tests/test_skill_projection_migration.py`, `tests/test_skill_projection_baseline.py` (Story 8.4),
`tests/test_cli_launcher_locations.py`, `tests/test_sa02_cli_resolvable_baseline.py` (Story 8.6),
`tests/test_managed_block_complete.py`, `tests/test_managed_block_hosts.py`, `tests/test_managed_block_upgrade.py`,
`tests/test_sa14_managed_block_baseline.py` (Story 8.7),
`tests/test_sa03_sa04_host_marketplaces_baseline.py`, `tests/test_host_adapter_install_ci.py`, `tests/test_host_install_probe.py` (Story 8.8;
real install: `tools/host_install_probe.py`, `.github/workflows/host-install.yml`, pins in `.github/host-install/`),
`tests/test_gemini_antigravity_adapters.py`, `tests/test_host_adapter_status.py`, `tests/test_sa05_host_adapter_status_baseline.py` (Story 8.9;
status file: `tools/host_adapter_status.py` → `docs/status/host-adapters.json`, schema `tools/host-adapter-status.schema.json`).
`tests/hosts/test_skill_references.py`, `tests/hosts/test_skill_catalog_rules.py` (Story 8.10; helpers in `tests/hosts/`).
`tests/test_fnd001_token_bridge_text.py` (Story 7.1b: Token bridge sentences in the Managed block, Skills `uxui-build` / `uxui-verify`, Gemini command `description` = `adapter_render.GEMINI_DESCRIPTION`).
