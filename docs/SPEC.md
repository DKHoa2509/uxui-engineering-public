> **SUPERSEDED — đã bị thay thế** by [`_bmad-output/planning-artifacts/prds/prd-uxui-engineering-2026-12-11/prd.md`](../_bmad-output/planning-artifacts/prds/prd-uxui-engineering-2026-12-11/prd.md) (audit `DOC-05`). Kept as history only: its status lines do not describe the current code.

# UXUI Engineering Framework v4 — Technical & Product Specification

**Document:** SPEC-004 · 1.0-draft · 2026-12-08  
**Status:** Proposed for review; not implemented; no publication authorized.  
**Baseline:** Universal UX/UI Rulebook v3.0.0-rc.1.  
**Product name:** `uxui-engineering` (working name; availability and trademark not checked).

## 1. Product vision and scope

A GitHub-distributed, agent-native UX/UI engineering framework for developers, designers, AI coding agents and enterprise reviewers. Install once, initialize each project, discover relevant workflows, enforce rules through deterministic tools, and update through reviewed releases. A plugin is a delivery surface, not the authority for design policy. A coding agent is a workflow executor, not a compliance certifier.

Primary users: individual developers, product teams, design-system owners, platform engineering, CTO/architect and security reviewers. Primary targets: Claude Code, Codex and Gemini CLI. First-class application scope: web marketing/e-commerce/booking and SaaS/ERP/CRM; native guidance retained, native enforcement not promised. Cursor, Antigravity, Copilot, MCP and centralized SaaS management follow only after core adoption. No proprietary orchestration service or paid API required for deterministic checks. Model subscriptions are independent.

### 1.1 Product success

- A new developer installs via a trusted GitHub release or supported host plugin mechanism and initializes a repo without manually copying documents.
- Normal UI requests discover relevant skills; explicit invocations remain available when inference fails. Backend-only tasks do not trigger unrelated UI work.
- UI tasks use the project's actual tokens, components, approved profiles and pinned policy; verification is reproducible without an AI model.
- Existing repositories retain their instructions, local brands, business code, exceptions and history through update and uninstall.
- A reviewer can reproduce two real release transitions, validate manifests, inspect CI and evidence, and distinguish FAIL, NOT_RUN, N/A and PASS.

## 2. Baseline assessment (verified from supplied source archive)

Source `universal-ux-ui-rulebook-v3.0.0-rc.1-source.zip` has 139 members. It contains `tools/install.py`, `tools/verify.py`, `tools/build_tokens.py`, `tools/build_rule_index.py`, `tools/lint_consumer.py`, `tools/browser_smoke.py`, `tools/mutation_tests.py`, `tools/release.py`, `tools/release_gate.py`, `schemas/design.config.schema.json`, `rule-index.json`, two web consumers, agent instruction stubs, CI example and token bundles. Existing installer accepts an extracted distribution and a manifest digest, stages replacement of `vendor/rulebook`, and validates before/after swap; it does not fetch releases, register skills, migrate project configuration, retain historical versions, coordinate concurrent updates or implement uninstall.

Existing project config is root `design.config.json` schemaVersion 1, containing rulebookVersion, tier, product, platform, profiles, owner, sourceRoots/generatedRoots, adapters, modes, accessibility, references to exceptions/performance/support and status. Keep these field meanings; do not silently move or reinterpret them. Existing code imports `vendor/rulebook/tokens/tokens.css` and `runtime.css`; preserve those paths in first migration or provide explicit reviewed compatibility transition.

Baseline report (author-generated, previous execution, not rerun now): 127 rules, 359 base tokens, 12 mode tuples, 1,092 declared contrast checks, Chromium 112/112, V-01..20 with 52 subcases, two synthetic web consumers. RG-03 local PASS; RG-01/04/05/07/08 PARTIAL; RG-02/06/09/10 BLOCKED. Keep these as historical evidence; no inheritance of PASS into v4. Stylelint/ESLint presets not executed, DTCG subset only, no native/real AT/hosted CI/product backend or independent audit. Prior 66 finding dispositions must be preserved and reassessed. Rights notice is not a redistribution license.

## 3. System architecture

Five layers: (1) canonical standards/tokens/profiles, (2) portable skills and workflow contracts, (3) host adapters, (4) CLI/lifecycle/verification, (5) GitHub release and consumer CI. One canonical source generates host-specific packages; no hand-maintained copies of rule text. Existing Python core reused initially, with a portable Python CLI (`uxui`) and optional Node launcher after dependency/registry testing. No shell pipe-to-execute installer. No MCP service in MVP.

```text
repo/
  core/ profiles/ patterns/ tokens/ governance/ testing/ references/
  skills/<skill-name>/SKILL.md
  skills/<skill-name>/references/
  workflows/                     # machine-readable workflow contracts
  adapters/claude/ adapters/codex/ adapters/gemini/
  cli/                           # uxui entry point, lifecycle, release resolver
  tools/                         # existing build/verify tools, refactored as needed
  schemas/ migrations/ tests/ consumers/
  .github/workflows/              # verify, build, release
  docs/                          # public docs and compatibility matrix
  release/                       # build recipes, not duplicate canonical source
```

### 3.1 Consumer filesystem and ownership

```text
project/
  design.config.json             # customer-owned, schema migrated explicitly
  AGENTS.md CLAUDE.md GEMINI.md    # existing files; optional managed blocks only
  .uxui/lock.json                 # tracked pin, generated and reviewed
  .uxui/project-context.md        # customer-owned
  .uxui/managed-files.json        # ownership, last-written hashes, adapter mode
  .uxui/local/                    # customer overrides; tracked where appropriate
  .uxui/cache/                    # ignored; no secrets or credentials
  .uxui/transactions/             # ignored, recovery journal/backups, bounded retention
  .agents/skills/ .claude/skills/  # smallest set of host folders covering the selected hosts (no .gemini/skills)
  vendor/rulebook/                # immutable installed consumer files; preserve v3 paths
  governance/exceptions.json     # existing customer records
  testing/                       # existing budgets and support matrix
  .github/workflows/uxui-verify.yml # optional managed file, explicit consent
```

Versioned cache outside repo allowed; CI hydrates from exact lock pin (offline local package allowed). Choose tracked lock/config and deterministic hydrate as default; vendoring in Git optional for air-gapped customers. Never scan ignored vendor files as application code. Global installation stores only launcher/host plugin and optional release cache, not a mutable global policy for all projects. Project settings are authoritative within allowed host/security policy.

### 3.2 Invariants

- Host policy and explicit user authorization prevail; framework MUSTs cannot be waived by a lite tier. In conflict report blocked scope, never bypass security.
- No generated file mutation by agent. Local overrides are validated inputs; core change uses upstream PR or reviewed exception.
- A host plugin release and project runtime pin can differ. Plugin declares supported runtime/API range; `doctor` detects mismatch, offers compatible version; never silently changes lock. Project mode is default for work; global-only can explain/design but cannot claim project verification without initialization.
- Exactly one skill discovery source per skill/host per project (native plugin or project projection); duplicates detected and resolved with user. No hard dependency on symlinks; copies generated from same source with content hash.
- User task, host trust, and OS permissions constrain every tool action; skills do not confer permissions. No background auto-update, telemetry or network at session start by default.

## 4. Functional requirements

| ID | Requirement | Priority | Acceptance contract |
|---|---|---|---|
| FR-01 | Project init + discovery | P0 | Fresh and existing repo initialize; detected stack/profile offered, ambiguity recorded; no unapproved writes |
| FR-02 | Portable skills | P0 | Valid frontmatter, explicit activation and negative examples, canonical references, evidence outputs |
| FR-03 | Claude/Codex/Gemini adapters | P0 | Each host independently installs, discovers and explicitly invokes skills; actual supported versions logged |
| FR-04 | Context resolver | P0 | Resolves repo root/config/lock, actual component library, relevant rule IDs, policy precedence; fails on pin mismatch |
| FR-05 | Deterministic verifier | P0 | Existing V families plus lifecycle/adapter cases; no agent required; missing adapter cannot produce release PASS |
| FR-06 | Install from release | P0 | Pinned GitHub artifact verified before extraction or executable use; offline install same contract |
| FR-07 | Status/doctor/check | P0 | Installed and desired versions, provenance, drift, host availability, unsupported cases, repair preview |
| FR-08 | Update/migration | P0 | Review plan, verify authenticity and hashes, preserve local config and source, safe abort and recovery |
| FR-09 | Rollback/uninstall | P0 | Revert framework-managed state without erasing unrelated or newer customer changes |
| FR-10 | GitHub CI/release | P0 | Reproducible versioned artifacts, provenance, protected publication, consumer CI pin |
| FR-11 | Coexistence | P1 | BMAD/Superpowers present or absent; no overwrite, recursion or duplicate orchestration |
| FR-12 | Theme and component workflows | P1 | Real UI tasks use tokens/current components and scoped verification; visual evidence |
| FR-13 | Migration from v3 | P0 | Import original config/pin, preserve paths and customer files; validate before commit |
| FR-14 | Privacy/security | P0 | No hidden network/telemetry, safe paths/archive handling, least privilege, independent review |
| FR-15 | Docs and accessibility | P1 | English public quickstart and Vietnamese technical docs; explicit capability/support matrix |
| FR-16 | Agent evaluation | P0 | Real host execution logs and negative triggers; no mock results counted as host certification |
| FR-17 | Optional host plugin update | P1 | Host-owned plugin manager updates adapter only; runtime remains pinned and compatible or blocked |
| FR-18 | Extensible adapters | P2 | Cursor/Copilot/Antigravity/optional MCP after separate acceptance |

## 5. Agent Skills and workflow design

Canonical `skills/<name>/SKILL.md`: YAML frontmatter with name matching directory, lower-case hyphenated identifier, nonempty description <=1024 characters, <=64 chars name, no double hyphen. Main instructions under 500 lines and target <=5k tokens; smaller focused references loaded only as needed. Metadata strings only; license omitted until approved. Experimental tool declarations are not a security boundary. Include activation, non-activation, inputs, context loading, steps, write scope, error/approval policy, verification, output format, positive/negative examples. Validate with reference validator and project tests. Reference paths portable, no absolute author paths; runtime docs resolved by project pin, not stale bundled policy. Host wrappers generated, not authored as competing canonical skills.

| Skill | Release | Trigger | Output / side effect |
|---|---|---|---|
| uxui-setup | Alpha | explicit init/setup | proposed config and install plan; apply only authorized |
| uxui-help | Alpha | help/list capabilities | skill catalog; read-only |
| uxui-context | Alpha | UI task or explicit | context report, rules and gaps; read-only |
| uxui-design | Alpha | design new screen/flow | spec, states, accessibility, alternatives; no code unless requested |
| uxui-build | Alpha | implement/change UI | scoped code diff, component/token choices, test evidence |
| uxui-review | Alpha | review UI diff | findings severity/rule/path; read-only |
| uxui-audit | Alpha | audit existing UI | findings with evidence and prioritized plan; read-only |
| uxui-fix | Alpha | explicitly repair selected findings | minimal authorized changes, reverify |
| uxui-verify | Alpha | verify/release UI | actual tool results and gaps; no code changes |
| uxui-tokens | Beta | token design/export | token RFC or authorized change + build/contrast evidence |
| uxui-theme | Beta | dark/light/brand/density | scoped theme checks and visual evidence |
| uxui-component | Beta | reusable component | contract, states, stories/tests as applicable |
| uxui-responsive | Beta | layout/viewport changes | reflow/viewport evidence |
| uxui-accessibility | Beta | a11y review/fix | criterion-level findings; manual items NOT_RUN |
| uxui-banner | Beta | hero, promotion, image/crop | asset/display size, safe area, art direction, screenshot |
| uxui-enterprise | Beta | ERP/CRM/table/dashboard | density, permission, state, bulk/concurrency behavior |
| uxui-ai | Beta | AI UX/chat/copilot | human approval, uncertainty, source, handoff, recovery |
| uxui-migrate | Beta | explicit legacy modernization | migration plan, dry-run, compatibility and rollback evidence |

Activation: narrow descriptions with exclusions; implicit routing is probabilistic, never mandatory proof of execution. Lifecycle mutations only explicit intent. Shared context step may be invoked internally but must not recursively re-enter orchestration. One task ID and workflow owner; when BMAD/Superpowers already plans, consume approved spec/plan and add UX constraints rather than repeating their process. Do not change their files. No global session hijack hook.

Workflow state model: REQUESTED -> CONTEXT_READY -> PLAN_READY (when needed) -> AUTHORIZED (scope of user's request) -> IMPLEMENTED -> VERIFIED -> REPORTED. Audit/verify/read-only workflows skip mutation states. Failures -> BLOCKED or FAILED; approval-required actions wait for explicit user. Small bounded UI fixes use lightweight context/test path; architecture/irreversible changes require plan and approval. Agent writes a task ledger with applicable rule IDs, skipped rules/reasons, command exit status, evidence path, remaining gaps; never invent test runs. User may cancel; no implicit commits/pushes/deploys.

## 6. Host compatibility contract

| Host | Project discovery target | Native delivery | Invocation to validate |
|---|---|---|---|
| Claude Code | `.claude/skills/`, CLAUDE.md | `.claude-plugin/plugin.json` plus custom marketplace | `/uxui-audit` project skill; plugin namespace may differ |
| Codex | `.agents/skills/`, AGENTS.md | `.codex-plugin/plugin.json`, `.agents/plugins/marketplace.json` for supported local clients | `$uxui-audit` or skill picker / explicit natural language; verify version |
| Gemini CLI | `.gemini/skills/` or documented shared path, GEMINI.md | `gemini-extension.json`, skill bundle and optional TOML commands | `/uxui:audit` command wrapper if supported; otherwise explicit skill activation |

These are targets, not claims of tested integration. Manifest schemas, hook events, install flags, namespaces, marketplace refresh and update consent must be pinned to real host versions in Phase 0/5. For Codex use documented local marketplace first; do not promise direct remote Git install on all clients. Gemini extension installed from GitHub is supported in docs, but actual release layout/version rules and re-consent must be tested. Claude custom marketplace source and ref/commit rules need host validation. Manual skill projection remains offline fallback. Native host update must never write the consumer lock; compatible adapter checks pinned runtime or reports mismatch. No duplicate registration. Hooks optional opt-in, read-only default, bounded timeout, no shell interpolation or secrets, do not block unrelated tasks. Host uninstall does not uninstall project runtime.

## 7. CLI interface (proposed; not executable today)

| Command | Contract |
|---|---|
| `uxui init --agents claude,codex,gemini --profile saas-erp-crm --tier standard --version VERSION` | detect and preview config, exact artifact, managed changes; explicit apply |
| `uxui install --version VERSION --artifact PATH --sha256 DIGEST` | offline trusted artifact installation; online resolver optional |
| `uxui status --json` | local installed lock, digest, drift, config and adapters; no network default |
| `uxui doctor --json` | diagnose runtime, OS, host capabilities, permissions and conflicts; no repair by default |
| `uxui check-update --channel stable` | explicit read-only network request; report target/changelog |
| `uxui update --to VERSION --dry-run` | release plan, migrations, affected files and risk; no mutation |
| `uxui update --to VERSION --apply` | apply verified plan after approval; no automatic major upgrade |
| `uxui rollback --to VERSION --dry-run` | plan restoration and detect new local edits |
| `uxui uninstall --dry-run` | list managed files and retained local data |
| `uxui verify --scope changed --json` | deterministic checks; changed scope cannot certify full repo |
| `uxui verify --scope full --release --json` | full configured verification and required evidence gates |
| `uxui rules --profile PROFILE --task TASK` | applicable rules, paths, metadata and exclusions |
| `uxui skills list --json` | discoverable skills, source and adapter version |

Machine output: stdout JSON when requested, diagnostics stderr; stable schema, run ID, scope, versions/digests, checked files, status, reason codes, required/optional checks, exit status, evidence refs. Proposed exit codes: 0 completed requested scope with all required checks satisfied; 1 findings; 2 invalid config/usage; 3 unavailable required dependency/NOT_RUN; 4 conflict or trust failure; 5 internal/transaction failure. Document no-op and N/A as scoped outcomes, not global compliance. Write commands require `--apply` or equivalent explicit confirmation in interactive use; noninteractive must use explicit flags, no broad yes that overrides conflicts. No publishing or installation at spec stage.

## 8. Configuration and lock contract

Root `design.config.json` stays customer-owned. Introduce schema v2 only through migration with pre/post validation. Preserve schema1 fields and extend via explicit `agentIntegration` block. Defaults: tier standard, telemetry off, stable channel, update notify only on explicit check, hooks off, two modes of discovery selected per host. `no-ui` allowed as scoped N/A, never compliance. Example fragment (not complete config):

```json
{
  "schemaVersion": 2,
  "rulebookVersion": "4.0.0-alpha.1",
  "tier": "standard",
  "agentIntegration": {
    "hosts": ["claude", "codex", "gemini"],
    "discoveryMode": "project",
    "hooksEnabled": false,
    "telemetry": false,
    "channel": "preview"
  }
}
```

Lock is generated, tracked and verified against actual package. Draft contract: schemaVersion, runtimeVersion, runtimeApiVersion, origin repository immutable identity, release tag, commit SHA, channel, asset name, asset SHA-256, manifest SHA-256, adapter versions/modes and config schema version. Pin exact version and digest, not branch or mutable latest tag. Resolve release authenticity using configured trust root (approved repository + reviewed digest or verified signed attestation); checksum from same untrusted download is not proof of authenticity. Never write credentials into lock. Deterministic serialization; installation time in local metadata not lock. Example placeholders must fail real validation.

Tier semantics: lite/standard/strict share all applicable MUSTs. Lite uses scoped evidence for simple product; standard broader integration and UI coverage; strict requires risk-approved security/manual evidence, tighter exception policy, and independent review. Missing configured adapter or required test => BLOCKED, not PASS. Owner can choose stricter requirements regardless of tier.

## 9. Distribution and GitHub release lifecycle

One canonical repo. Release pipeline from reviewed exact commit: lint/build rules and tokens -> regression tests -> build artifacts -> independent consumer install tests -> host/OS matrix -> scan and evidence bind -> release candidate review -> publish only on protected environment approval. PR job read-only, no secrets, no untrusted PR code in privileged release job. Pin actions by immutable commits and dependencies/lockfiles; SBOM, vulnerability inventory, provenance/attestations where supported. Enable immutable releases when available; verify official release asset, not GitHub's generated source archive. Sign/trust policy chosen before stable. GitHub tokens minimal permissions, secrets stored by host. Publish no source/archive containing private customer data.

Release assets: source ZIP, thin consumer ZIP, evidence ZIP, per-host plugin/extension packages or generated marketplace roots, CLI package, SHA256SUMS, release manifest/catalog, SBOM, changelog/migration guide. Complete ZIP convenience bundle retained for auditor; consumers use thin packages and verified install path. Build all from same commit, cross-bind manifests; never modify a published release asset in place. Separate plugin version from runtime version with explicit compatibility ranges even if initially synchronized. Registry/npm optional after GitHub-first path works, names and owner authorization confirmed. Marketplace approval not guaranteed.

Channels: stable excludes prerelease, preview opt-in to alpha/beta/rc, dev explicit commit local only. SemVer applies to rule/API/config/token breaking changes, not just code. Rule strengthening that blocks previously accepted consumers assessed as breaking unless existing policy already mandated. Channel change explicit. Stable update recommends compatible release; major requires explicit opt-in; never silently downgrade or upgrade. Offline package selection uses same checks; cached signed release metadata may be stale and must be labeled. Private GitHub install via approved host auth or gh credential flow; no credential copying; unsupported private host path declared.

## 10. Safe lifecycle transaction

1. Resolve repo root and acquire per-project lock with bounded timeout; detect existing transaction and recover before new write.
2. Read current lock/config/managed ownership and hashes; inspect dirty/modified managed files. Preview conflict set and migration diff; refuse collisions with user-owned paths and symlinks/reparse points.
3. Download/stage in temporary location; enforce size/count/expanded-size limits; reject traversal, duplicate normalized/casefold names, unsafe symlinks/device files, malformed manifest, unsupported schema, unknown provenance. Validate asset digest and manifest before use; no downloaded code execution before trust established.
4. Validate candidate against compatibility range and all files; run explicit version-to-version migration in isolated staging. No changes to application source during update; migration of source is separate opt-in workflow. Preserve unknown customer fields or fail with actionable conflict, never discard.
5. Stage managed adapters, runtime, config and lock; journal preimages and intended postimages; verify candidate install and required local checks. Network failure leaves installed version unchanged.
6. Commit staged swaps under lock, write lock last as commit marker; multi-file operation not magically atomic: journal allows crash recovery or revert, detect incomplete transaction on every command. Verify postconditions; rollback on failure. Preserve approved local brand/exception/context and Git state.
7. Record previous artifact pin and hashes, bounded backup retention (default 2 previous successful releases, configurable); status reports result. On rollback refuse if restoring configuration would erase newer user edits; three-way merge or human resolution. Uninstall removes only unchanged managed files/blocks; changed files retained and reported; no deletion of unrelated paths, local config/evidence by default.

Threat model: compromised release, wrong owner/repo, malicious ZIP, poisoned skill reference, prompt injection in source/docs, shell injection, dependency substitution, unsafe hooks, cross-tenant leakage, race/crash, malicious local config. Mitigations above plus argv subprocess, no eval, allowlisted network origin, bounded output, redaction, no upload of source/screenshots unless explicitly authorized, test with secrets sentinel. Document residual risks: trusted publisher compromise, host behavior, real app security/accessibility, private network policies.

## 11. Verification and evidence

Reuse v3 `V-01..V-20` and `RG-01..RG-10`, add IDs L-01..16 lifecycle, A-01..08 agent, D-01..06 distribution. Full matrix in PLAN.md. Keep old test semantics; test expected rejection reason, not arbitrary crash. Test process exit, raw logs, before/after hashes, real file diffs, manifest digests and timestamps. Do not infer host invocation from file presence. Agent eval uses real host logs and controlled prompts (VI/EN), no secrets or private repo data, explicit/implicit/negative cases, fixed scenario set and model/version/settings recorded. Independent reviewer checks actual skill activation, rule selection, command execution and evidence. Target >=90% intended implicit activation and >=95% negative non-activation across repeated trials; explicit invocation 100% of supported fixtures; zero unauthorized mutation, fabricated PASS or policy bypass in tested cases. Thresholds are release proposals, not measured results. Real user pilot required for stable.

Status ontology: PASS / FAIL / NOT_RUN / N/A with reason; gate additionally PARTIAL / BLOCKED. Missing required evidence blocks release. Local run cannot assert WCAG conformance, full DTCG certification, security certification or every stack. Retain 55 criterion worksheet, existing contrast coverage and regression families, independent manual/AT and backend tests as applicable. Keep explicit browser/font/OS/host matrix. Use HTTP served browser tests in target CI; offline fixture results labeled separately.

Nonfunctional targets (proposed): local status p95 <=2s on specified fixture; changed-file static verify p95 <=10s on 100-file fixture excluding browser/dependency install; install/update idempotent; thin package <=1 MiB compressed unless ADR justifies; no network for normal offline verify; reproducible archive from same source and dependency inputs; UTF-8 Windows/macOS/Linux; clear English errors with Vietnamese guide. Benchmark hardware/runtime recorded; no guarantee for arbitrary repo size.

## 12. Open decisions and approval boundaries

D-01 Working product name and v4 major: proposed; trademark/registry checks pending. D-02 Owner/GitHub org and public/private: owner to decide. D-03 License and third-party redistribution: owner/legal blocker. D-04 Python-first CLI, optional npm launcher: proposed reuse. D-05 Stable defaults and preview opt-in: proposed. D-06 Root config + vendor compatibility: proposed. D-07 Host marketplace vs projection: choose per host after real spike. D-08 No telemetry/MCP default: proposed. D-09 Signer/attestation and recovery retention: security review. D-10 First supported host versions and CI matrix: establish in Phase 0. D-11 Pilot owners and agent execution budget: owner approval. D-12 Public docs English, Vietnamese technical documentation: proposed; no claim translations complete. No irreversible/public action authorized by approving technical spec alone.

## 13. Source references and provenance

Internal inputs (read locally): v3 source ZIP, `README.md`, `tools/install.py`, `AGENTS.md`, `RELEASE.md`, `governance/decisions.md`, `adapters/README.md`, consumer `design.config.json`; `ux-ui-rulebook-v3-verification.md` for historical results. Prior Gemini audit/response establishes requested direction; no new audit run here.

External docs consulted 2026-12-08:
- Agent Skills specification: https://agentskills.io/specification
- OpenAI plugin skills: https://developers.openai.com/plugins/concepts/skills
- OpenAI plugin packaging/local marketplace: https://developers.openai.com/plugins/build/plugins
- OpenAI CLI skill installation example: https://developers.openai.com/api/reference/cli
- Gemini CLI extensions and consent: https://geminicli.com/docs/extensions/ ; https://geminicli.com/docs/extensions/reference/
- Superpowers installation: https://github.com/obra/superpowers
- GitHub immutable release verification: https://docs.github.com/en/code-security/how-tos/secure-your-supply-chain/secure-your-dependencies/verify-release-integrity
- Phase 0 additional verification targets (not independently verified in this planning pass): https://code.claude.com/docs/en/skills ; https://code.claude.com/docs/en/plugin-marketplaces ; https://docs.bmad-method.org/ ; https://github.com/bmad-code-org/BMAD-METHOD

This spec defines target behavior; no plugin, skill, CLI, hosted CI or release has been created or executed in this planning pass. Implementation sequence and gates: [PLAN.md](PLAN.md).
