# ADR 0002: roles for app chrome and error text, a visible hover and touch sizes

- Status: accepted
- Date: 2026-12-24
- Changes: `requiredPairs` of `tokens/coverage-contract.json`, 103 to 116 pairs; dark `bg.hover`, `bg.subtle`, `action.ghost.hover`, `action.secondary.hover`

## Context

Two production apps reported gaps in the roles:

- No role for a sidebar and header, so apps gave them `bg.surface`, the colour of the content.
- Error text under a field used `status.danger.fg`. In the dark theme that is `danger.100`, made for text on a red fill: on a plain background it looks like normal text.
- In the dark theme `bg.elevated`, `bg.subtle` and `bg.hover` were one colour, so hovering an item of a menu changed nothing, and no check noticed.
- `compact` gives 32px targets and 14px inputs, also when the pointer is a finger.

## Decision

- Add `color.chrome.bg/.fg/.hover/.selected-bg/.selected-fg/.border` and `color.text.danger`; `component.input.error` points to `text.danger`.
- In the dark theme `bg.hover` becomes `neutral.750` and `bg.subtle` `neutral.850`. The token build now fails when `bg.hover` is less than 1.05:1 from the page, surface, elevated or subtle background in any mode or preset.
- The 13 new pairs are marked `optional`: the Framework palettes must pass them, but a Token bridge that does not map these roles is not `PARTIAL` because of them.
- `tokens.css` raises the control size and control text tokens to 44px and 16px inside `@media (pointer: coarse)`, in every density.

No pair is removed and no minimum is lowered.

## Consequences

- Dark hover rows, ghost and secondary buttons are slightly lighter on hover; subtle panels slightly darker.
- A `compact` screen is taller on a phone or tablet. With a mouse nothing changes.
- A Token bridge that maps the new roles is measured against them.
