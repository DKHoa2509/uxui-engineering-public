# Sources and provenance — reviewed 2026-12-07

## Primary / official references checked in this revision

| Source | Scope used | Status |
|---|---|---|
| [DTCG Format Module 2025.10](https://www.designtokens.org/TR/2025.10/format/) | typed values, aliases, group format; Community Group report 28/10/2025, not W3C Recommendation | Reviewed |
| [DTCG Color Module 2025.10](https://www.designtokens.org/TR/2025.10/color/) | sRGB structured color | Reviewed |
| [WCAG 2.2](https://www.w3.org/TR/WCAG22/) | A/AA, contrast, target, focus, reflow, auth | Reviewed |
| [ARIA APG Dialog](https://www.w3.org/WAI/ARIA/apg/patterns/dialog-modal/), [Combobox](https://www.w3.org/WAI/ARIA/apg/patterns/combobox/), [Grid](https://www.w3.org/WAI/ARIA/apg/patterns/grid/) | Interaction guidance; test implementation/AT, examples not proof of conformance | Reviewed |
| [Web Vitals](https://web.dev/articles/vitals), [TBT](https://web.dev/articles/tbt) | Field thresholds, p75, lab TBT | Reviewed |
| [Google Search AI optimization guide](https://developers.google.com/search/docs/fundamentals/ai-optimization-guide) | llms.txt not used by Google Search | Reviewed |

“Reviewed” means consulted official source for the specified claims, not tested all products or every linked page. Accessibility checklist is a worksheet; normative text prevails.

## Frontend architecture references (reviewed 2026-12-15)

- [Next.js project structure](https://nextjs.org/docs/app/getting-started/project-structure) and
  [Server and Client Components](https://nextjs.org/docs/app/getting-started/server-and-client-components):
  App Router colocation, module and composition boundaries, not a mandatory folder scheme.
- [Node.js package entry points](https://nodejs.org/api/packages.html#package-entry-points) and
  [TypeScript modules](https://www.typescriptlang.org/docs/handbook/modules/reference.html):
  declared subpaths, conditions, erased type imports and compiler versus runtime resolution.
- [Nx module boundaries](https://nx.dev/docs/features/enforce-module-boundaries) and
  [ESLint no-restricted-imports](https://eslint.org/docs/latest/rules/no-restricted-imports):
  configurable project constraints and static import restrictions. No tool installation is required.
- [ARC guidance](../core/frontend-architecture.md) is an engineering synthesis. The examples,
  layer names and SHOULD recommendations are not external requirements or compliance certifications.

## Origin material and other reference systems

- Original v1.2 (evidence package) and its 10 illustrations: user-provided source. Original audit of website and Facebook community notes are historical claims, not independently verified in v2.0. No Facebook post permalink was supplied; no membership/statistics or quotations are used as authority in active rules. The 11 generated `images/` illustrations and their generator are withheld from this distribution pending provenance review.
- Original design systems references: [designsystems.one](https://www.designsystems.one/), [Carbon](https://carbondesignsystem.com/), [Primer](https://primer.style/), [GOV.UK](https://design-system.service.gov.uk/), [Material](https://m3.material.io/), [Apple HIG](https://developer.apple.com/design/human-interface-guidelines/). Useful further reading; not all independently audited in this revision.
- Internal design choices (MUST/SHOULD/MAY, 36/44/48px, density, 4px spacing, release gate, Enterprise/AI patterns, source authority, verification tooling) are recommendations of this rulebook, not attributed to an external standard. Security/privacy rules are baseline product guidance, not legal/security certification.

- [Stylelint rules](https://stylelint.io/user-guide/rules/) and [ESLint flat config](https://eslint.org/docs/latest/use/configure/configuration-files): optional adapters; not executed in offline environment.
- [WCAG non-text contrast](https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast) and [Resize text](https://www.w3.org/WAI/WCAG22/Understanding/resize-text.html): adjacent colors and resize outcome, not arbitrary units.
