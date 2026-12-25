---
id: SPEC-visible-density
status: ready-for-dev
baseline_revision: 7846c92
risk: medium
---

# Visible density, button roles and copied parts (feedback round 3 on alpha.11)

## Intent

A product team followed every token and got `PASS`, and its owner still saw a screen that was too large, had no clear main action,
lost the red of dangerous buttons in the dark theme and held three copies of one badge. Twenty points (33–52) were audited against
the code. The Framework gets the missing tokens, Rules, one Check, four notes and one browser probe; nothing that a repo may do on
purpose becomes an Issue.

## Decisions

| Point | Audit | What changes |
|---|---|---|
| 33 visible rows | confirmed; no universal number | `ENT-005` (SHOULD), numbers of the probe |
| 34 small control is 35px | confirmed, comfortable too (38 > 36) | `space.control-small-padding-y` 4px, build gate `control_box.py`, enterprise inputs |
| 35 secondary grounds | partly: "exactly one primary" is too strict | `CMP-009` (SHOULD): at most one per task group |
| 36 no 16px step in compact | confirmed | `font.title` |
| 37 phone frame | partly: navigation may give way, not must | `RSP-012` (SHOULD) |
| 38 filters | partly: the effect counts, not three fields | `NAV-003` |
| 39 `<small>` | arithmetic confirmed, MUST is not: no Rule or WCAG minimum | zero-specificity floor in `runtime.css` |
| 40 44px for the mouse | cause fixed in alpha.11 | note `largeControlSizes`, README |
| 41 stray tooltip | confirmed, beyond WCAG 1.4.13 | `A11Y-006` ("nên"), probe |
| 42 two heights in a row | confirmed | `CMP-007`, probe |
| 43 cut bottom | confirmed, SHOULD | `FND-005`, probe |
| 44 off and ready | partly: `FRM-002` keeps submit enabled | `CMP-009`, probe |
| 45 internal and outgoing | confirmed | `INT-006` (SHOULD), manual |
| 46 quiet danger | color exists since alpha.11, role missing | `button.danger-quiet.*`, note `dangerTextOffStatus`; danger only, because `success`, `warning` and `info` have no text role for a plain ground to point to (ADR 0003 leaves them for later) |
| 47 divider as control edge | Rule exists (`FND-003`, MUST), no Check | Check `field-border`, note `dividerButtonBorders` |
| 48 selected item | confirmed in one mode, weak in all | `selection.border` |
| 49 two roles, one look | confirmed | `CMP-009`, probe |
| 50 grey information | partly: no limit on hues; not decidable from source | `CMP-006` (what a color means, per screen). Declined: a color scale for information (amounts, codes, headings, reminders); which of them matter differs per product, so the product decides |
| 51 copied parts | confirmed; "family in two files" reports sound repos | note `repeatedComponentBuilds`, `CMP-002`, Skills |
| 52 status icons | color exists as `status.*.border`, role missing | `status.*.icon` |

## Always

- Existing token values stay. Every new contrast pair is `optional` and holds a new role: a Token bridge gets no new Issue or `PARTIAL`.
- No new MUST and no `wcag` on new Rules. Notes never change a status.
- `field-border` is the only change that can turn `PASS` into `FAIL`; the changelog says so.
- Tests run on GitHub Actions only.

## Never

- Reuse of `NAV-005`, `FND-010`, `RSP-009`–`RSP-011`, `FDB-004` (pull request #24).
- A fixed number of rows, colors or primary buttons. A Check for status labels without a status color.

## Acceptance

- AC-1: WHEN the tokens are built, the system shall fail if a control's text, padding and border exceed its size in any mode, with a fine or a coarse pointer.
- AC-2: WHEN a bridge does not map a new role, `uxui verify` shall return what it returned before.
- AC-3: WHEN `input`, `select` or `textarea` has the divider color on all four sides, `uxui verify` shall report `field-border` once per selector, and nothing for an underline, a disabled field, a checkbox or a field whose later rule sets a control border.
- AC-4: WHEN a component is built in two or more CSS files of the run, across App scopes, `consistencySignals.repeatedComponentBuilds` shall name the files; the status shall not change.
- AC-5: WHEN the density probe runs in Chromium and WebKit, it shall report every known defect, and nothing on sound layouts and the Reference consumers.
- AC-6: WHEN the Rules are indexed, `CMP-009`, `INT-006`, `RSP-012` and `ENT-005` shall exist as SHOULD, and the compact context shall stay within its budget.
- AC-7: WHEN `uxui-build` or `uxui-component` writes a part, its Skill shall ask to find the existing one, import it and name its owner.
