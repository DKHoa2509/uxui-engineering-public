# DESIGN — Consumer configuration contract

Machine-readable source is `design.config.json`, validated by [schema](schemas/design.config.schema.json). Do not duplicate values in free-text files. Declare product/owner, status (draft/approved), `tier`, web/no-ui, profiles, source roots, generated roots, modes, adapters, WCAG scope, performance budget/support/exception references, version and installed manifest pin. All paths relative to repo; no symlink or traversal; no overlap authored/generated roots.

| Tier | Required baseline | Additional depth |
|---|---|---|
| lite | Core MUST incl. security, a11y, integrity; config + static CSS/HTML, critical journey | Small public site, applicable evidence only; no feature pattern not used |
| standard (default) | Same mandatory floor | Browser matrices, component contract/evidence, budget/UX and integration by profile |
| strict | Same mandatory floor | Reject design-literal exception as static PASS; security review, critical recovery/transaction evidence and independent approval before rollout |

Tier never weakens legal/security/accessibility MUST. This RC automates config validation, CSS/HTML checks plus JSX/TSX/JS static class and style values (no Node process; JS syntax errors make a file PARTIAL) and strict no-accepted-exception static behavior; deeper tier gates need product evidence/owner integration. Unsupported adapter blocks the automated scope. Native guidance is not native implementation. For multi-scope product, use separate configs/paths per scope in this RC; no implicit merging by order.

Runtime: every explicit scope (root or nested or portal) declares a full tuple e.g. `data-brand="emerald" data-theme="dark" data-density="compact"`; child without attributes inherits. For changing only one axis, resolve nearest tuple and write all three attributes; nested explicit reset is deliberate. Never place a partial tuple. Test portal with explicit copied tuple. CSS token generator exports all supported combinations. See [tokens](tokens/README.md).

## Evidence

Each criterion/test records scope, revision, environment, expected/observed, status and evidence reference. Draft fixtures are not a production approval. For release claim, additionally require applicable RG-01..10, reviewed rights, real pilot, AT and security evidence. See [RELEASE](RELEASE.md).
