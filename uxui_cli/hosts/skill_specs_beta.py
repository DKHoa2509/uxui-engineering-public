"""Skill specs of the beta-release Skills (moved from `tools/skill_specs.py`, Story 8.1; AD-15).
Story 8.2: bodies only; release, mode, description and Task hint live in the Workflow contract.

Rendered after the alpha Skills; see `skill_specs_alpha.py`.
"""
from __future__ import annotations

BETA_SKILL_SPECS: list[dict] = [
    {
        "name": "uxui-tokens",
        "triggers": "Token architecture changes, new semantic roles, brand palette updates, or DTCG export work.",
        "non_triggers": "Routine feature UI coding that should consume existing tokens.",
        "steps": [
            "Inspect `vendor/rulebook/tokens/README.md`, `vendor/rulebook/tokens/modes.json`, and `vendor/rulebook/tokens/coverage-contract.json`.",
            "Propose token RFC documenting semantic role, layer compliance (no primitive leak), contrast pairs, and compatibility impact (SemVer).",
            "In a consumer repo: map the repo's own tokens to Framework roles in the Token bridge (`governance/token-bridge.json`, format in `vendor/rulebook/governance/token-bridge.md`), run `uxui doctor --json` for `tokenBridgeDigest`, and leave `approvedDigest` to a reviewer who is not the owner. A new brand, theme or role is a request to the Framework maintainers.",
            "In the Framework source repository only: change the JSON source tokens, run the token build and the full contrast verification, and verify zero generated drift.",
            "Finish with `uxui verify --scope full --format summary`; a repo that uses a Token bridge gets `NO_NEW_ISSUES` at best, never `PASS`.",
        ],
        "write_scope": "Consumer repo: the Token bridge and the app's own token files, when authorized; never any file under `vendor/rulebook/`. Framework source repository: the JSON token sources only, never generated CSS.",
        "pos_ex": "\"Add a semantic accent token for AI draft cards and verify contrast across light/dark.\"",
        "neg_ex": "\"Build a modal dialog using existing tokens.\" (Use `uxui-component`.)",
    },
    {
        "name": "uxui-theme",
        "look_only": True,
        "triggers": "Dark mode, density switching, nested theme/density scopes, or brand theming tasks.",
        "non_triggers": "Backend tasks or unrelated content edits.",
        "steps": [
            "Check the declared modes in `design.config.json`.",
            "Apply complete `data-brand`, `data-theme`, `data-density` tuples on scoped containers, each setting its own `color` and `background` from semantic tokens (children inherit the computed color, not the token); import both `vendor/rulebook/tokens/tokens.css` and `vendor/rulebook/tokens/runtime.css`.",
            "Verify computed styles, nested resets (light inside dark), elevation/focus visibility, and `uxui verify --scope changed --json`.",
        ],
        "write_scope": "Authorized UI style/markup files within project source roots.",
        "pos_ex": "\"Add a compact dark-mode workspace scope inside our light marketing shell.\"",
        "neg_ex": "\"Check if our backend JWT middleware validates tenant IDs.\" (Backend-only.)",
    },
    {
        "name": "uxui-component",
        "look_only": True,
        "triggers": "Creating or evolving a reusable UI component (Button, Dialog, Input, Table, Tabs, Toast, etc.).",
        "non_triggers": "One-off page copy edits or backend service code.",
        "steps": [
            "Search for the part under its name, synonyms, role and `--ds-component-*` tokens. If one exists, import it, or change or extend it at its owner file; name that file and list the places that change with it; create a new part only when behavior differs, and record why (`CMP-002`).",
            "Define proportional contract (`CMP-001`: minimal/interactive/high-risk) covering states, keyboard navigation, ARIA, semantic tokens, and one role per button with its off state (`CMP-009`).",
            "Implement component with native semantics first, verify with `uxui verify --scope changed --json`, and document manual AT checks as `NOT_RUN` if unexecuted.",
        ],
        "write_scope": "Authorized component source, styles, and component tests.",
        "pos_ex": "\"Create a reusable accessible modal dialog component with focus restoration fallback.\"",
        "neg_ex": "\"Write a database migration for user preferences.\" (Backend-only.)",
    },
    {
        "name": "uxui-responsive",
        "look_only": True,
        "triggers": "Responsive layout fixes, mobile reflow, sticky header/bottom CTA obstruction, or viewport testing.",
        "non_triggers": "Backend tasks or non-visual logic.",
        "steps": [
            "Start from `RSP-001..008`, `RSP-012` and `A11Y-004`.",
            "Use fluid container/grid layouts, `min-height` + block padding (never fixed heights that clip wrapped text), and keyboard-accessible local scroll wrappers for tables.",
            "Run `uxui verify --scope changed --json` and measure the touched screens in a browser with `vendor/rulebook/testing/phone-probe.md`, `vendor/rulebook/testing/density-probe.md` and `vendor/rulebook/testing/focus-probe.md` at the sizes of `vendor/rulebook/testing/test-matrix.md`; a size, engine or real device that was not run is `NOT_RUN`.",
        ],
        "write_scope": "Authorized layout CSS and HTML/component markup.",
        "pos_ex": "\"Fix horizontal overflow on the pricing table at 320px and 390px viewports.\"",
        "neg_ex": "\"Add a Redis cache layer for product prices.\" (Backend-only.)",
    },
    {
        "name": "uxui-accessibility",
        "triggers": "Accessibility audit, WCAG 2.2 AA review, keyboard/focus check, or screen-reader readiness review.",
        "non_triggers": "Backend-only tasks or unapproved code refactors (pair with `uxui-fix` to edit).",
        "steps": [
            "Fill `vendor/rulebook/testing/accessibility-checklist.md` (55 criteria) once for the app; for a page write only what differs from it.",
            "Run `uxui verify --scope full --format summary` for the automated HTML, ARIA and contrast checks.",
            "Measure focus, touch areas and covered parts in a browser with `vendor/rulebook/testing/phone-probe.md`, `vendor/rulebook/testing/density-probe.md` and `vendor/rulebook/testing/focus-probe.md`; what no browser ran is `NOT_RUN`.",
            "Map findings to exact WCAG 2.2 criterion IDs (`1.4.1`, `1.4.3`, `1.4.10`, `2.4.11`, `2.5.8`, `4.1.2`, `4.1.3`, etc.); mark every unexecuted manual/AT criterion `NOT_RUN`.",
        ],
        "write_scope": "Read-only unless user explicitly invokes `uxui-fix` for approved repairs.",
        "pos_ex": "\"Evaluate our checkout form against WCAG 2.2 AA and populate the criterion worksheet.\"",
        "neg_ex": "\"Deploy our Docker container to staging.\" (DevOps; do not activate.)",
    },
    {
        "name": "uxui-banner",
        "look_only": True,
        "triggers": "Homepage hero, campaign banner, category banner, or responsive image/crop work.",
        "non_triggers": "ERP data tables, backend jobs, or text-only documentation edits.",
        "steps": [
            "Ask first whether the product has a hero or a banner (look at its routes and pages). None: record `N/A` with that reason and stop.",
            "Read `vendor/rulebook/patterns/media-banner.md` (`MED-*`) and `vendor/rulebook/profiles/landing-content.md` (`LND-*`).",
            "Separate CSS display dimensions from source pixel dimensions; use `<picture>`/`srcset`/`sizes`, reserved dimensions, and HTML heading/CTA instead of text baked into images.",
            "Landing hero: follow the landing section of `vendor/rulebook/profiles/landing-content.md` — one focal point and one primary CTA with a real destination; build it opaque first, then add effects; give stacked Vietnamese diacritics room in the heading.",
            "Verify reflow, CTA bounds, contrast over real imagery, and `uxui verify --scope changed --json`; mark real-image crop/LCP as `NOT_RUN` if only synthetic assets exist.",
        ],
        "write_scope": "Authorized hero/banner markup, styles, and media assets.",
        "pos_ex": "\"Build a responsive homepage marketing hero with separate desktop and mobile art direction.\"",
        "neg_ex": "\"Refactor our ERP invoice export CSV escaping.\" (Use `uxui-enterprise`.)",
    },
    {
        "name": "uxui-enterprise",
        "look_only": True,
        "triggers": "Data tables, dashboards, CRM inboxes, ERP sync/conflict UI, bulk actions, or CSV import/export.",
        "non_triggers": "Simple public marketing landing pages or backend-only migrations.",
        "steps": [
            "Ask first whether the product has the screen in question: a table, dashboard, inbox, bulk action or import. None: record `N/A` with that reason and stop.",
            "Consult `vendor/rulebook/patterns/data-table.md`, `vendor/rulebook/patterns/dashboard.md`, `vendor/rulebook/patterns/realtime.md`, `vendor/rulebook/patterns/data-operations.md`. For a list, record the target of whole visible rows and the window size, then measure (`ENT-005`, `vendor/rulebook/testing/density-probe.md`).",
            "Enforce server authority, explicit tenant/branch context, distinct empty/forbidden/stale states, safe partial batch retry, and CSV formula escaping.",
            "Verify with `uxui verify --scope changed --json` and explicitly document backend concurrency/permission E2E tests as `NOT_RUN` until run on staging.",
        ],
        "write_scope": "Authorized enterprise workspace UI files.",
        "pos_ex": "\"Implement bulk invoice approval with partial failure reporting and version conflict handling.\"",
        "neg_ex": "\"Design a homepage hero banner.\" (Use `uxui-banner`.)",
    },
    {
        "name": "uxui-ai",
        "look_only": True,
        "triggers": "Chat UI, AI draft/copilot panels, agent run status, tool approval dialogs, or human handoff UX.",
        "non_triggers": "Standard CRUD forms without AI features or backend-only ML training scripts.",
        "steps": [
            "Ask first whether the product shows AI output or lets an agent act (search the routes and the code for a chat, draft, assistant or model call). None: record `N/A` with that reason and stop.",
            "Read the Rules of `uxui rules --task ai --json`, `vendor/rulebook/patterns/ai-interactions.md` (`AIU-001..005`) and `vendor/rulebook/profiles/ai-native.md`.",
            "Visually and semantically separate AI drafts from server-confirmed state; require explicit preview + approval for high-impact mutations; never fabricate confidence percentages or citations.",
            "Run `uxui verify --scope changed --json` and record AI red-team/prompt-injection/eval gates as `NOT_RUN` until executed.",
        ],
        "write_scope": "Authorized AI feature UI files.",
        "pos_ex": "\"Build an AI customer-reply draft panel with ERP source status and explicit human approval modal.\"",
        "neg_ex": "\"Tune hyperparameters for our embedding model.\" (Backend ML; do not activate.)",
    },
    {
        "name": "uxui-migrate",
        "triggers": "Explicit request to upgrade rulebook versions, migrate legacy CSS/tokens, or modernize legacy UI.",
        "non_triggers": "Greenfield UI features or read-only audits.",
        "steps": [
            "Run `uxui status --json`, then preview: `uxui update --to <version> --artifact <consumer-zip> --sha256 <hash> --dry-run --json` for an installed repo, or `uxui init --dry-run --json` for a new one. Take the hash from the verified `SHA256SUMS.txt` of the intended release, never from the ZIP you are about to install.",
            "Inventory legacy tokens, exceptions, custom brands, and active routes; preserve `vendor/rulebook/tokens/tokens.css` compatibility paths.",
            "Apply migration only after explicit authorization; verify zero broken imports, run `uxui verify --scope full --format summary`, and confirm rollback readiness.",
        ],
        "write_scope": "Authorized migration targets only; never silently overwrite modified customer files or delete exceptions.",
        "pos_ex": "\"Migrate this v3 consumer repo to UXUI v4 schema v2 while preserving our custom brand tokens.\"",
        "neg_ex": "\"Check status of installed rules.\" (Use `uxui-context` or `uxui status`.)",
    },
]
