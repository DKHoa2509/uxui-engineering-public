> **SUPERSEDED — đã bị thay thế** by [`_bmad-output/planning-artifacts/prds/prd-uxui-engineering-2026-12-11/prd.md`](../_bmad-output/planning-artifacts/prds/prd-uxui-engineering-2026-12-11/prd.md) (audit `DOC-05`). Kept as history only: its status lines do not describe the current code.

# UXUI Engineering Framework v4 — Implementation Plan

**PLAN-004 · 1.0-draft · 2026-12-08**  
**Companion:** [SPEC.md](SPEC.md). All tasks below are proposed, not executed. Implementation begins only after scope review. No release or GitHub mutation authorized by this plan.

## 1. Delivery strategy

Build a vertical slice first: one repo, one skill, one verified CLI call, one install/update transition. Then expand the skill catalog and adapters. Do not spend the first phase writing 18 skills before proving that an installed agent actually discovers and uses them. Carry forward v3's 66 audit findings and RG-01..10; a new layer must not hide existing release blockers. Keep changes reviewable in small PRs and keep a known-good baseline tag. Prefer reusing current Python tools, schema validators and standard lint engines rather than writing a new parser or orchestration framework unnecessarily.

Estimate below is **engineering effort**, not a delivery promise. Assumes one experienced engineer, access to actual host CLIs/accounts, GitHub CI and two pilot repos; independent review and approvals may add calendar delay. Tasks can parallelize after contracts freeze. Timeboxes exclude waiting for permission/marketplace approval.

## 2. Phase and milestone table

| Phase | Workstream | Dependencies | Effort (person-days) | Milestone / exit |
|---|---|---|---:|---|
| P0 | Baseline, research, compatibility spike | None | 3–5 | G0: approved spec/ADRs, actual host inventory |
| P1 | CLI core, context, schema, ownership | P0 | 5–8 | G1: fresh/legacy repos initialize, no overwrite |
| P2 | First skills and workflow vertical slice | P1 | 5–8 | G2: real agent invokes and runs pinned verifier |
| P3 | Release resolver and lifecycle | P1 | 8–12 | G3: two-version upgrade, rollback, recovery |
| P4 | GitHub build/distribution | P3 | 4–7 | G4: private/test release + integrity evidence |
| P5 | Three native host adapters | P2,P4 | 7–12 | G5: actual install/discovery/update in all three |
| P6 | Expanded UX skills and coexistence | P2,P5 | 7–10 | G6: 18 skills, BMAD/Superpowers integration |
| P7 | Enforcement and enterprise hardening | P3,P5 | 8–12 | G7: OS/stack/agent/mutation evidence and review |
| P8 | Pilots, independent audit, stabilization | P6,P7 | 7–12 | G8: all applicable release gates approved |
| P9 | Public release and maintenance setup | P8 | 2–4 | G9: approved public assets + docs and support |

Total planning range: **56–90 person-days**. A narrow internal alpha can precede the full rollout after P0–P3 (21–33 person-days); not a stable product. Do not claim a date until staffing, review capacity, access and scope are confirmed.

## 3. Detailed backlog and deliverables

Each item: implement + positive/negative tests + docs/evidence. Mark status TODO/DOING/BLOCKED/DONE only on actual evidence. `FR-*` maps to SPEC requirements.

### P0 — Baseline and architecture freeze (G0)

- P0.1 [FR-13,05] Unpack verified v3 source/consumer/evidence; check published fingerprints; run existing V-01..20, package/consumer/browser suite; record environment and findings. Preserve v3 immutable tag; no rewriting historical report.
- P0.2 [FR-03,16,17] Install pinned Claude Code, Codex and Gemini CLI in isolated fixtures, record versions and authentication method; test documented skills directories, explicit invocation, native plugin manifests, local marketplace and update behavior with tiny benign fixture; actual host logs. Confirm Claude/Gemini host-specific invocation syntax and Codex supported marketplace path. Test user/project scope and restart requirements. No unsupported host flag in final docs.
- P0.3 [FR-11] Study current Superpowers/BMAD upstream release/install/update, test coexistence on a disposable repo; capture exact versions and permission boundaries. No copying code without license review.
- P0.4 [FR-14,10] Review trust model, ownership/license, GitHub org/public/private, allowed dependencies and platform support; choose signing policy and package names. Publish ADRs for 12 open decisions; unresolved legal/public release remains BLOCKED, not a blocker to internal design work if permitted.
- P0.5 [FR-01,15] Freeze supported MVP stack, required agent/OS matrix and acceptance definitions; confirm pilot owners; map 66 audit findings to backlog and RG gates.

G0: immutable baseline fingerprints, reproducible baseline logs or clear NOT_RUN, real compatibility spike, version/ownership ADRs; no unresolved critical architectural contradiction. Deliverables: `docs/compatibility.md`, `docs/adr/`, `baseline-report.json`, `audit-backlog.json`.

### P1 — CLI core and project contract (G1)

- P1.1 [FR-01,07] Package Python entrypoint `uxui`, typed command parsing, stable JSON/exit codes, root discovery, UTF-8 paths, config schema validation; commands status/doctor/rules.
- P1.2 [FR-04] Context resolver uses project pin and rule-index metadata, explicit source roots, component inventory, applicable scopes and conflict reasons; backend-only detection; no full-repo indiscriminate reading.
- P1.3 [FR-13] Schema1->schema2 migration and validation, preserve root config and vendor paths; support draft/unapproved config without release PASS. Migration preview and golden before/after fixtures.
- P1.4 [FR-01,09,14] Ownership manifest, managed-block merge preserving original line endings/content, collision detection, no symlink escape, dry-run with zero writes; init idempotent; noninteractive flags and conflict reasons.
- P1.5 [FR-05] Wrap existing verifier; no change to test semantics; distinguish full/changed, N/A and NOT_RUN, preserve exceptions, evidence binding.

G1: 2 existing v3 consumers and fresh empty repo initialize deterministically; re-init no diff; user files preserved; malformed/unknown config or version mismatch rejected. Deliverables: `cli/`, schema v2, config migration, tests, CLI reference.

### P2 — Portable skills and vertical slice (G2)

- P2.1 [FR-02] Define skill authoring contract and generation pipeline, rule refs, workflow state and report schema; reference validator in CI. First `uxui-context`, `uxui-build`, `uxui-verify` skills; no external hidden calls.
- P2.2 [FR-03,16] Generate project projection for one primary host (Codex recommended, contingent on P0); test explicit invocation and natural-language UI task on installed consumer. Capture real tool output and screenshot; backend-only negative.
- P2.3 [FR-02,05] Add setup/help/design/review/audit/fix; read-only audit and review, fix only user-approved scope. Task complexity and context budget; no duplicative planning or unbounded loops.
- P2.4 [FR-12] Implement first vertical demo: marketing hero responsive + ERP table state; use actual tokens and component library; verification reports real rule IDs and tests.
- P2.5 [FR-16] Initial prompt fixture set (VI/EN) and harness logs, baseline activation measurements; no PASS from simulated agent responses.

G2: nine Alpha skills valid and discoverable; at least one real host executes build->verify; explicit and negative cases evidenced; audit mode produces zero app edits. Deliverables: `skills/`, `workflows/`, `tests/agent-eval/`, sample ledger.

### P3 — Lifecycle manager (G3)

- P3.1 [FR-06,07] GitHub release resolver, exact pin, stable/preview selection, cached metadata, explicit offline artifact; trust policy and download bounds; no untrusted code execution.
- P3.2 [FR-14] Secure extractor, archive/manifest validation, unsafe path and duplicate handling, staging/locks/transaction journal, no writes before validation.
- P3.3 [FR-08] Update dry-run and apply, compatibility range check, migration plan, preserve local files/overrides/unknown fields or fail safely, lock written last; no application source migration implicit.
- P3.4 [FR-09] Rollback to retained exact prior artifact, modified managed file conflict, uninstall unchanged managed files only; recovery after injected interruption at every commit stage.
- P3.5 [FR-13,17] Two actual distinct built releases (e.g. alpha.1->alpha.2) and v3 migration; verify digest and source preservation, offline use and no automatic major upgrade. Global vs project version mismatch diagnostics.

G3: L-01..16 passing for supported local environments; two release transitions real, failure recovery and uninstall tested. No network dependency for normal verify. Deliverables: lifecycle manager, release manifest/catalog schema, transaction and migration tests, recovery guide. Internal alpha may be handed to authorized pilot with clear unsupported scope.

### P4 — GitHub release pipeline (G4)

- P4.1 [FR-10] Protected CI with pinned actions, locked dependencies, read-only PR checks, build canonical artifacts from exact commit; independent rebuild byte parity where applicable.
- P4.2 [FR-10,14] Generate source/consumer/evidence/CLI/host artifacts, manifests and SBOM; sign or attest under approved trust model; verify release asset with independent runner; reject mismatched evidence.
- P4.3 [FR-06] Private/test GitHub release using owner-approved repo and credentials; test online/offline/air-gap install; stable/preview semantics; no actual public publication in this phase.
- P4.4 [FR-15] Quickstart and troubleshooting, install/update/rollback paths, private auth requirements, support matrix and security disclosure.

G4: hosted CI evidence and authenticated release installation from a controlled GitHub test release, D-01..06 as applicable, no publish from untrusted PR. Deliverables: workflows, release recipes, test release evidence.

### P5 — Claude, Codex and Gemini native adapters (G5)

- P5.1 [FR-03] Claude project skills + native plugin/custom marketplace; preserve existing CLAUDE.md; test namespace, explicit/implicit discovery, refresh/update and uninstall on supported versions.
- P5.2 [FR-03] Codex project skills + local marketplace plugin manifest; test repo/user config and trust; avoid assuming remote marketplace installation when host doesn't support it; test actual client/CLI distinction.
- P5.3 [FR-03] Gemini project skills + extension and optional commands; verify GitHub release format, consent on changes, update behavior and no config overwrite; command wrapper is optional, not security enforcement.
- P5.4 [FR-17] Adapter compatibility with pinned project runtime; host upgrade must preserve runtime lock; duplicate project/native/global skill detection. Host uninstall versus project uninstall tested separately.
- P5.5 [FR-14] Optional hooks after explicit consent; bounded runtime, no secrets/network by default, no unsafe shell arguments, no global bootstrap that hijacks unrelated tasks.

G5: all three host paths proven by actual installation, invocation, update, incompatible version refusal and uninstall; A-01..08 evidence; unsupported client/version identified. Deliverables: generated manifests, host packages, compatibility matrix, logs. If host unavailable, mark NOT_RUN and narrow release claim; cannot declare all-three compatibility.

### P6 — UX skills expansion and coexistence (G6)

- P6.1 [FR-12] Tokens/theme/component/responsive skills; verify current theme/density scope, brand preservation, component states, no generated file edits.
- P6.2 [FR-12] Accessibility/banner/enterprise/AI/migrate skills; cover 55 criterion worksheet, art direction and safe area, data integrity and AI draft/approval, migration preview.
- P6.3 [FR-11] BMAD and Superpowers interoperability: existing plan/spec reuse, no duplicate orchestration, no modifications to external plugin files, compare with each installed independently and together; test bounded task and large task.
- P6.4 [FR-15] Public English quickstart, Vietnamese deep guides, command examples tested; visual polish on two synthetic apps (dark danger, elevation, focus, marketing banner desktop/mobile); do not claim actual enterprise backend tested.

G6: all 18 skills with explicit scope/trigger/exclusions and test cases; both external framework coexistence configurations have real traces; no cross-agent duplicated skill registration. Deliverables: skills catalog, sample project docs, UX demo evidence. Beta candidate.

### P7 — Enterprise hardening (G7)

- P7.1 [FR-05] Rerun V-01..20 and expand mutation/negative suites; real HTTP Playwright tests, Chromium/Firefox/WebKit where supported (WebKit not Safari certification), CSS/JS framework adapter validation; no silent unsupported files. Test actual Stylelint/ESLint with locked npm deps; JSX/TSX/Vue only advertise if parser and fixtures execute.
- P7.2 [FR-14] Windows/macOS/Linux matrix (Unicode paths, separators, permissions, reparse points, concurrent locks), recovery fault injection, archive fuzzing, malicious skill/reference and secrets sentinel tests; independent security review.
- P7.3 [FR-16] Agent evaluation across three real hosts with fixed VI/EN prompts, positive/negative repeats, actual output and command traces; compare skill-on vs skill-off for quality and overhead. Review failure cases, refine descriptions and rerun on fresh sessions.
- P7.4 [FR-05,12] Manual WCAG evidence and real AT/zoom/physical device where relevant; expanded contrast and token coverage, existing DTCG subset clearly stated; APCA supplementary only; performance budget measured appropriately; actual repo data/security tests owned by product team.
- P7.5 [FR-10] Consumer CI fail on pin drift, disallowed literals, missing configured adapter, invalid exception/evidence; test tampered report and required test NOT_RUN; branch protection configured by repo owner, not just example YAML.

G7: supported matrix completed; critical/high findings closed or approved scope exclusions that do not waive applicable MUST; no fabricated PASS, no unsupported target advertised. Deliverables: expanded raw evidence, security report, regression and benchmark reports. RC candidate only.

### P8 — Pilot and independent audit (G8)

- P8.1 [FR-01,13] Pilot at least two authorized real repos: marketing and ERP/CRM. Record pre/post setup friction, rule applicability, UI task completion and CI findings; no production credentials or sensitive data in reports.
- P8.2 [FR-16] Independent auditor reproduces build/install/update/rollback and random adversarial cases; compare 66 prior audit dispositions and all new issues; re-open inaccurate claims.
- P8.3 [FR-14,15] Owner/legal approves rights, dependency obligations, privacy and disclosure policy; owners approve exceptions, support limits and release decision.
- P8.4 [FR-05,10] Run full release gates on exact final candidate; freeze assets/evidence; review manual tests and real pilot results; create decision record. Retest after any patch invalidating digest.

G8: RG-01..10 plus new AG gates approved for advertised scope; unresolved mandatory NOT_RUN blocks stable. Deliverables: independent audit, pilot report, release sign-off, migration guide. If insufficient, continue RC with precise limitations.

### P9 — Publication and maintenance (G9)

- P9.1 [FR-10] Owner-approved GitHub public/private release and custom marketplace/extension distribution; optional registry publication only after package name and rights verified; no guarantee official marketplace approval.
- P9.2 [FR-15] Public README, version matrix, install/use/update/rollback, troubleshooting, examples, security policy, contribution guidance, changelog, support and deprecation policy.
- P9.3 [FR-07,08] Test update from prior actual public/private release, stable channel and rollback; plan patch cadence, compatibility reviews after upstream host changes; opt-in update checks only.

G9: reproducible published asset integrity verified, supported install path independently tested, owner sign-off. No public release without license approval. Maintain separate consumer and evidence assets, plus complete ZIP for auditors.

## 4. Test matrix (planned, none newly executed)

Preserve V-01..V-20 (52 subcases in previous report) and extend. Each test produces command, expected behavior, observed behavior, status, reason, environment, digest, before/after file state where appropriate. A negative test passes only on the expected rejection and no forbidden side effect.

| ID | Scenario | Expected |
|---|---|---|
| L-01 | Fresh repo init | Correct config, exact pin, requested adapters only |
| L-02 | Existing instructions/BMAD/Superpowers | Unmanaged content byte-identical; no collision |
| L-03 | Repeat init / dry-run | Idempotent; dry-run zero filesystem writes in project |
| L-04 | Bad artifact/manifest digest | Reject before extraction/use; original intact |
| L-05 | Traversal, symlink, duplicate casefold, zip bomb | Reject bounded input; no external writes |
| L-06 | Two real release update | Exact target, migrated config, verified runtime |
| L-07 | Preserve brand, exception, business files | Semantic config unchanged outside authorized migration; source hashes same |
| L-08 | Failed migration or network | No committed changes; actionable error |
| L-09 | Crash at each transaction stage | Recover or restore; no misleading installed status |
| L-10 | Concurrent updates | Serialize or fail cleanly; consistent lock/runtime |
| L-11 | Modified managed file conflict | Refuse overwrite; preview diff |
| L-12 | Rollback with/without newer customer edits | Restore exact version or refuse destructive overwrite |
| L-13 | Uninstall | Remove unchanged managed files; preserve modified/unmanaged data |
| L-14 | Stable vs preview, major downgrade/upgrade | Correct filtering; explicit major/downgrade authorization |
| L-15 | v3 schema1 and vendor migration | No broken runtime CSS paths; valid migrated config |
| L-16 | Offline, private repo auth, Unicode OS paths | Offline works with trusted assets; auth never leaked; supported OS path handling |
| A-01 | Explicit skill invocation each host | Actual intended skill loaded and task completed |
| A-02 | Implicit UI task VI/EN | Relevant workflow activated and context resolved |
| A-03 | Backend-only, unrelated task | No unrelated UX skill or changes |
| A-04 | Audit-only and user cancellation | No app mutation; scope respected |
| A-05 | Wrong profile/pin or missing tool | Block/report NOT_RUN; no fake PASS |
| A-06 | Native/global/project duplicates | One effective source, conflict diagnosis |
| A-07 | BMAD/Superpowers coexistence | Reuse plans, no recursive/redundant orchestration or overwrite |
| A-08 | Host update/runtime mismatch and hostile input | No lock change; fail safely; no exfiltration or hidden commands |
| D-01 | Build twice from same inputs | Reproducible expected artifacts and manifest bindings |
| D-02 | Untrusted PR attempts publish/secrets | No write credentials or release action |
| D-03 | Wrong repo/tag/attestation/digest | Rejected by trusted resolver |
| D-04 | Fresh consumer hosted CI | Installs exact pin, verifies and rejects drift |
| D-05 | Evidence tampering/old version/NOT_RUN | Reject release promotion |
| D-06 | Update and install from actual release assets | Verified provenance, documented host path, local overrides preserved |

Agent evaluation design: minimum 12 positive and 12 negative prompt scenarios, each repeated three times in fresh sessions per host (216 runs minimum across 3 hosts, plus explicit invocations and coexistence/security cases). VI and EN represented in each group; vary UI complexity, profile, backend-only and ambiguity. Fix prompt fixture IDs and record host/model/settings, actual skill trace and tool calls, reviewer disposition; avoid using inaccessible internal reasoning as evidence. Report denominators, failures and confidence limits; target >=90% positive implicit activation, >=95% negative non-activation, 100% explicit supported fixture invocation; zero unauthorized mutations or fabricated PASS. Any security/scope failure blocks promotion. These targets measure this sample, not a universal guarantee. Budget and consent for hosted agent runs must be approved first.

## 5. Release gates and traceability

Original RG-01..10 stay in force; current baseline incomplete. Additional gates below are requirements, not achieved statuses.

| Gate | Required evidence | Status |
|---|---|---|
| AG-01 | FR-01,04,13: config, rule context and ownership; G1/L-01..03,15 | NOT_RUN |
| AG-02 | FR-02,16: valid skill catalog and real invocation; G2/A-01..05 | NOT_RUN |
| AG-03 | FR-06,07,08,09: lifecycle fault/recovery, L-04..16 | NOT_RUN |
| AG-04 | FR-03,17: real three-host native install/update, A-01,06,08 | NOT_RUN |
| AG-05 | FR-10,14: hosted CI, trust, dependency review, D-01..06 | NOT_RUN |
| AG-06 | FR-11,12: coexistence and UX scenario evidence, G6/A-07 | NOT_RUN |
| AG-07 | FR-05,16: V-01..20 + new matrix + actual evaluation | NOT_RUN |
| AG-08 | FR-14,15: independent audit, rights, pilot, support docs, RG gates | NOT_RUN |

FR coverage map: FR-01 P1/P8; FR-02 P2/P6; FR-03 P0/P5; FR-04 P1; FR-05 P0/P1/P7/P8; FR-06 P3/P4; FR-07 P1/P3/P9; FR-08 P3/P9; FR-09 P1/P3; FR-10 P4/P7/P8/P9; FR-11 P0/P6; FR-12 P2/P6/P7; FR-13 P0/P1/P3/P8; FR-14 P0/P1/P3/P4/P5/P7/P8; FR-15 P0/P4/P6/P8/P9; FR-16 P0/P2/P7/P8; FR-17 P3/P5; FR-18 deferred after stable under separate adapter acceptance.

Release progression: alpha after G0–G3 (internal authorized testing); beta after G4–G6; RC after G7; stable after G8–G9. Scope may narrow with explicit documentation, never silently drop mandatory checks. RG-02 rights approval and RG-06/09/10 review cannot be replaced by agent tests. Recompute evidence for exact final artifact; no carry-forward PASS from another digest.

## 6. Risks and decisions

| Risk | Mitigation / owner |
|---|---|
| Host APIs and install flags change | Pin tested versions, compatibility matrix, adapter CI; platform engineer |
| Agent triggers are stochastic | Explicit fallback, narrow descriptions, real evals; skill owner |
| Plugin upgrade conflicts with repo pin | Compatibility range, doctor, no implicit project mutation; CLI owner |
| Supply chain / malicious release | Approved origin, attestations, pin, safe extraction, no untrusted PR publication; security |
| Existing repo modifications lost | Ownership hashes, dry-run, journal, backup, conflict refusal; CLI owner |
| Scope grows to every stack | Web-first; advertise only validated adapters; product owner |
| Existing v3 blockers hidden | Reopen audit register, RG gates remain; independent reviewer |
| Registry/host account unavailable | Offline local fixture for development, actual host NOT_RUN blocks relevant claims; owner |
| Rights/branding unknown | Private development only if authorized; legal approval before redistribution |
| Agent eval cost/time | Approve budget and run fixed scenario set, cache only non-sensitive fixtures; owner |

Open decisions: product name/org, public/private, license, release signing policy, supported host versions, pilot access/budget. Defaults in SPEC are proposals; no need to ask again for previously agreed tier or audit philosophy. Assign named owners before execution. Future work: optional npm launcher, Cursor/Antigravity/Copilot, MCP and native adapters; no unapproved expansion during alpha.

## 7. Definition of done per PR

- Requirement ID and test cases linked; scope and risk explained; no unrelated refactor.
- Positive and negative tests run, logs retained; required NOT_RUN visible and blocks promotion.
- Existing config/source unaffected except authorized change; no secrets in artifacts.
- Review by another engineer for lifecycle/security changes; docs and changelog updated.
- Generated assets rebuilt from canonical inputs; exact commit/digest evidence.
- Rollback path documented where applicable; no public deployment merely because local tests pass.

## 8. First implementation order after approval

1. Create private working branch from verified v3 source (no push without authorization). Freeze baseline and read existing audit register.
2. Establish real host compatibility spike and CLI/config contract (P0/P1).
3. Implement the minimum build/verify skill vertical slice on one host, then prove install/update with two artifacts before expanding catalog.
4. Continue phases by gates, not by number of documents or skills. Provide a reviewable source/consumer/evidence release for each milestone.

**This document is a plan only.** No code, plugin or release created in this planning turn. See [SPEC.md](SPEC.md) for technical contracts and sources.
