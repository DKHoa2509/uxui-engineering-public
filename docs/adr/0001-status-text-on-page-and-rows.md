# ADR 0001: check status text on the page and on hovered and active rows

- Status: accepted
- Date: 2026-12-22
- Changes: `requiredPairs` of `tokens/coverage-contract.json`, 91 to 103 pairs

## Context

Status text (`success`, `warning`, `danger`, `info`) also appears on the page background and inside table rows, which
change color on hover and when active. The contract did not require those pairs, so nothing measured them. In the
`clarity` preset, light theme, `danger` text on an active row had a contrast of 4.29:1, below the 4.5:1 of WCAG 1.4.3.

## Decision

- Require 4.5:1 for the four status text roles on `bg.page`, `bg.hover` and `bg.active`.
- Fix the failing color instead of lowering the floor: `clarity` sets `danger.700` to `#b01a1a` (4.63:1 on an active row).

No pair is removed and no minimum is lowered.

## Consequences

- Each preset is checked with 1,236 pair and mode combinations instead of 1,092.
- A Token bridge is measured against the new pairs too, so a project may see new contrast Issues.
- Projects that use `clarity` get a slightly darker red for danger text, buttons and borders in the light theme.
