# uxui_cli/context — status, doctor, agent context and Rule lookup services

Story 4.1a (FR-14; AD-1, AD-23). Replaces the flat `uxui_cli/context.py` (deleted) and takes
`project_status` / `project_doctor` out of `lifecycle.inspect`. Read-only: never writes to a Consumer repo.

## Imports (AD-1)

- May import only these barrels: `rules`, `config`, `hosts`, `tokens`, `lifecycle.inspect` (child barrel,
  read-only), `frameworkdata`, `kernel`. Never the `lifecycle` barrel, `verify`, `release`, `mcp`, `cli`, `tools/`.
- Imported by `cli` and `mcp` only through this barrel (`from uxui_cli.context import ...`).
  `lifecycle` never imports `context`: `cli` calls `detect_stack` and passes the result to `init_project` (AD-6).
- `find_repo_root` belongs to `kernel`; this barrel does not re-export it.

## Files

| File | Concern |
|---|---|
| `__init__.py` | Barrel: request types, `run_*` services, the alpha.1 functions they wrap. |
| `requests.py` | `StatusRequest`, `DoctorRequest`, `ContextRequest`, `RulesRequest`, `RULE_LEVELS`. Every parameter default lives here (AD-23); Story 4.3: argument names, `choices` and CLI-only flags are declared here with `kernel.request_arg` / `CLI_ONLY_FLAGS`. |
| `service.py` | `run_status`, `run_doctor`, `run_context`, `run_rules` (one typed request in, the Envelope's result part out); `doctor_is_healthy` (exit status of `doctor`), `rules_runtime` (Story 3.3: `frameworkdata.open_runtime`). |
| `status.py` | `project_status`: Lock, Pin, config, adapters, Managed drift (paths and Ownership readers from `lifecycle.inspect`). Story 2.12: config not an object → `CONFIG_INVALID`; no Lock → `installedVersion` null. `problems=[]` collects the coded error of each unreadable file instead of raising. |
| `doctor.py` | `project_doctor`: findings, duplicate Skill sources, Host CLI probes. Story 2.8: a damaged open Journal (`lifecycle.inspect.journal_problem`) gives the `INCOMPLETE_TRANSACTION` finding the reason and `command: "uxui repair --apply"`. Story 8.4: one `DUPLICATE_SKILL_SOURCE` finding (`host`, `directories`, `skills`) per installed Host reading the same Skill from two project folders (`hosts.duplicate_skill_sources`). Story 8.7: `DUPLICATE_INSTRUCTION_SOURCE` findings from `instruction_check.py`. Story 8.11: user-level duplicates from `user_skill_check.py`; the alpha.1 `.claude-plugin/skills` / `.codex-plugin/skills` scan and the `duplicateSkillConflicts` field are gone. Story 5.8: `config_arg` (`doctor --config`, CLI only) and the config findings of `doctor_config`. An unreadable config, Lock or Ownership manifest is one finding each, the other checks still run (`tests/test_cli_unreadable_files.py`). |
| `doctor_config.py` | Story 5.8 (FR-24; E2E-03): `load_doctor_config` (project config or `--config`, converted in memory, None when absent/invalid); `adapter_findings` — `ADAPTER_UNUSABLE` per (App scope in scope, Source adapter) reading none of its File UI (`config.select_ui_files` + `SOURCE_ADAPTER_SUFFIXES`, never `verify`; fields `appScope`, `adapter`, `uncheckedUiFileCount`); `host_findings` — `HOST_NOT_AVAILABLE` per `agentIntegration.hosts` Host whose `hosts.HOST_COMMANDS` command is not on PATH (field `host`; a Host whose command is None, Antigravity, is skipped). Warning codes: `doctor` keeps `ISSUES_FOUND` and its alpha.1 exit. Story 7.1a: `token_bridge_digest` → Envelope `tokenBridgeDigest` (`tokens.bridge_digest` of the file at `paths.tokenBridge`, next to an external config; None without one), the value a reviewer copies into `approvedDigest`. Story 7.3a: `token_roles_unmapped` → Envelope `tokenRolesUnmapped` (App scope in scope using the bridge → contrast pair roles its effective mapping leaves out; pairs of the project Runtime, else the bundled one). |
| `user_skill_check.py` | Story 8.11: `user_duplicate_findings(root, hosts, home, env)`: one P1 `DUPLICATE_SKILL_SOURCE` finding (`host`, `directories` [project folder, user-level folder], `skills`, `scope: "user"`) per installed Host reading a Skill in the project and in a user-level Skill folder or enabled Claude Code plugin. Reads only what `hosts` names; a missing or unparsable plugin file drops that source. |
| `instruction_check.py` | Story 8.7: `instruction_duplicate_findings(root, hosts)`: one P2 `DUPLICATE_INSTRUCTION_SOURCE` finding (`host`, `files`) per Host reading the Managed block from two instruction files (manifest `managedBlocks`, `CLAUDE.md` imports, relative symlinks; read only). |
| `cli_check.py` | Story 8.6 (FR-28, AD-2): `cli_resolution` (Envelope `cliResolution`; `CLI_NOT_RESOLVABLE` findings `not-found` with the three steps tried, `inside-project` per refused candidate), `mcp_server_findings` (`mcp-server-inside-project`, names Host, config file, server; read only; a symlinked config or config dir is followed inside the project roots, else `mcp-config-symlink-external`), `host_probes` (through `kernel.host_version`, never an executable inside the project). Filesystem only: no candidate is ever started. |
| `agent_context.py` | `resolve_context`: config, Pin status, stack, applicable Rules, gaps for agents. Story 2.12: Runtime = `vendor/rulebook/` with a Lock, else bundled; `packagePath`/`packageManifestSha256` ignored, no Lock → `UNINITIALIZED`. |
| `precedence.py` | Story 5.5 (FR-54): `POLICY_PRECEDENCE` (3 tiers: mandatory floor → Project rules → other Framework Rules, same order as Rule `EXC-001`), `ranked_rules` (`rules.floor_first`; `mandatoryFloorRuleCount`), `project_rules` (`projectRules` by `path`/`section`/`summary` only, no file read). |
| `rule_page.py` | Story 4.4 (MV-08): `paginate_rules` (page of `RulesRequest.page_size`, `nextCursor` while more remain), opaque cursor (offset + filter digest; another query's or a garbage cursor → `INVALID_ARGUMENTS`). |
| `rule_summary.py` | Story 9.4 (FR-27; E2E-06, MV-09): `shape_rules` — `run_context`'s Rule entries cut to ID, level, title (`SUMMARY_FIELDS`); free text shared by every Rule goes once into `rulesCommon`; adds `ruleDetail`, `fullRuleLookup`. `ContextRequest.full` (`--full`, MCP `full`): alpha.1 entries. |
| `scope_trim.py` | Story 9.4 AC 5 (FR-27; AD-1, AD-5, AD-9): `trim_app_scopes` — by default, when the config declares `scopes`, every key stays and only per App scope list values are cut: `--app-scope` keeps that App scope's entries (`config.scopes`/`.sourceRoots`, `detectedStack.appScopes`/`.workspaces`/`.suggestedSourceRoots`/`.unsupportedExtensions`, `appScopeProfiles`); without it `config.scopes` = name, Profiles, `uiFileCount` (`config.select_ui_files`; never `verify`), other lists names only, source root lists empty. Adds `appScopeDetail`. `--full` and alpha.1 configs: unchanged. |
| `rule_query.py` | `query_rules` (profile, Task hint, level, Rule ID filters). Story 9.1: the Task hint goes through `rules.match_task_hint` with the keyword table of the same Runtime (`rules.load_task_hints`). An unknown `profile` or `rule_id` is `INVALID_ARGUMENTS` with `suggestions`. `matchedKeywords`: keywords the hint matched; `taskRulesInOtherProfiles`: Rules it selects that the Profile filter leaves out (one gap in `resolve_context`). |
| `stack.py` | Story 5.2 (FR-24; MV-11, TR-01..03): `detect_stack(root, scan=None)` — `hasUi` needs a File UI or a UI framework (script files and `vite` alone are `no-ui`); workspaces (`config.list_workspaces`), one proposed App scope per UI workspace (`src` path, frameworks, Tailwind version from `package.json`, component libraries: radix, shadcn via `components.json`, mui, antd; Profiles from `config.detect_profiles`); a repo without workspaces is one App scope; a directory in no workspace is never proposed. alpha.1 top-level fields kept; `filesScanned`/`boundedScanCapped` removed (no file cap). `project_workspaces(scan)`. `suggestedGeneratedRoots`: `config.SEEDED_GENERATED_ROOTS` that are real directories (no symlink). alpha.13: the `sourceRoots` proposed are the first-level directories that really hold File UI, `src` first (not served assets or test-only directories); templates that write HTML count as File UI but do not alone make `hasUi`. |
| `config_seed.py` | Story 5.3 (FR-24, FR-53; AD-6, AD-9; E2E-03, TR-03): pure `seed_config(stack)` → `{config, warnings}`: (plus `notes` for a `no-ui` repo with script files, shown in `migrationNotes`); one `scopes` item per proposed App scope (`sourceRoots`, one Profile: most signals, else `suggestedProfile`; `adapters` = `config.usable_adapters` of its File UI); File UI but no usable adapter → `inScope: false` + `outOfScopeReason`; root `profiles`/`sourceRoots` = union, `adapters` = union of in-scope ones; `SOURCE_ADAPTER_MISSING` warning per App scope with unread suffixes. `cli` passes it to `init_project(config_seed=)`; used only when `init` creates the config (AD-9). `stack.py` adds per App scope `uiExtensions`/`unsupportedExtensions` and top-level `unsupportedExtensions` (App scope → suffixes). `generatedRoots` = stack `suggestedGeneratedRoots` in every branch (only roots that exist; `--profile` keeps them). File UI outside the seeded `sourceRoots` give a `SCOPE_EXCLUDED` warning with their count. |
| `stack_scan.py` | Story 5.2: `scan_project` — one `os.walk`, `config.STACK_SCAN_SKIPPED_DIRS` cut before entering; opens only `package.json` and the root `pnpm-workspace.yaml` (`read_text_file`); unreadable manifests go to `manifestErrors`. Also left out: a directory holding `pyvenv.cfg`, `target` beside a Rust/Maven manifest, and in a git work tree the files git ignores (`kernel.git_check_ignore`, once). |
| `update_check.py` | `check_update(project, channel, catalog)`: compares version and Channel with a release manifest; a missing or malformed one is an error. |
| `scope_profiles.py` | Story 5.2 (AD-9): `app_scope_profiles(cfg, scan)` (Profiles per App scope of a loaded config) and `proposed_scope_profiles(stack)`; `context` and `doctor` report them in `appScopeProfiles`, report only. Story 5.4: `app_scope_rule_profiles` — Profiles of `uxui context --app-scope <name>` (detected ∪ declared ∪ `all`; unknown name `UNKNOWN_APP_SCOPE`); the context adds `appScope` and `ruleProfiles` only with the flag. |

## Rules

- Story 4.1a moved alpha.1 code unchanged (messages, field order, Reason codes). The MCP replay
  (`tests/test_mcp_replay_public.py`) runs them on each Reference consumer (`consumers/*`).
- `cli` builds a request from its arguments and calls a `run_*` service; it holds no finding or status
  logic and declares no default for a service parameter (argparse `SUPPRESS`, the request default applies).
- `ContextRequest.strict_pin` defaults to `True` (alpha.1 `uxui context`). Since Story 4.1b MCP `uxui_context`
  calls `run_context` with the same request and default (alpha.1 MCP passed `False`), so a Pin or API mismatch
  stops both with `PIN_MISMATCH` / `API_INCOMPATIBLE`. `request_from` builds any request dataclass (`cli` uses
  it for the `verify` and `hosts` requests too).
- Story 4.4: `run_rules` returns one page; `RULES_PAGE_SIZE` (50) is the `page_size` default, `internal` (no CLI
  flag, no MCP argument); `cursor` is `uxui rules --cursor` and `uxui_rules` `cursor`. `matchedCount` counts all matches.
  `run_rules` and `resolve_context` results carry `runtimeTrust` (`frameworkdata.RUNTIME_TRUST_FIELD`, the
  `OpenedRuntime.trust` of the Runtime read).
- `rules_runtime` is `frameworkdata.open_runtime` with the catalog `cli` passes (Story 3.3; no Lock: `cli-bundled`). `context` no longer reports `V3_PINNED_OK`.
- Story 9.1 (FR-26): no keyword table and no substring matching here. Story 9.2: `query_rules` calls
  `rules.require_task_hint_match`, so `context` and `rules` (CLI and MCP) refuse a Task hint with no keyword match:
  `TASK_HINT_NO_MATCH`, exit 2, `suggestions` in the error Envelope; a blank or absent hint filters nothing.
  The barrel re-exports `TASK_HINT_NO_MATCH` for `mcp` (which never imports `rules`). Known alpha.1 gap kept on purpose: `doctor`
  probes Host CLIs with `subprocess` here, not through `kernel`.
- Story 9.4: every alpha.1 field of the `context` result stays; only fields are added. Budget: ≤ 8 KB per
  `uxui context --task <hint> --json` for every Skill default hint and Story 9.3 question (`saas-erp-crm`). App scope
  cut: `scope_trim.py` (`resolve_context(full=False)`); ≤ 8 KB also on the 9-App-scope monorepo fixture
  (`tests/test_context_app_scope_compact.py`).
- Story 5.5 (FR-54, AD-5): `policyPrecedence` changed from alpha.1's 5 items to the 3 tiers; `rules` (and the
  summary ID lists) list the floor first; added fields `projectRules`, `mandatoryFloorRuleCount`. Project rules never
  reach `verify` (its Envelope is the same with or without them).
- Files ≤ 300 lines; this file ≤ 150 lines.

Tests: `tests/stack/` (Story 5.2; 5.3: `test_init_config_seed.py`), `tests/test_init_adapter_seed_baseline.py` (E2E-03 `init` half), `tests/test_doctor_adapter_host_baseline.py`, `tests/test_doctor_config_findings.py` (E2E-03 `doctor` half, Story 5.8), `tests/test_doctor_token_roles_unmapped.py` (Story 7.3a), `tests/test_stack_detection_baseline.py` (MV-11), `tests/test_context_package.py`, `tests/test_mcp_replay_public.py`, `tests/test_v4_mcp.py`, `tests/test_v4_recovery.py`,
`tests/test_mcp_cli_parity.py`, `tests/test_rules_task_hints.py`, `tests/test_task_hint_baseline.py`, `tests/test_task_hint_no_match.py`, `tests/test_context_compact.py`, `tests/test_context_app_scope_compact.py`, `tests/test_context_project_rules.py`.
