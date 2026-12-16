"""Skill specs of the alpha-release Skills (moved from `tools/skill_specs.py`, Story 8.1; AD-15).
Story 8.2: bodies only; release, mode, description and Task hint live in the Workflow contract.

Body text of each canonical `skills/<name>/SKILL.md`; `skill_render.render_skill` turns one spec into the file.
Order matters: it is the order of the catalog.
"""
from __future__ import annotations

ALPHA_SKILL_SPECS: list[dict] = [
    {
        "name": "uxui-setup",
        "triggers": "Explicit request to initialize, install, or configure UXUI Engineering in a repository.",
        "non_triggers": "Routine UI coding, bug fixes, backend API changes, or read-only audits.",
        "steps": [
            "Run `uxui status --json` and `uxui init --dry-run --json` to inspect detected stack, profiles, and planned managed files without writing.",
            "Present detected platform, profile, tier, hosts, and config diff to the user; flag any ambiguity (e.g., mixed marketing + ERP routes or unsupported JSX/TSX stack).",
            "Only after explicit user authorization, run `uxui init --apply` (with explicit `--agents`, `--profile`, `--tier`).",
            "Verify clean setup with `uxui doctor --json` and `uxui verify --scope full --json`.",
        ],
        "write_scope": "Only framework-managed files, `.uxui/lock.json`, `design.config.json`, and managed blocks in host instruction files — strictly after user approval.",
        "pos_ex": "\"Initialize UXUI Engineering for this SaaS CRM repo with Claude and Codex adapters.\"",
        "neg_ex": "\"Fix the SQL timeout in our billing worker.\" (Backend-only; do not activate.)",
    },
    {
        "name": "uxui-help",
        "triggers": "User asks what UXUI skills, commands, or workflows exist.",
        "non_triggers": "Requests to implement UI, edit files, run updates, or debug backend code.",
        "steps": [
            "Run `uxui skills list --json` and `uxui status --json` to inspect installed capabilities and active project pin.",
            "Summarize relevant skills grouped by task (Discovery/Design, Build/Fix, Review/Audit/Verify, Specialized Domains).",
            "Clearly state supported vs unsupported adapters (`css-html` supported; JSX/TSX/Vue/Native require explicit external adapters).",
        ],
        "write_scope": "Read-only. Zero filesystem writes.",
        "pos_ex": "\"What UXUI skills are available in this repo?\"",
        "neg_ex": "\"Update the dashboard table padding.\" (Use `uxui-build` instead.)",
    },
    {
        "name": "uxui-context",
        "triggers": "Start of any UI task or explicit request to inspect project UX/UI rules, tokens, and pin status.",
        "non_triggers": "Backend-only services (`platform: no-ui`), DevOps/infra scripts, or database migrations.",
        "steps": [
            "Run `uxui context --task context --json` (or MCP tool `uxui_context`).",
            "Confirm `pinStatus` is valid; if `PIN_MISMATCH` or `UNINITIALIZED`, report `BLOCKED` and do not claim project verification.",
            "Identify active profiles, component inventory, token modes, and applicable MUST/SHOULD rule IDs.",
            "If BMAD or Superpowers already produced an approved plan/spec, consume it and attach UX constraints without repeating planning.",
        ],
        "write_scope": "Read-only. Zero filesystem writes.",
        "pos_ex": "\"Load UX/UI context and applicable rules before we build the checkout form.\"",
        "neg_ex": "\"Optimize the PostgreSQL index on orders.\" (Backend-only; do not activate.)",
    },
    {
        "name": "uxui-design",
        "triggers": "Request to design, wireframe, or specify a new UI screen, user flow, or interaction contract.",
        "non_triggers": "Direct code refactoring, backend-only design, or running CI checks.",
        "steps": [
            "Resolve project context (`uxui context --task design --json`) and relevant pattern docs in `vendor/rulebook/patterns/`.",
            "Shared Layout Primitives First: before specifying a new route in an app with existing routes, inventory shared primitives (`Shell`, `PageHero`, `Card` and `Surface`, `Section`, `Table`, `FormField`, `Action`); if missing on a multi-route app, define shared primitives before page-local styles (`ARC-006`).",
            "Define user task, source authority, happy path, and all failure states (empty, loading, error, forbidden, offline/stale, pending, partial).",
            "Map semantic/component tokens, responsive reflow (320px–1440px), keyboard/focus order, and WCAG 2.2 AA acceptance criteria.",
            "Present alternatives and open risks for owner approval; do not edit application source files.",
        ],
        "write_scope": "Read-only (specification output only; no code mutation unless user explicitly requests implementation).",
        "pos_ex": "\"Design the bulk-approval flow for ERP invoices with failure and conflict states.\"",
        "neg_ex": "\"Run deterministic verification on my current PR.\" (Use `uxui-verify`.)",
    },
    {
        "name": "uxui-build",
        "triggers": "Explicit request to build, implement, or modify UI screens, components, styles, or interactions.",
        "non_triggers": "Read-only code review/audit, lifecycle updates, or backend-only tasks.",
        "steps": [
            "Resolve context (`uxui context --task build --json`) and inspect existing components and tokens before writing code.",
            "Shared Layout Primitives First: before creating page-local CSS for heroes, cards, or shells, check whether shared layout or UI primitives can be reused or extended; document any intentional route-specific variant in the Task Ledger (`ARC-006`).",
            "For non-trivial changes, present a concise plan referencing applicable MUST rule IDs and wait for authorization when scope is broad or risky.",
            "Implement scoped edits using semantic/component tokens (`--ds-semantic-*` / `--ds-component-*`) or tokens declared in an approved Token bridge, never raw design literals, `--ds-primitive-*` or repo primitives, and never editing generated `vendor/rulebook/` files. Bridged and approved tokens raise no Issue, but a repo that uses a Token bridge gets `NO_NEW_ISSUES` (`TOKEN_BRIDGE_ACTIVE`), never `PASS`.",
            "Run `uxui verify --scope changed --json` (and project tests) and report real exit status, checked files, and any `NOT_RUN` manual gates.",
        ],
        "write_scope": "Authorized application source roots only; never mutate `vendor/rulebook/`, `.uxui/lock.json`, or unrelated files.",
        "pos_ex": "\"Implement the responsive filter bar on the orders table using our compact density tokens.\"",
        "neg_ex": "\"Audit our checkout page without changing any code.\" (Use `uxui-audit`.)",
    },
    {
        "name": "uxui-review",
        "triggers": "Request to review UI code changes, a PR, or a git diff.",
        "non_triggers": "Requests to apply fixes directly, initialize a repo, or review backend-only SQL/API code.",
        "steps": [
            "Resolve context (`uxui context --json`) and inspect the target diff.",
            "Run `uxui verify --scope changed --json` to gather deterministic lint/HTML/token findings and `consistencySignals`.",
            "Evaluate semantic UX/a11y/security risks (state machine gaps, focus traps, server authority, contrast, responsive overflow). When a PR adds a route or edits page-level CSS, compare shell, hero and surface consistency against at least one existing reference route in the same App scope (or report `Visual Cross-Route Consistency: NOT_RUN`).",
            "Report findings sorted by P0/P1/P2 with exact rule IDs, file/line references, and explicit `NOT_RUN` list for manual/AT checks.",
        ],
        "write_scope": "Read-only. Zero filesystem writes.",
        "pos_ex": "\"Review my staged UI diff for accessibility and token compliance.\"",
        "neg_ex": "\"Fix the contrast issues in buttons.css.\" (Use `uxui-fix`.)",
    },
    {
        "name": "uxui-audit",
        "triggers": "Request to audit UI quality, accessibility, consistency or frontend architecture (folders, shared UI, templates, imports, tokens).",
        "non_triggers": "Requests to edit code directly or audit backend-only infrastructure.",
        "steps": [
            "Run `uxui context --json`, `uxui doctor --json`, and `uxui verify --scope full --json`.",
            "Inspect representative UI files against applicable Core, Profile, and Pattern MUST/SHOULD rules.",
            "Separate deterministic tool findings from manual inspection findings; explicitly list `NOT_RUN` gates (screen reader, real devices, backend auth).",
            "For web UI in scope, consult ARC-001 through ARC-006 (including ARC-005 token tracing and ARC-006 shell/surface/cross-app parity) in `vendor/rulebook/core/frontend-architecture.md` if present. On an older pin, report missing guidance as `NOT_RUN`; never silently switch versions. No web UI: N/A with reason.",
            "Visual Cross-Route Audit (when an App scope has >= 2 routes): compare side-by-side screenshots (`1280x800` and `375x812`, Light/Dark if supported) across 5 axes — header/footer shell, `PageHero` rhythm, `Card` and `Surface` language, typography/`max-width` density, and global control placement (e.g. theme toggle) — plus cross-app brand coherence in multi-app repos. If browser rendering is unavailable, state `Visual Cross-Route Consistency: NOT_RUN` at the top of the report.",
            "Map actual route → layout/template → feature → component → style/token owners and import edges with file:line. Record samples, exclusions, aliases, public entry points, type-only vs runtime cycles, reusable behavior and change impact. Mark unresolved targets `NOT_RUN`.",
            "Label each observation manual or computed (tool and scope); verify does not grade ARC. Distinguish framework facts, SHOULD advice and documented project policy. Explain risk, tradeoffs, staged moves, non-goals and retests without prescribing a tree or editing files.",
            "Deliver a prioritized P0/P1/P2 audit report with exact rule IDs and actionable remediation options.",
        ],
        "write_scope": "Read-only. Zero edits to application code or project config.",
        "pos_ex": "\"Audit our marketing landing page and report all P0/P1 UX and accessibility gaps.\"",
        "neg_ex": "\"Refactor the hero banner CSS right now.\" (Use `uxui-build` or `uxui-banner`.)",
    },
    {
        "name": "uxui-fix",
        "triggers": "Explicit request to repair specific audit/review findings or verifier errors.",
        "non_triggers": "Read-only reviews, speculative redesigns, or unrelated backend changes.",
        "steps": [
            "Confirm the exact finding IDs / rule IDs authorized for repair and load context (`uxui context --json`).",
            "Apply minimal targeted edits strictly within authorized source roots; never suppress lint rules blindly or edit `vendor/rulebook/`.",
            "Re-run `uxui verify --scope changed --json` (or `--scope full`) and verify each targeted finding is resolved without regressions.",
            "Report before/after evidence, exit status, and remaining unfixed or `NOT_RUN` items.",
        ],
        "write_scope": "Minimal authorized application source files tied to the approved findings only.",
        "pos_ex": "\"Fix findings #1 and #2 (missing label association and raw hex in checkout.css) and reverify.\"",
        "neg_ex": "\"Just tell me what is wrong with this page.\" (Use `uxui-audit`.)",
    },
    {
        "name": "uxui-verify",
        "triggers": "Request to verify UI changes, check release readiness, or run UXUI CI checks locally.",
        "non_triggers": "Requests to edit code, design new features, or run backend-only unit tests.",
        "steps": [
            "Run `uxui doctor --json` to confirm runtime pin and adapter health.",
            "Run `uxui verify --scope changed --json` (or `--scope full --release --json` when checking release readiness).",
            "Report exact command, exit code, checked files, issues, accepted risks, and all `NOT_RUN` / `UNSUPPORTED` dimensions honestly.",
            "Report the verify status as given (PASS, NO_NEW_ISSUES, N/A, PARTIAL, FAIL, NOT_RUN, BLOCKED, ERROR; a status, not a path); never report `NO_NEW_ISSUES` or `PARTIAL` as `PASS`: give `NO_NEW_ISSUES` with its `conformanceGaps` and `PARTIAL` with what was not checked.",
        ],
        "write_scope": "Read-only. Zero application code modifications.",
        "pos_ex": "\"Run full UXUI release verification and show me the JSON ledger.\"",
        "neg_ex": "\"Add a dark theme toggle to the header.\" (Use `uxui-theme` or `uxui-build`.)",
    },
]
