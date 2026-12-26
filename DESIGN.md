# DESIGN — Consumer configuration contract

Machine-readable source is `design.config.json`, validated by [schema v2](schemas/design.config.v2.schema.json). Do not duplicate values in free-text files. Declare product/owner, status (draft/approved), `tier`, web/no-ui, profiles, source roots, generated roots, modes, adapters, WCAG scope, performance budget/support/exception references, version and installed manifest pin. All paths relative to repo; no symlink or traversal; no overlap authored/generated roots.

| Tier | Required baseline | Additional depth |
|---|---|---|
| lite | Core MUST incl. security, a11y, integrity; config + static CSS/HTML, critical journey | Small public site, applicable evidence only; no feature pattern not used |
| standard (default) | Same mandatory floor | Browser matrices, component contract/evidence, budget/UX and integration by profile |
| strict | Same mandatory floor | Reject design-literal exception as static PASS; security review, critical recovery/transaction evidence and independent approval before rollout |

Tier never weakens legal/security/accessibility MUST. `uxui verify` automates config validation, CSS/HTML checks plus JSX/TSX/JS static class and style values (no Node process; JS syntax errors make a file PARTIAL) and strict no-accepted-exception static behavior; deeper tier gates need product evidence/owner integration. An adapter name that no Source adapter runs is a config error (`CONFIG_INVALID`, exit 2); a source file no adapter reads (Vue, Svelte, Astro, MDX) makes the run `PARTIAL`, never `PASS`. Native guidance is not native implementation. A repo with several apps declares each one in `scopes[]` of the same config (schema v2): `name` and `sourceRoots`, plus its own `profiles`, `adapters`, `modes` and `adapterOptions` where they differ. A file belongs to the scope with the longest matching source root; `inScope: false` leaves an app out and is reported as `SCOPE_EXCLUDED`, never `PASS`. Check or load one app with `uxui verify --app-scope <name>` and `uxui context --app-scope <name>`.

Runtime: every explicit scope (root or nested or portal) declares a full tuple e.g. `data-brand="emerald" data-theme="dark" data-density="compact"`; child without attributes inherits. The scope element also sets `color` and `background` from semantic roles, because children inherit the outer computed text color. For changing only one axis, resolve nearest tuple and write all three attributes; nested explicit reset is deliberate. Never place a partial tuple. Test portal with explicit copied tuple. CSS token generator exports all supported combinations. See [tokens](tokens/README.md).

## Evidence

Each criterion/test records scope, revision, environment, expected/observed, status and evidence reference. Draft fixtures are not a production approval. For release claim, additionally require applicable RG-01..10, reviewed rights, real pilot, AT and security evidence. See [RELEASE](RELEASE.md).
