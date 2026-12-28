# ADR 0004: a subtle ground that can be seen, and picture sizes that stay

- Status: accepted
- Date: 2026-12-28
- Changes: `requiredTokens` of `tokens/coverage-contract.json`, 380 to 383 tokens; three dark grays of the `clarity` preset

## Context

- In the dark theme of `clarity`, `bg.subtle` (`#1e2430`) on `bg.surface` (`#1d1d1f`) was 1.08:1, and on `bg.elevated` 1.06:1. Table heads, quotes and tab strips could hardly be seen. The blue-gray was chosen for the default palette (1.10:1 on both), not for the plain grays of `clarity`.
- With a finger the control sizes grow to 44px (`A11Y-003`). Apps used them for logos, avatars and small pictures too, because no semantic size stays the same and a raw length is an Issue. Those pictures grew and pushed the layout.

## Decision

- `clarity` gets its own `neutral.750`, `neutral.800` and `neutral.850` (`#38383c`, `#2d2d30`, `#252528`). There is no room for a visible step between the old surface and the old elevated ground, so all three move: subtle on surface 1.10:1, elevated on subtle 1.11:1, hover on elevated 1.18:1. App chrome follows, it shares `neutral.850`.
- The token build fails when `bg.subtle` is below 1.09:1 on `bg.surface` or `bg.elevated` in a dark theme, or 1.04:1 in a light one, in every mode and preset. These are steps to see an area, not a WCAG limit; an edge or a border carries what must be seen.
- Add `size.avatar` (36px) and `size.thumbnail` (64px), the same in every density and with every pointer.
- The phone probe counts the area that takes the touch, so a control may keep its look and get its 44px from an `::after`.

## Not chosen

- Control sizes that stay small with a finger, and only `size.hit-target` that grows: every app that uses the control tokens for its buttons would get targets under 44px at its next update, without a word.
- A note of `verify` about control sizes on pictures: a class name does not say what the element is.

## Consequences

- An app with the `clarity` preset sees slightly different dark grays after the update. The default palette does not change.
- A Token bridge misses nothing: no contrast pair is added.
