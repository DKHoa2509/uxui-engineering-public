# Changelog

## 4.0.0-alpha.14 — What the owner has not seen

Feedback of a product team on alpha.12 and a trial of how an agent reports its own choices. No new Rule and no new Check. The dark
grays of the `clarity` preset change; the default palette does not.

### Skills

- Added: `uxui-build` and `uxui-design` end with a **Self-decided** list. It names all data and behavior the agent invented (prices, hours,
  people, policies, mock states), with file and line, and at most five choices of look the owner might change. `none` is the
  expected answer for a routine edit. Both Skills ask first when business facts are missing, and sample data says so on screen
  (`CNT-001`). In a small trial with the same task (one run each) the page made with this wording labelled its sample prices, hours
  and policies; the page made with an open question for "all decisions and alternatives" showed them as real.

### Tokens

- Changed: the preset `clarity` has its own dark grays for `bg.subtle`, `bg.elevated`, `bg.hover` and the app chrome. A table head or a quote on a
  dark surface was 1.08:1 and is 1.10:1; on an elevated layer it was 1.06:1 and is 1.11:1. The token build now fails when this
  step is too small in any mode or preset. See `docs/adr/0004-subtle-ground-and-fixed-picture-sizes.md`.
- Added: `size.avatar` (36px) and `size.thumbnail` (64px), the same in every density and with every pointer. The control sizes grow to 44px
  with a finger, so a logo or a small picture that used them grew as well. The control sizes keep their values.
- Added: `tokens/README.md` shows how a small control keeps its look and still takes a touch 44px across.

### Rules and the phone probe

- Changed (MUST, a clearer sentence): `A11Y-006` asks that a modal dialog stands outside every part a narrow or low window can hide. An open
  modal that is not drawn still locks the whole page.
- Added: `hiddenModals` in the result of the phone probe names such a dialog. The guide asks to change the window size with the dialog open.
- Changed: `small` counts the area that really takes the touch. A control with a larger area around it, such as an `::after`, is no longer
  reported.
- Changed: `inKeyboardView` returns a promise (`await` it). After scrolling to the field in use it also moves the simulated slide as far as the
  field needs, so an ordinary page that scrolls is measured as a phone shows it.
- Changed (SHOULD): `CMP-007` names the sizes for pictures.

- **Upgrade:** Install the matching CLI, preview the consumer update, then run `uxui verify --scope full`. Existing projects keep
  their current pin until explicitly updated.

## 4.0.0-alpha.13 — Only what is wrong, and what was not read

Feedback of a product team on alpha.12 and three independent audits. No new Rule, no new Check, no token value changed. Results can
change in both directions, so preview with `uxui verify --scope full` before updating CI, and read "More Issues after an update" in the
upgrade guide.

**What can turn a passing repo into a failing one:**

- a raw class between two template marks (`class="{% if on %}text-red-500{% endif %}"`);
- a raw value inside `@variant` or `@plugin`;
- `appearance: none` on a `select` that is set only inside a narrower `@media`, `@container` or `@scope`;
- a raw class under a `className` key of an object, or in a constant or lookup table of the same file.

**What can turn `PASS` or `NO_NEW_ISSUES` into `PARTIAL`:** template files, HTML in strings and Angular bindings, which no Check reads. An
ordinary run still exits 0; `--release` refuses.

**Baseline:** Issues about themes and modes moved from the page Check's old Rule to `FND-007` and have a new fingerprint. Preview with
`uxui baseline --rewrite --dry-run`, then `--apply`.

**Copies of the Envelope schema** must be updated together with the CLI: `consistencySignals` has four new keys
(`localLinksToReview`, `controlNamesFromData`, `stickyWithoutScrollPadding`, `wordBreakOnRoot`).

**MCP:** `uxui_verify` now returns a summary. A client that reads the whole result passes `part: "full"`.

### Verify: fewer false findings

- Fixed: `html-document` no longer stops the run on an attribute without a value (`<a href>`, `<img src>`). It keeps to double IDs,
  references to missing IDs and broken `#` links. Inline scripts and styles, external resources and structured data are no Issue
  any more; a relative link without a file is the note `localLinksToReview`. Themes and modes are judged only in an app that uses
  Framework tokens.
- Fixed: HTML with template marks (Jinja, Django, Liquid, Handlebars, ERB, Go) is read around the marks. Classes of both branches
  are checked; an ID, name or class a mark writes is unknown and makes the file `PARTIAL`, not an Issue.
- Fixed: the at-rules of Tailwind (`@custom-variant`, `@variant`, `@plugin`, `@source`, `@slot`, `@reference`, `@screen`) and
  `@font-feature-values`, `@font-palette-values`, `@color-profile` and `@custom-selector` are known. The default `globals.css` of shadcn/ui no longer fails. An
  unknown at-rule makes the file `PARTIAL`. `@custom-media` is resolved across the `.css` files of an App scope.
- Fixed: `click-non-interactive` accepts another way to the same action by keyboard when the file shows it, and says `PARTIAL` when
  the file cannot tell.
- Fixed: `select-appearance` sees an `appearance: none` in another file of the App scope.
- Changed: an empty button with a static `hidden`, or inside `<template>`, is a note. Buttons named by data (`{label}`) are only
  counted (`controlNamesFromData`).
- Fixed: `verify` leaves `.git/index` untouched.

### Verify: JSX and TSX

- Added: constants, lookup tables, static branches of a template and nested merge calls of the same file are read, and their
  classes count for the element that uses them. A forwarded `className`, the body of a `cn()` helper and a class of a CSS module in
  the project no longer make a file `PARTIAL`. On five real projects the files that were only partly checked for this went
  from 178 to 108, 188 to 118, 183 to 127, 232 to 205 and 23 to 8, while more real raw classes were found.
- Changed: a dynamic value counts as not read only where a bare number or color name would itself be an Issue. `sizes`, `media`
  and `rootMargin` are no design lengths. A color the platform wants raw (`theme-color`, manifest, `initial-value`) is fine
  when it equals a token.
- Still not decided: `{...rest}`, constants imported from another file, an exported table another file changes, and the contrast of a
  text color passed as `className` with the background of the component it lands in.

### Verify: what was not read, and a short result

- Added: template files that write HTML (`.php`, `.twig`, `.erb`, `.hbs`, `.cshtml` and others) are `UNSUPPORTED`; one without an HTML
  tag outside its code is not counted. HTML in a string tagged `html` or `svg` or under a `template:` key, and Angular class, style and
  click bindings, make the file `PARTIAL`, named in `partialFiles[].notRead`. `innerHTML`, `el.style` and a template kept in a
  constant are still not noticed.
- Added: `uxui verify --format summary` gives the status, gaps, counts and first 20 Issues in under 12 KB; `--part` and `--page` read one
  list of the result page by page. The full JSON stays the default of the CLI.
- Added: a refused `--release` names the keys of `design.config.json` to change (`configPaths`, `releaseBlockers`).
- Changed: `init` proposes every first-level directory that holds UI files as `sourceRoots`, not only `src`.
- Changed: `browserChecks` also lists `RSP-006` and `RSP-007`.
- Added, in `consistencySignals`, which never change the status: `stickyWithoutScrollPadding` (a bar at the top or the bottom of an app
  without any `scroll-padding`; only with `--scope full`) and `wordBreakOnRoot` (`overflow-wrap: anywhere` or `word-break: break-all` for the
  whole page).

### Browser probes

- Changed: the probes are script files that ship with the Runtime: `testing/phone-probe.js`, `testing/density-probe.js` and the new
  `testing/focus-probe.js`, each loaded after `testing/probe-base.js` with `page.evaluate`. The guides no longer hold a copy. The Runtime
  stays free of any other code: only these four page scripts are allowed, by exact path and without an execute bit.
- Added: the focus probe walks a page with Tab and Shift+Tab and names elements that take the focus while fully covered, and layers
  that are not modal and stay open.
- Added: the phone probe measures a dialog or sheet under the virtual keyboard (`layerInKeyboard`), puts the keyboard down again
  (`resetKeyboard`) and counts the rows of button bars (`bars`).
- Changed: the density probe reports the ground that is really painted. A dark run on a light ground is `NOT_RUN`. What a probe could
  not measure is `null` or listed in `notRun`, never an empty pass.
- Added: lists for a person to judge, under `toReview`: `standaloneLinks`, `brokenWords`, `fieldEdges`, `notDrawn`, `notReached`.
- Changed: screen sizes stand in `testing/test-matrix.md` only, with 1024×768 touch added. CI runs the probes in Chromium,
  Firefox and WebKit.

### `runtime.css`

- Added: in forced colors, what is selected or on (`aria-pressed`, `aria-selected`, `aria-checked`, `aria-current`) has an outline inside its
  box, double while it has the focus.
- Fixed: in forced colors a checkbox, radio, slider, file or color field keeps the border of the browser.

### Rules and Skills

- Changed (MUST, a clearer sentence): `A11Y-002` (a bar at the top or the bottom does not cover the focus: `scroll-padding` on the box that
  scrolls), `RSP-006` (dialogs and sheets with a field under the virtual keyboard), `CMP-005` (a collapsed area hides no error),
  `SEC-005` (the version sent is the one the form was opened with), `RTL-001` (freshness per screen), `FDB-001` (a list that failed
  to load is not shown as empty).
- Changed (SHOULD or advice): `INT-004`, `CNT-002`, `FRM-002`, `FRM-003`, `RSP-012`, `A11Y-006`, `FND-004`; new cases to test in `DSH-001`,
  `DSH-003`, `NAV-003` and `RSP-001`.
- Changed: all 55 WCAG 2.2 A/AA criteria are mapped to an `A11Y-*` Rule. The mandatory floor holds the same Rules as before.
- Changed: a Skill names one `context` command. The Skills for themes, components, responsive, banners, enterprise and AI have a path that only looks;
  `uxui-ai`, `uxui-banner` and `uxui-enterprise` ask first whether the product has such a screen. Full runs are read as a summary first.
  `uxui-help` says what static verify cannot decide.
- Changed: `--task` knows `chat`, `select`, `date`, `focus`, `keyboard`, `mobile` and `phone` on their own, and `copilot`, `realtime`, `inbox` and more
  phrases.

- **Upgrade:** Install the matching CLI, preview the consumer update, then run `uxui verify --scope full`. Existing projects keep
  their current pin until explicitly updated.

## 4.0.0-alpha.12 — Visible density and copied parts

Most entries answer the feedback of a product team on alpha.11. The new Check `field-border` can turn a `PASS` into a `FAIL` in a
repo that passes today: preview with `uxui verify --scope full` before updating CI. It can be turned off with
`checks.field-border` in `design.config.json` (`enabled: false`, with a `reason` and a `replacedBy`). The result is then
`NO_NEW_ISSUES`, not `PASS`.

- Changed: `CNT-002` (SHOULD) lets common icons (close, menu, search, reload, light and dark) drop their visible text in a
  narrow bar when they keep an accessible name, and asks that no close button on a touch screen is labelled with a key such
  as "Esc". The hints component, overlay and responsive select it.
- Changed: the tests and the release gate need only this repository. Checks that compared with older, unpublished commits are
  gone.
- Changed: `templates/ci/uxui-verify.yml` needs no secret. It names the public Framework repository and downloads the wheel
  with the job's own read-only token, so it also works in pull requests from forks and from Dependabot. A copy that uses
  `UXUI_FRAMEWORK_READ_TOKEN` keeps working.

### Tokens

- Added: `space.control-small-padding-y` (4px). A small button with the normal control padding was taller than
  `size.control-small` (38 > 36px, compact 35 > 32px). The token build now fails when text, padding and border of a control
  exceed its size, with a fine or a coarse pointer.
- Added: `font.title` (16px in every density), `selection.border` (edge of a selected item), `status.*.icon` and
  `component.button.danger-quiet.*` (destructive button without a fill). The 44 new contrast pairs are optional: a Token bridge
  gets no new Issue. See `docs/adr/0003-selection-edge-status-icon-control-box.md`.
- Changed: `runtime.css` keeps a `<small>` without a class at 12px or more. It was 11.67px in compact text. Any unlayered rule
  of the app wins. The floor is in no cascade layer itself, so it also beats a size your app sets for such a `<small>` inside
  `@layer`: give the `<small>` a class, or move your rule out of the layer.

### Rules, probe and Skills

Feedback of a product team on alpha.11, checked point by point. Everything new is advice: the four new Rules are SHOULD, no
level changed, and the sentence added to `A11Y-006` (MUST) says «nên» (should).

- Added: `CMP-009` (roles and states of buttons), `INT-006` (who receives what a composer sends), `RSP-012` (an open object on
  a phone) and, for the profile `saas-erp-crm`, `ENT-005` (a target of visible rows, chosen by the product).
- Changed: `CMP-002` (one owner per component), `CMP-006` (status colors), `CMP-007` (one height in a row), `NAV-003` (filters
  leave the first result in view), `A11Y-006` (a tooltip opens only when the pointer moves or a key brings the focus),
  `FND-004` (16px titles, `<small>`) and `FND-005` (content cut in a one-line frame). `FND-003` names the Check `field-border`.
- Added: `testing/density-probe.md`, a script for Chromium and WebKit that measures heights in a row, cut content, buttons that
  look alike, filters that push the results out, stray tooltips and visible rows.
- Changed: `browserChecks` also lists `CMP-007`, `CMP-009` and `RSP-012` as `NOT_RUN`.
- Changed: `uxui-build` and `uxui-component` look for an existing part, import it and name its owner. `uxui-build`,
  `uxui-verify` and `uxui-review` report every `consistencySignals` entry that is not empty, as a note.

### Verify

- Added: the Check `field-border` (`FND-003`): an `input`, `select` or `textarea` whose border on all four sides is the
  decorative divider color, which nothing holds to 3:1. It can turn a `PASS` into a `FAIL`; use `--ds-component-input-border`.
  Not reported: an underline, a checkbox, a field that is disabled or read-only (also through `fieldset:disabled`), a border
  with a side that a rule of the same file turns off or gives another color (not only on hover, on focus or beside an error),
  and a cascade the file does not decide (the order of two layers).
- Fixed: when two rules of a file paint the parent of a text, `declaration-contrast` (`A11Y-001`) measures on the background
  a browser shows: `:where()` adds no weight, and `:is()` weighs as much as its most specific argument. In such a file a
  result can change in both directions.
- Fixed: in HTML, Vue, Svelte, Astro and MDX files, `raw-literal-sweep` (`FND-001`) reads what some Python versions made it
  skip without a word: a `<style>` or `<script>` that never closes, and everything after a malformed character reference such
  as `&#x`. A file that holds one can get new Issues. On Python 3.11.9, the last 3.11 with an installer for Windows and
  macOS, a file with thousands of tags that never close no longer takes minutes.
- Added, in `consistencySignals`, which never change the status: `dividerButtonBorders`; `dangerTextOffStatus` (the danger status
  color off its background is nearly white in the dark theme: use `--ds-semantic-color-text-danger`, in a button
  `--ds-component-button-danger-quiet-fg`); `largeControlSizes` (a 44px control in an app with only the compact density);
  `repeatedComponentBuilds` (a badge, button, card, dialog, input or table built in two or more CSS files, across App scopes;
  whole only with `--scope full`). The Envelope schema requires the new keys: update a copy of it together with the CLI.
- Changed: `uxui verify` without `--json` and `--format` writes one short line per non-empty signal to stderr; stdout is
  unchanged.

- **Upgrade:** Install the matching CLI, preview the consumer update, then run `uxui verify --scope full`. Existing projects keep
  their current pin until explicitly updated.

## 4.0.0-alpha.11 — What a phone shows

Feedback of a product team on alpha.10, checked point by point. The new Checks can raise Issues and turn a `PASS` into a `FAIL`
in a repo that passes today: preview with `uxui verify --scope full` before updating CI. A Check that does not fit is turned
off with `checks.<id>` in `design.config.json`.

### Tokens

- Changed: with a coarse pointer (`pointer: coarse`) every density reaches 44px controls and hit areas and 16px input text.
- Added: `color.text.danger` for error text, `color.chrome.*` for the frame of an app (sidebar and header), and their contrast
  pairs. The error text of an input in the dark theme is readable; a hover in the dark theme is lighter, not darker. See
  `docs/adr/0002-app-chrome-and-error-text.md`.

### Verify: new Checks

- Added: `viewport-height` (`RSP-003`): a height of `100vh` that no `100dvh` or `100svh` corrects.
- Added: `select-appearance` (`CMP-004`): a `select` with its own border or background and no `appearance: none`; Safari then
  ignores its height.
- Added: `control-name` (`A11Y-005`): a button or link holding only an icon, without a name.
- Added: `hover-action` (`A11Y-002`): an action shown only on hover, out of reach of a finger or of the keyboard.

### Verify: fewer false reports

- Fixed: `{ width: 1440, height: 900 }` and other sizes that are no style are no longer raw values (`FND-001`).
- Fixed: the spread of a local constant (`{...props}`) is read; it no longer makes the file `PARTIAL`.
- Fixed: a custom property built only from tokens, such as `--row: color-mix(in srgb, var(--ds-…) 8%, transparent)`, is a known
  token, with its color for the contrast Checks.
- Fixed: the class name `top` of a repo is not read as a Tailwind class without a value.
- Changed: contrast is measured on the background of the parent element or rule in the same file. When the file shows none,
  the Issue says that the page background is assumed.
- Added: `partialFiles` names the lines that were not read.
- Added: `100svh` is a structural length, like `100vh` and `100dvh`.

### Verify: what a person or a browser must look at

- Added: `browserChecks` lists `RSP-003`, `A11Y-003` and `A11Y-004` as `NOT_RUN`: no source file shows them.
- Added: notes in `consistencySignals`, never Issues: names of buttons that hold only components, parts shown only on hover,
  `:hover` outside `@media (hover: hover)`, buttons painted with the inverse background or a text color, `@media not` with a
  new query, icons drawn by hand.
- Added: `testing/phone-probe.md`, a script for Chromium and WebKit that measures touch areas, input text, covered buttons,
  header rows and what a virtual keyboard leaves. It simulates the keyboard; one run on a real iPhone is still needed.
- Added: `iconSet` in `design.config.json` (name, version, license, folders of the icon set).

### Rules, hints and Skills

- Added: `RSP-006` (virtual keyboard, MUST), and as SHOULD `RSP-007` (rows of the header), `RSP-008` (new media queries), `CMP-008`
  (button order of dialogs), `FND-008` (one icon set), `FND-009` (one icon, one meaning), `NAV-004` (one frame color),
  `CNT-005` (truncated text).
- Changed: `A11Y-002`, `A11Y-003`, `A11Y-005`, `CMP-003`, `CMP-004`, `RSP-003` and `RSP-004` say what a phone needs.
- Changed: the hints build, component, design, review, verify and enterprise always select the phone Rules; "mobile header"
  and «đầu trang» are hints. `uxui-build` and `uxui-review` ask for a run at 320, 375 and 844×390 in both engines.
- Changed: `uxui context --json` writes one line per Rule. The document is the same.
- Changed: `init` seeds WebKit (Safari) as `planned` in the support matrix.

- **Upgrade:** Install the matching CLI, preview the consumer update, then run `uxui verify --scope full`. Existing projects keep
  their current pin until explicitly updated.

## 4.0.0-alpha.10 — Windows clones and git programs

The number 4.0.0-alpha.9 was not released.

### Windows clones

- Fixed: a project that Git for Windows checked out with CRLF line endings (`core.autocrlf=true`) no longer stops with
  `PIN_MISMATCH`. `verify`, `doctor`, `status`, `context`, `update`, `rollback`, `repair` and `uninstall` accept a Runtime
  file that differs from the recorded one only in those line endings, also with an alpha.1 Lock and in Backup slots. Any
  other change is still refused, and Release artifacts are still checked byte for byte. The `.gitattributes` line in the
  upgrade guide is needed only for 4.0.0-alpha.8 and older.
- Fixed: a recorded token export with CRLF line endings is no longer reported as raw values (`FND-001`), refused by
  `rollback` and `tokens export`, or left behind by `uninstall`.
- Fixed: `init` without a Lock accepts an intact Runtime directory with CRLF line endings.

### Git

- Fixed: `uxui verify` and the release build no longer start clean filters or hooks that a git config names, in the
  repository or its submodules. With Git LFS or another clean filter, an unchanged file whose timestamp differs from the
  git index may be listed as changed; a changed file is never left out. A filter name that is not UTF-8, or that contains
  `=` with git older than 2.31, stops the call with `NO_GIT`.

### Install

- Fixed: the hash-locked install in the upgrade guide works with Python 3.14 and 3.15. The locked PyYAML 6.0.2 had no
  wheel for them and stopped it; it is now 6.0.5.

- **Upgrade:** Install the matching CLI, preview the consumer update, then run `uxui verify --scope full`. The rules and
  tokens are those of 4.0.0-alpha.8. Existing projects keep their current pin until explicitly updated.

## 4.0.0-alpha.8 — Wider verify coverage, recovery without a Lock and a hash-locked release

These fixes can raise new Issues or change a `PASS` to `PARTIAL` or `NO_NEW_ISSUES` in a repo that passes today: preview
with `uxui verify --scope full` before updating CI.

### Verify: what is read

- Fixed: files changed inside checked-out git submodules are checked, untracked ones too. Submodule changes that cannot
  be read, files a sparse checkout left out, and import aliases that may name a story are a `SCOPE_EXCLUDED` gap.
- Changed: `--scope changed` stops with `BASE_NOT_FOUND` when a shallow clone has no common ancestor with its upstream.
  Fetch more history or pass `--base`.
- Fixed: import aliases from `extends` lists, project `references` and package `imports` are followed.
- Fixed: attributes after an arrow function in Svelte, Astro and MDX tags are read; `class=` inside another attribute's
  value is not. Vue and Alpine class bindings, and classes in `createElement`, `cloneElement`, `.attrs()`, `className =`
  and `classList`, are read, or reported when dynamic. `cva` and `tv` configs are read by value.
- Fixed: CSS that cannot be parsed in `<style>`, `style` or a static CSS-in-JS template is `PARSE_ERROR_RECOVERED`.
- Fixed: Tailwind `theme()`, `--theme()`, `--spacing()`, `utility-(--x)` and `--spacing-*` resolve or are unresolved, and
  more default utilities are known. `@theme` resets such as `--color-*: initial` are no parse error.
- Fixed: files that start with a UTF-8 byte order mark are read correctly; unitless React numbers are no raw lengths.
- Fixed: `@charset`, `@namespace`, `@view-transition`, `@counter-style`, `@position-try` and `@page` margin boxes are
  supported; any other unsupported at-rule is named.

### Verify: colors and contrast

- Fixed: text over a `background-image` is not evaluated instead of passing. A rule is checked only in the themes its
  selector applies in, and disabled components are skipped as in WCAG 1.4.3.
- Fixed: `token-contrast` is `NOT_RUN` when a token source is only partly read, for example because of a remote `@import`.
- Fixed: token values in named colors, `hwb()`, `lab()`, `lch()`, `oklab()`, `color()` and `color-mix(in srgb)`, and bare HSL
  channels in `hsl(var(--x) / a)`, are computed; colors outside sRGB in these forms are not evaluated.
- Fixed: color names inside `drop-shadow()` and gradients are raw colors in every property. A relative color that only
  changes the alpha of a token is a token use.
- Changed: 12 status text pairs join the contrast contract (103 pairs), also evaluated for Token bridges
  ([ADR 0001](https://github.com/DKHoa2509/uxui-engineering-public/blob/v4.0.0-alpha.8/docs/adr/0001-status-text-on-page-and-rows.md)).

### Verify: runs and exceptions

- Changed: an exception's owner and reviewer whose names differ only in case, spacing or Unicode form are one person.
  Expiry uses the UTC date on every machine.
- Fixed: a run that times out or is interrupted ends its worker processes. `staged` runs read git objects in batches, and
  long call chains no longer take quadratic time.
- Fixed: git calls no longer start the file monitor program (`core.fsmonitor`) a repository names.
- Fixed: `--redact-paths` covers the git root, the temporary directory and paths with spaces.
- Changed: CMP-003, CMP-004, FND-003 and FRM-001 name their WCAG criteria and join the mandatory floor.

### Install, recovery and CLI

- Fixed: `repair` and `uninstall` finish an interrupted transaction that left no Lock. A damaged journal is no longer a
  dead end, and user content held only in a preimage is saved.
- Fixed: a Managed block whose markers were removed is replaced or removed in place when its text is unchanged; edited
  text is kept, with a warning.
- Added: `WRITE_FAILED` (exit 4) names the path when a file cannot be written.
- Fixed: stack detection skips virtual environments, vendored dependencies, build output and files git ignores; a project
  without `src` gets its real UI directories.
- Changed: unknown Rule IDs and profiles, a missing `--project` and an invalid update catalog exit 2, and usage errors
  honor `--json`. `status` and `doctor` name unreadable files and continue. CLI output is always UTF-8.
- Fixed: Task hints no longer read English "in an" as print or Vietnamese "ai" (who) as AI. Rules the profile filter
  leaves out are reported.

### Tokens

- Changed: the Tailwind v4 export names motion tokens `--transition-duration-*`, so `duration-fast` works. Export again
  with `uxui tokens export --apply` and rename direct uses of `var(--duration-*)`.
- Changed: preset `clarity` has stronger dark secondary text than muted text again, and a slightly darker danger red that
  meets 4.5:1 on active rows.
- Fixed: in forced colors, buttons and fields keep a visible border even when an app class removes it. Reduced motion also
  removes delays and repeats, and covers `::backdrop`.

### Release and docs

- Added: runtime, CI and browser dependencies are locked by hash and the wheel carries its runtime list. Release files get
  a GitHub build provenance attestation. The SBOM lists every locked runtime package with hashes and licenses.
- Changed: the consumer CI template installs only hash-locked dependencies and needs this release or newer.
- Added: guides for [upgrading](https://github.com/DKHoa2509/uxui-engineering-public/blob/v4.0.0-alpha.8/docs/upgrade.md), the [Token bridge](governance/token-bridge.md) and
  [exceptions](governance/exceptions.md), and a [security policy](https://github.com/DKHoa2509/uxui-engineering-public/blob/v4.0.0-alpha.8/SECURITY.md).

- **Upgrade:** Install the matching CLI, preview the consumer update, then run `uxui verify --scope full` and review new
  Issues before changing CI. Give shallow CI clones enough history for `--scope changed`. The first run rebuilds the verify
  cache. Existing projects keep their current pin until explicitly updated.

## 4.0.0-alpha.7 — Data safety, commit hook coverage and fewer false passes

These fixes can raise new Issues in a repo that passes today: preview with `uxui verify --scope full` before updating CI.

### Data safety

- Fixed: commits, recovery and `repair` write project files atomically; a process killed mid-write no longer truncates
  a file or loses user text. Recovery and `repair` keep the preimage of every file they do not restore under
  `.uxui/transactions/kept-<txId>/` and name it in `preimagesKept`.
- Fixed: files in `vendor/rulebook/` that are not part of the Framework are never lost silently. `init`, `install`,
  `update`, `rollback` and `uninstall` stop with `UNMANAGED_COLLISION` and list them; recovery and `repair` move them
  aside and report `runtimeFilesKept`.
- Changed: `init` needs a UI file or a UI framework to treat a repo as a UI project; `.js`, `.mjs`, `.cjs` and `.ts`
  files alone give `no-ui`, with the reason. Pass `--profile` when that is wrong.

### Verify

- Fixed: `verify --scope staged` in a commit hook checks the index git builds for `git commit -a` and
  `git commit <file>`; these commits passed unchecked before.
- Fixed: symlinks that git ignores (pnpm `node_modules`, `.bin`) no longer stop verify with `SYMLINK_FORBIDDEN`. An
  untracked symlink no longer blocks a `staged` run.
- Fixed: CSS nesting is read, including nested at-rules and declarations after a nested rule.
- Fixed: custom property names keep their case. Baseline entries for names with capitals must be recorded again.
- Fixed: per-use contrast handles transparent and reset backgrounds and `!important`; system colors, and inherited text
  colors on a painted background, are reported as not evaluated.
- Fixed: Consumer token values follow `!important` and `@layer`; an undecidable layer order is unresolved, never
  guessed. Token bridge selectors match regardless of quotes and white space.
- Fixed: remote URLs in quoted `url()`, `src()`, `image()` and `image-set()` are reported.
- Fixed: literals at the operands of `||`, `??` and `&&` in JS/TS, SCSS/Less/Sass maps, multi-line values and one-line
  rules, and CSS-in-JS templates with type arguments (`` styled.div<Props>`…` ``) are checked.
- Changed: raw lengths cover every CSS length unit (AD-11), such as `vw` and `ch`; `100vh` and `100dvh` are structural by
  default. The two reference consumers replace `vw`, `vh` and `ch` lengths with token steps per breakpoint; above 1440px the
  marketing hero is lower than before.
- Fixed: one unusual source file no longer stops the whole run. CSS brackets, or class and style code, nested more than
  100 levels deep, a file name that is not UTF-8, and a non-UTF-8 file only the raw-literal sweep reads are reported as
  `SOURCE_FILE_REFUSED` by name, and the other files keep their results. The error for any other source file that is not
  UTF-8 names the file.
- Fixed: long `+`, ternary and logical chains in class names and style values are read in full, in linear time.
- Fixed: a token source nested too deep leaves its tokens unresolved, with the file and reason. Out-of-range `oklch()`
  lightness and chroma are clamped; non-finite channels are no color.

### MCP, status and release

- Changed: MCP `--project` is the boundary for every tool, resource and prompt, including the repository root found from
  a path. A subdirectory without its own configuration is refused with `PATH_BOUNDARY_DENIED`: set `--project` to the
  repository root. A relative `projectPath` starts at `--project`.
- Fixed: MCP `prompts/get` returns an error instead of an empty prompt when the project is refused.
- Fixed: `status`, `context`, `doctor` and MCP do not read a config, Lock, Token bridge, installed Runtime or package
  manifest whose real location is outside the project. Symlinks inside the project keep working.
- Fixed: release wheel checks compare the package metadata with `pyproject.toml`, require the exact `.dist-info` file list
  and a complete, correct `RECORD`, and refuse unsafe or duplicate archive members.

### Context

- Changed: the Task hint table covers more everyday UI wording in Vietnamese and English. Unknown hints are still refused.

- **Upgrade:** Install the matching CLI, preview the consumer update, then run `uxui verify --scope full` and review new
  Issues before changing CI. The first run rebuilds the verify cache. Existing projects keep their current pin until
  explicitly updated.

## 4.0.0-alpha.6 — Landing guidance, contrast diagnostics and reliable rollback

- **Contrast belongs to its App scope (A6-T1, A6-T3):** in a repo with several App scopes, a color the contrast Checks
  cannot compute now lowers only the App scope that holds it. Another App scope whose own files pass shows the run's
  status with `inheritedFromRun: true`. New optional verify Envelope field `contrastDiagnostics` (`total`, `truncated`,
  `byCause`, `items`): App scope, Check, file position, cause and themes of everything not evaluated, at most 200 items,
  never the CSS text. CLI and MCP return the same field; status, counters, Reason codes and exit codes keep their meaning.
- **`color-mix(in srgb, …)` of two tokens is computed (A6-T2):** no, one or two percentages, sums below or above 100%
  and translucent tokens, compared with Chromium. Such places may now raise `A11Y-001` or stop causing `PARTIAL`. Other
  color spaces, nesting, `calc()`, fallbacks, gradients and images stay not evaluated. A place that fails in one theme
  and has no value in another is now an Issue instead of only being skipped.
- **`rollback` keeps each token export's visual preset (A6-R1):** an export written with `--preset clarity` came back
  with the default values. The preset is now read off the export's bytes; when it is unknown, or the Backup slot does not
  have it, `rollback` refuses before writing anything. The Lock schema is unchanged.
- **Two `update` runs at once no longer downgrade:** when one committed while the other was reading the Lock, the second
  could replace the newer version without `--allow-downgrade`. It now stops with `STALE_PLAN` or `DOWNGRADE_REFUSED`.
- **Opaque glass fallback for standard app styles (A6-V3):** `runtime.css` makes `[data-ds-glass]` opaque with `!important`
  under `prefers-reduced-transparency: reduce` and `forced-colors: active`, and now also where the browser has no
  backdrop blur. The browser suite gains a neutral landing page with and without `clarity` (157 cases).
- **Landing guidance (A6-V1):** `profiles/landing-content.md` describes the build order (real CTA destinations, opaque
  base, hero and section rhythm, effects last), room for stacked Vietnamese diacritics and a six-item self-check that
  `uxui-design`, `uxui-build`, `uxui-review`, `uxui-audit` and `uxui-banner` use. The review remains manual and leaves the static verdict unchanged.

- **Upgrade:** Install the matching CLI and preview the consumer update. Existing projects keep their current pin until explicitly updated. For exports with a custom preset, continue specifying it when re-exporting.

## 4.0.0-alpha.5 — Clarity visual preset, contrast hardening & roadmap G-01..G-06

- **Visual preset engine & `clarity` preset (#6):** Added build-time Visual Preset compiler (`tokens/presets/clarity/`), `modes.preset` config option, `uxui tokens export --preset`, glass/blur/concentric-radius tokens, and `@media (prefers-reduced-transparency: reduce)` / `forced-colors` fallback for `[data-ds-glass]` in `tokens/runtime.css`. Published companion skill integration policy in `governance/companion-skills.md`.
- **Verifier contrast & CSS hardening (#6):** Extended contrast analysis to resolve `component.*` color aliases, non-default brand/preset modes, `background` shorthand, and `color-mix()` declarations; `css-design-values` now checks raw lengths inside `backdrop-filter`.
- **Cross-route & layout-primitives guidance (#7, G-01..G-03, G-06):** Added advisory rule `ARC-006` (`SHOULD`, `manual`, `web`; 133 rules total) covering shared shell/surface/cross-app parity, updated `uxui-audit`, `uxui-review`, `uxui-design`, and `uxui-build` with the 5-axis Visual Cross-Route Audit / `Visual Cross-Route Consistency: NOT_RUN` and Shared Layout Primitives First gates, and added strictly informational `consistencySignals` to the verify envelope.
- **JSX/TS, exception hygiene & per-scope modes (#7, G-04, G-05):** Statically extracts literal branches inside conditional `className` expressions (`?:`, `&&`, `||`, `??`, `[...].join(' ')`); avoids false `PARSE_ERROR_RECOVERED` on TypeScript 5.0 `export type *` syntax; adds optional `ticket`, `unusedExceptions` (full scope), and `missingTicketExceptions` signals; supports optional `scopes[].modes` (`themes`, `densities`, `brands`, `preset`) for per-scope contrast evaluation.
- **Trust catalog:** Appended the `4.0.0-alpha.5` Runtime digest to `uxui_cli/frameworkdata/trust-catalog.json`. Existing consumer pins remain unchanged until an explicit `uxui update`.

## 4.0.0-alpha.4 — Frontend architecture (candidate)

- Added ARC-001 to ARC-005: web-only, manual SHOULD guidance on ownership, dependency
  direction, public entry points and cycles, component reuse, and design-token propagation.
- `uxui-audit` now requests a scoped evidence map and staged options. English and Vietnamese
  task hints select the new rules. The verifier, release gates and consumer configuration are unchanged.
- No automatic migration, mandatory folder tree or import-graph conformance claim. Existing
  consumer pins continue to select their own rule data until an explicit update.

## [Unreleased] — R2

### License: Apache-2.0

- The repository is distributed under the Apache License, Version 2.0 (`LICENSE`, `NOTICE`), chosen by the owner on
  2026-12-14; `LICENSE-NOTICE.md` records the owner's authorship statement. The wheel (`license = "Apache-2.0"`,
  PEP 639) and the consumer Runtime carry `LICENSE` and `NOTICE`.
- The 11 generated v1.2 illustrations (`images/*.svg`) and `tools/build_illustrations.py` are withheld from this
  release pending provenance confirmation; the rule pages carry a text note in their place.
- The WCAG 2.2 criterion numbers, titles and levels in `testing/wcag-criteria.json` and
  `testing/accessibility-checklist.md` are third-party material under the W3C Document License, not Apache-2.0;
  `NOTICE` carries the W3C attribution and both files point to it.

### Verify reports cache state, per-theme contrast pairs and file code sources (Story 7.6a, FR-22, FR-52, FR-57; AD-21, NFR-1)

- New optional verify Envelope fields, after `svgAssetCount` and before `configPath`:
  - `cache`: `{state, hits, misses}` of the private verify cache in the run (`off`, `cold` = no hit, `warm` = no
    miss, else `partial`); null when the run stopped before its files were analysed.
  - `contrastPairsByTheme`: `[{appScope, theme, contrastPairsEvaluated, contrastPairsNotEvaluated}]`; the sums are
    the existing run counts and each `tokenContrast` entry's counts.
  - `fileReasonCodeSources`: `{code: {files, bySource}}` for every file Reason code: which Source adapter, which
    `raw-literal-sweep` lexer (or its safe reader, the import graph, the file selection) emitted it.
- None of them changes `status`, `reasonCode(s)`, `conformanceGaps` or the exit code; Envelopes without them stay
  valid. The benchmark measures `changed`/`staged` with 20 files on an empty cache (≤ 60 s) and warm (≤ 5 s), and
  prints each run's `cache.state` (NFR-1 amended 2026-12-14).

### `TOKEN_BRIDGE_ACTIVE` count equals `bridgedTokenUsageCount` (Story 7.1a follow-up, FR-51; AD-5, AD-14)

- The run's `TOKEN_BRIDGE_ACTIVE` `count` is now `bridgedTokenUsageCount`, at least 1 once for the run, as AD-14 and
  Story 7.1a state (was: one more for each selected App scope using the bridge without a checked use; copy of the target repo:
  36,807 vs 36,794). The gap is still present whenever a selected App scope uses the bridge, and each App scope's
  own result still carries it: no status or exit code changes.

### Verify reports `svgAssetCount` (Story 6.2 follow-up, FR-21; AD-9, PRD §3)

- New verify Envelope field `svgAssetCount` (after `tsFilesPrefiltered`, before `configPath`): standalone `.svg` files
  of the whole project, listed like File UI, whatever the scope keys say, in every scope (`vendor/rulebook/` left out
  only with a trusted Lock). They stay assets: not File UI, not swept, outside what `PASS` says; null when the run
  stopped before its files were selected. No change to status or exit code.

### Faster `verify --scope changed` / `staged` on large repos (perf, NFR-1)

- Same Envelope, byte for byte (but `runId`, `timestamp`); `changed`/`staged` are still never `PASS`.
- The private verify cache (Story 6.10a) also keeps each JS/TS file's import specifiers (by content hash, stat
  signature or index blob id), the resolved import graph, a «valid» verdict for the exact Baseline bytes and the
  index blobs a staged run reads. Every entry is integrity-checked (SHA-256 seal, git object id) and keyed by CLI
  version, parser versions and project root; anything else is a miss.
- A cold run parses unknown JS/TS files in `verify.workers` processes; placement, glob matching and path
  normalization are memoized within a run.

### `--scope staged` selects the same File UI as `--scope changed` (FR-22; AD-13, PRD §3)

- A staged run now reads a relative `tsconfig`/`jsconfig` `extends` target from the index too, so a Framework
  test/story file reached through an alias declared there (`tsconfig.base.json`) is File UI and checked, as in a
  `changed` or `full` run (was: left out of a staged run only).

### The Baseline follows `paths.root` (Story 7.4 follow-up, FR-52; AD-7, AD-8)

- `uxui baseline` writes the Baseline at `paths.baseline`, by default `<paths.root>/governance/uxui-baseline.json`
  (was: only `governance/uxui-baseline.json`, so `paths.root: "docs/uxui"` stopped it with `PATH_BOUNDARY_DENIED`).
- The file name stays `uxui-baseline.json`; the path must be relative, inside the project root, without a symlink
  component and outside `.uxui/`, `vendor/rulebook/` and the Host Skill directories, else `PATH_BOUNDARY_DENIED`
  (exit 2, 0 bytes).
- The Framework zone admits the Baseline by that name in any other directory, so the Journal and recovery accept it
  and still refuse every other repo path; recovery proves it by the Ownership manifest hash.
- When `paths` changes, `baseline` moves its entry: the old file is deleted when its bytes still equal the recorded
  hash, else kept. New Envelope field `baselineMoves` (`from`, `to`, `action`: `deleted`, `kept-modified`,
  `missing`).

### `init` seeds only generated roots that exist

- A fresh config lists in `generatedRoots` only the roots of `config.SEEDED_GENERATED_ROOTS` (`vendor`) that are
  directories of the repo when `init` runs (was always `vendor`): a config drafted for a repo without `vendor/` no
  longer stops verify with `MISSING_PATH`. A declared root that does not exist is still `MISSING_PATH`.
- `detectedStack` adds `suggestedGeneratedRoots`.

### Block every shortcut to PASS (Story 7.5b, FR-51, FR-52, FR-57, FR-25; AD-5, AD-9, AD-10, AD-14)

- Tests only; no change to `verify`. Every consumer verify Envelope the suite builds in process is checked against
  the meaning of `PASS` (`tests/pass_invariant.py`, applied by `tests/conftest.py`): a `PASS` has no gap, no Token
  bridge in use, no Issue, no part not checked, scope `full`, every App scope `PASS` or `N/A`; an App scope is never
  `PASS` in a run that is not.
- Matrices read their flag list from the argument parser and their key lists from the `config` and Token bridge
  JSON Schemas (a flag or key added later fails until the table has a value): with each of the seven gaps in every
  App scope, and from a clean `PASS` repo with an Issue or an unsupported file, no flag, key value, `--config`
  elsewhere or Token bridge value gives `PASS`. An approved Token bridge mapping every role is `NO_NEW_ISSUES` /
  `TOKEN_BRIDGE_ACTIVE`; the only way to `PASS` is the Framework's `--ds-*` tokens.

### Filter verify through the Baseline (Story 7.5a, FR-52; AD-5, AD-10, AD-12, AD-13)

- `verify` filters its Issues through the Baseline last (raw Issues -> live exceptions -> Baseline): an Issue is
  filtered only when an entry has both its `file` and its fingerprint (no line: inserting lines changes nothing).
  `baselinedIssueCount` counts them; `contrastIssueCount` still counts the contrast Issues, filtered or not.
- Gap `BASELINE_NOT_EMPTY` (no `detail`) with `count` = entries the engine assigns to the selected App scopes plus the
  shared entries (files no App scope checks), whatever the Scope file: a run that filters an Issue is never `PASS`
  (best `NO_NEW_ISSUES`; `--release` exit 1). An App scope with no entry is not affected.
- `verify` recomputes every entry's fingerprint from its stored inputs: an entry whose `file` or hash was edited is
  `BASELINE_INVALID` (exit 2), `baselineErrors` naming `/entries/<i>/fingerprint`.
- `uxui baseline --apply` on an existing Baseline only shrinks it (entries whose Issue is gone are removed; a new
  Issue is never added); `--rewrite` records every current Issue again. The plan adds `rewrite`,
  `baselineEntries.added`/`removed` and `baselineChanges` (first 50 entries per side). The command reads every current
  Issue through a verify run that does not filter (`run_verify(baseline_filter=False)`, not exposed by `verify`).

### Record a Baseline (Story 7.4, FR-52; AD-6, AD-8, AD-10, AD-12, AD-22)

- New write command `uxui baseline [--dry-run|--apply]`: one `verify --scope full` run (raw Issues, then live
  exceptions) is rendered into `governance/uxui-baseline.json` (`schemaVersion` 1; per entry `ruleId`, `checkId`,
  `file`, `snippet`, `occurrence`, `formula` `uxuiFingerprint/v1`, `fingerprint`; spine JSON, no run time). Issues
  without a file (`EXCEPTION_EXPIRED`, the strict-tier Issue) never enter it. The plan lists the entry count in total,
  per App scope and `shared` (files no App scope checks). The file is a Managed file of source `baseline` (Journal
  kind `baseline`); an edited Baseline stops the command (`MODIFIED_MANAGED_FILE`, exit 4). It is written at
  `paths.baseline` (default `<paths.root>/governance/uxui-baseline.json`, AD-8); see the follow-up below.
- `verify` reads `paths.baseline` when it exists and stops on a file failing its schema: new Reason code
  `BASELINE_INVALID` (`run`, `ERROR`, exit 2), Envelope `baselineErrors`. Story 7.5a filters through it.

### Export Framework tokens to Tailwind and TypeScript (Story 6.8, FR-23; AD-6, AD-8, AD-14, AD-15)

- New write command `uxui tokens export --format tailwind-v3|tailwind-v4|ts --out <dir> [--dry-run|--apply]`:
  a Tailwind v3 preset (`tailwind-preset.cjs`, values `var(--ds-semantic-…)`), a Tailwind v4 `@theme inline` block
  (`tailwind-theme.css`) or a typed TS module (`tokens.ts`), each covering every semantic token of the pinned Runtime.
  It runs through the AD-6 write pipeline (Journal kind `tokens-export`); the files are Managed files of source
  `tokens-export`, and the Lock records `tokensExports` (`{format, path}`, optional field of Lock `schemaVersion` 2).
  `--format` left out re-exports every recorded format. A hand-edited export stops it (`MODIFIED_MANAGED_FILE`, exit 4).
- `PATH_BOUNDARY_DENIED` is now a CLI contract: `--out` outside the project root, in `vendor/rulebook/` or in `.uxui/`
  stops the command with `ERROR`, exit 2 (was exit 5 from the base error in alpha.1, MCP only). MCP keeps the
  `isError` result; its `exitCode` field now reads 2.
- `tokens.is_framework_token_file(path, bytes, runtime)` is true only for a token file of the trusted Runtime or an
  export the trusted Lock records whose bytes equal the export rebuilt from the pinned Runtime; the Ownership manifest
  alone never proves it (Story 6.9b uses it). The Framework zone admits the three export file names in any directory.
- Sample outputs in `consumers/token-exports/` are generated by `tools/build_tokens.py` and drift-checked (AD-15).
- Follow-up: `init` run again and `rollback` keep the Lock's `tokensExports` (`update` already did). `rollback` keeps,
  per format, the Backup slot Lock's path (else the current one) and re-renders those exports from the slot's Runtime;
  a hand-edited export stops it (`MODIFIED_MANAGED_FILE`, exit 4). Recovery and `repair` delete or put back a file the
  Framework zone admits by its export file name only when its bytes equal an export rebuilt from a trusted Runtime;
  a forged Journal plus a forged Ownership manifest entry no longer removes a user's own `src/tokens.ts`.

### Tailwind configuration read statically (Story 6.7, FR-23; AD-2, AD-9, AD-11; TR-05)

- verify reads the repo's Tailwind config without running it (tree-sitter; `.ts` → `typescript`, else `tsx`):
  `tailwind.config.*` from each App scope's `sourceRoots` up to the root, `config` paths in `postcss.config.*`
  (`tailwindcss({ config })`, `require('tailwindcss')(…)`, `plugins: { tailwindcss: { config } }`), CSS `@config`,
  and v4 `@theme` / `@import "tailwindcss" prefix(tw)`. Presets resolve by relative path or workspace `name`
  (`pnpm-workspace.yaml`, `package.json#workspaces`); `tailwindcss/colors` is the shipped palette. Every candidate is
  read; `adapterOptions.tailwind.configPath` (root, and new `scopes[].adapterOptions.tailwind.configPath`) only adds
  one; outside the project root it is `CONFIG_INVALID` (exit 2).
- Themes: Tailwind defaults of the major (static data, source versions recorded; raw values) overlaid with the config
  (presets, `theme`, `theme.extend`, `prefix`); `hsl(var(--x) / <alpha-value>)` reads as `var(--x)`. Classes are
  resolved under every candidate: `p-4`, `bg-red-500`, `text-sm` and literal theme entries (`brand: '#ff0000'`) are
  `FND-001` at each place of use; `bg-primary` → `var(--primary)`.
- A config value that is not static (call, spread, identifier, template with substitution, unknown import, dynamic
  `config` path) is listed in the new Envelope field `tailwindUnresolved` (`{appScope, file, keyPath, reason}`); a
  file using a class of that theme section has the Check `NOT_RUN` with the new `check` code
  `TAILWIND_CONFIG_UNRESOLVED` (run at most `PARTIAL`). Plugins are only listed. New field `tailwindConfigPaths`.
- HTML `class` classes are resolved like `className` (`css-design-values` now reads HTML class tokens). `@config` is
  an accepted at-rule. Tests of Stories 6.3/6.4/6.6 updated: `p-4` now gives `FND-001` (`padding: 1rem`).
- Reference consumer `marketing`: the unused class `text-link` renamed `collection-link` (it is a Tailwind color
  utility name no theme defines).

### Modern CSS at-rules and media query widths (Story 6.6, FR-23; AD-10, AD-11, AD-25; CT-10, TR-05)

- The CSS adapter reads `@import` with a local target (path or package, `@import "tailwindcss"`), `@tailwind`,
  `@theme` (each variable a `custom_property` fact; a literal theme value is raw, `FND-001`; `--color-*: initial`
  is read, not a parse error), `@utility`, `@property`, `@scope` and `@apply` (each class a `class_token` fact
  resolved like a `className` class; an unresolved one is `TAILWIND_CLASS_UNRESOLVED`). A remote/`data:` `@import`
  and every other at-rule (`@custom-variant`, `@plugin`, `@font-feature-values` ...) keep the alpha.1 Issue.
- Media query widths (`@media`, `@import ... (…)`): `rem`/`em` converted to px at the 16px initial font size
  (Media Queries 4), absolute units by CSS Values 4, then compared with `primitive.breakpoint.*`; a width matching
  no token is `FND-001` («Media query width is not a breakpoint token») at the value's line and column. The range
  form (`width < 48rem`, `40rem <= width < 64rem`) is read like `min-`/`max-`. A width the adapter cannot read
  (`calc()`, `vw`, custom media `(--narrow)`) and a Tailwind theme function in a value (`theme()`, `--spacing()`,
  `--value()` ...) are counted in `unanalyzedClassExpressions` (file `PARTIAL`, `CLASS_EXPRESSION_UNANALYZED`).
- Facts schema 4: `at_rule.preludeTokens`. The CSS adapter emits `class_token` facts (`checksRun` unchanged).
- Reference consumers: `@media (max-width: 47.99rem)` → `@media (width < 48rem)` (same layout at every measured
  width). Negative regression suite: two `V-04` cases (unclosed bracket still rejected, off-token media width), 54.
- The local `@import url("theme.css")` of the Story 6.1 CSS sample no longer gives an Issue.

### Static accessibility on JSX elements (Story 6.5, FR-22; AD-5, AD-10, AD-11)

- New Checks `img-alt` and `click-non-interactive` (both `A11Y-005`, fact kind `element`, on HTML and JSX/TSX facts,
  decision in `verify/a11y_elements.py`): `<img>` without `alt` (`alt=""` is fine); `onClick` on an element that is
  not a native control (`button`, `select`, `textarea`, `option`, `summary`, `input` not hidden, `a`/`area` with
  `href`, `audio`/`video` with `controls`) unless it has an interactive `role`, `tabIndex` >= 0 and a key handler.
- Components (`<Image />`, `<motion.div>`) and custom elements (`<my-el>`) are not decided. Elements with a spread
  prop are not decided and the spread is counted (`CLASS_EXPRESSION_UNANALYZED`, file `PARTIAL`); a `role`,
  `tabIndex` or `input` `type` expression that keeps the click Check from deciding is counted the same way
  (`unanalyzedClassExpressions`), so no undecided element passes silently. An `alt={expr}` counts as an `alt`.
- HTML: `Missing image alt` moves from `html-document` to `img-alt` (message unchanged; `checkId`, so the AD-12
  fingerprint, and the Issue order within a file change). A `<div onclick>` in HTML now also gets the click Issue.
  `checksRun` lists the two new Checks wherever HTML or JSX files are checked.

### Tailwind classes in class-merge calls are resolved (Story 6.4, FR-22; AD-9, AD-10, AD-11)

- The JSX/TSX adapter reads the classes of class-merge calls: `cn`, `cva`, `clsx`, `twMerge` (defaults in `config`)
  plus the names `adapterOptions.jsx.classMergeFunctions` adds; the config can only add (`[]` keeps the defaults), a
  bad value is `CONFIG_INVALID`. Strings, `cond && '…'`, ternary branches, static object keys and the `cva` variants
  config are read; any other argument (`base`, `getVariant()`, `...rest`) counts in `unanalyzedClassExpressions`.
- Each class is resolved: variants (`hover:`, `md:`), `!`, `-`, opacity (`/50` -> `alpha` 0.5, also for an
  unresolved theme color), arbitrary values (`bg-[#123456]` -> `background-color: #123456`, `text-[11px]` ->
  `font-size: 11px`) and properties (`[color:#f00]`). `css-design-values` checks the resolved declarations:
  `bg-[#123456]`, `text-[11px]`, `rounded-[18px]` give `FND-001`. Classes with no color or size
  (`grid-cols-[1fr_2fr]`, `content-['']`) give nothing.
- Owner decisions: a Tailwind default-palette class (`bg-red-500`, data of tailwindcss 3.4.19 and 4.3.3) is a raw
  value (`FND-001`). A color or length utility whose value comes from the theme (`bg-primary`, `p-4`, `text-sm`) is
  not guessed: the Check is `NOT_RUN` for that file with the new `check` code `TAILWIND_CLASS_UNRESOLVED`, listed in
  the new last Envelope field `unresolvedTailwindClasses`; the run is at most `PARTIAL`. Story 6.7 reads the theme.
- `.ts`/`.mts`/`.cts` files (not File UI) are read for class strings where the App scope enables `jsx`
  (`cva()` in `button.variants.ts` gives its Issue); new last Envelope field `tsFilesScanned` counts them.
- Facts schema 3: `class_token.variants`, `elementId` null outside a JSX element (a class-merge call inside an
  attribute shares its element's `elementId`), diagnostic `unresolved-class`. Golden facts regenerated.

### Test and story files imported by product code are File UI (Stories 6.2/6.3 follow-up, FR-22; AD-9, AD-11)

- The engine builds the static import graph of the project's JS/TS files (`import`, `export … from`, `import()` and
  `require()` with a static string; relative paths, folder `index`, `.js` naming a `.ts`, `tsconfig.json` /
  `jsconfig.json` `paths` and `baseUrl` with relative `extends`). A file matching the Framework test/story globs
  (`*.test.*`, `*.spec.*`, `*.stories.*`, `__tests__/`) is File UI and checked when a file outside the globs imports
  it, directly or through other glob files (a barrel `__tests__/index.ts`); `Page.stories.tsx` with a raw color
  imported from `App.tsx` now gives `FAIL`.
- Behavior change: a test/story file no product file imports is no longer read inside a checked App scope (R1 read
  it); it is counted in `excludedFileCount` (root and its `appScopes` entry) and is not a gap (PRD §3 File UI).
- When the parser cannot be loaded, the graph is unknown: every test/story file a run could read is listed in
  `notRunFiles` (`NOT_RUN` / `ADAPTER_DEPENDENCY_MISSING`) and the run is `PARTIAL` at best, never `PASS`.

### Source adapter per file; unsupported files no longer stop the run (Story 6.2, FR-21; AD-5, AD-9, AD-10)

- Behavior change: one File UI that no Source adapter reads (a `.vue`, `.astro`, `.mdx` ...) no longer makes the whole
  run `NOT_RUN`. It is listed in `unsupportedFiles` (file status `UNSUPPORTED`, `UNSUPPORTED_SOURCE_FILE`), every other
  file is checked, and the run is at most `PARTIAL` (exit 0; `--release` exit 3), with no ratio threshold. The
  internal engine parameter `legacy_unsupported_blocks_run` is removed. A config key under `verify` such as
  `unsupportedRatioMax` is `CONFIG_INVALID`.
- Behavior change: `--scope full` no longer needs both CSS and HTML; a CSS-only project is checked.
  `REQUIRED_ADAPTER_EMPTY` is no longer emitted (the code stays in the enum).
- Each file goes to the Source adapter of its App scope that reads its suffix (`config` defaults:
  `css-html` reads `.css`, `.html`, `.htm`; `jsx` reads `.tsx`, `.jsx`, `.js`, `.mjs`, `.cjs`), case-insensitive. An
  App scope must list `jsx` in `adapters` for its `.tsx`/`.jsx` to be read; without it they are `UNSUPPORTED`
  (`.js`/`.mjs`/`.cjs`, not File UI, are read whatever `adapters` says, as alpha.1 checked `app.js`). `init` seeds
  `jsx` for an App scope with `.tsx`/`.jsx`. `.htm` is read by the HTML adapter (was `UNSUPPORTED`). `.ts` is not
  File UI: no longer `UNSUPPORTED`, not counted.
- Files of a checked-out git submodule are listed (`git ls-files --recurse-submodules`) and checked; a submodule not
  checked out or an untracked nested repository is one `SCOPE_EXCLUDED` entry per directory with detail `submodule`.
- Envelope: new last field `excludedFileCount` (File UI left out by `excludeGlobs`/`generatedRoots`, plus Framework
  test/story files no App scope reads; null when the run stopped before selecting files), and the same count per
  `appScopes` entry. `config.imported_framework_files` takes a test/story file imported by product code as File UI
  (the engine wires the import graph with the parser).
- Audit regression ledger: `E2E-01` and `E2E-02` closed.

### Verify reads JSX, TSX and JS (Story 6.3, FR-22; AD-2, AD-11)

- New Source adapter `jsx`: `tree-sitter` 0.27.0 and `tree-sitter-typescript` 0.23.2 are pinned required
  dependencies. `.tsx`, `.jsx`, `.js`, `.mjs`, `.cjs` are parsed in-process (grammar `tsx`; `.ts`/`.mts`/`.cts` use
  `typescript`; Story 6.2: `.ts` is not File UI); no code of the Consumer repo is run. Static `className` /
  `class` strings become `class_token` facts; literal `style` values (a bare number is px), `fill`/`stroke`/`color`
  and CSS-in-JS templates without substitution become `declaration` facts, so `FND-001` reports raw values in
  components as in CSS. Facts schema 2 adds the diagnostics `recovered-parse-error` and `unanalyzed-expression`.
- `JS_SYNTAX_NOT_CHECKED` is no longer emitted (the code stays in the enum). A JS/TS file with a syntax error is now
  `PARTIAL` / `PARSE_ERROR_RECOVERED` and makes the run `PARTIAL` (exit 0; `--release` exit 3), where alpha.2 gave
  `PASS` with the warning. A dynamic class or style expression (template with `${}`, `className={cls}`, spread
  props, `style={box}`, `fill={c}`, `iconClassName`, `classNames`) makes the file `PARTIAL` /
  `CLASS_EXPRESSION_UNANALYZED`. A parser that cannot be loaded makes the file `NOT_RUN` /
  `ADAPTER_DEPENDENCY_MISSING`; the CSS and HTML are still checked; the run is never `PASS`.
- Envelope: new fields `partiallyCheckedFiles`, `unanalyzedClassExpressions`, `partialFiles`, `notRunFiles` (last);
  `filesByAdapter` has a `jsx` key; `support` adds `"jsx-tsx": "supported"` and says so in
  `jsx-tsx-vue-css-in-js`. SARIF lists `partialFiles` and `notRunFiles` as notifications.

## [4.0.0-alpha.2] — R1 «An toàn và PASS thật», prepared 2026-12-13, not published

> Not published: no tag, no GitHub release; the `publish` job stays disabled until the owner's license sign-off
> (`AUD-53`, PRD §7.3). The release build is rehearsed by `release.yml` (`workflow_dispatch`) only.

### Summary

R1 covers FR-1…FR-14, FR-16, FR-17, FR-19, FR-20, FR-38, FR-39, FR-58 (PRD §7.1). Every R1 entry of the audit
regression ledger (`tests/audit-regression-ledger.json`, baseline `a1e18fb`) is `closed`; the SM-1 gate
(`tests.ledger.gate`) checks it at this version. Closed entries (`baseline-cli` tests fail on alpha.1, `post-fix-only`
ones are checked on this code only):

- Lifecycle (`init`, `install`, `update`, `rollback`, `uninstall`): `LC-01`, `LC-02` (critical); `LC-03`…`LC-07`,
  `LC-08` (high); `LC-10`, `LC-11`, `LC-14` (medium); `LC-15`, `LC-17`, `LC-18`, `LC-19` (low).
- Verify, MCP and release: `MV-01` (critical); `MV-02`…`MV-06` (high); `MV-08`, `MV-13` (medium); `MV-16`,
  `MV-17`, `MV-18`, `MV-20` (low).
- Tests, packaging and CI: `TP-01` (critical); `TP-02`, `TP-03`, `TP-04` (high); `TP-06`, `TP-08`, `TP-10`,
  `TP-11`, `TP-13` (medium); `TP-15` (low).
- Documentation: `DOC-03`, `DOC-04` (medium).

Behaviour changes from alpha.1 that a Consumer repo can see (details in the entries below):

- `PASS` is narrower: a live exception register entry, a narrow `--scope`, File UI outside `sourceRoots`, a
  `--config` other than the root `design.config.json` or a File UI suffix without a Source adapter give
  `NO_NEW_ISSUES` with a conformance gap (or `UNSUPPORTED` per file), never `PASS`; `platform: no-ui` with File UI
  is `ERROR` / `CONFIG_INVALID`, exit 2 (alpha.1: `N/A`).
- Verify runs only the installed CLI and reads Runtime data only through the Trust catalog: a Runtime whose digest
  is not trusted is `BLOCKED` / `UNTRUSTED_RUNTIME`, exit 4; without a Lock the CLI's own data is used
  (`cli-bundled`) and `vendor/rulebook/`, `packagePath`, `packageManifestSha256` are not read;
  `verify --release` without a Lock is `BLOCKED` / `LOCK_MISSING`.
- `--scope changed` / `staged` go through git (files of untracked directories count; `staged` reads the index);
  new flag `--base`; `projectRoot` is relative to the git root.
- New verify Envelope fields (`conformanceGaps`, `runtimeTrust`, `runtimeVersion`, `filesByAdapter`, `checksRun`,
  `rulesNotStaticallyChecked`, ...), `--format sarif`, `--redact-paths`; the JS syntax Issue is gone;
  `tools/verify.py --mode consumer` exits 2.
- Lifecycle commands no longer overwrite or delete Consumer-owned or Consumer-edited files, refuse a silent
  downgrade on an installed repo, keep backup slots only for committed updates, take Hosts and Channel from the
  config, and check the Runtime against the Trust catalog before installing. The Lock is `schemaVersion` 2
  (pinned by the Runtime digest); an alpha.1 Lock is still read and upgraded by the next write command.
- `uxui mcp serve` survives malformed lines, never answers notifications, answers requests other than
  `initialize` and `ping` sent before `initialize` with `-32600`, validates tool arguments against their
  `inputSchema`, reads the project each call names and pages Rules instead of cutting output at 120 000 characters.
- Release: the wheel and ZIPs are built from the git export of the commit; the workflow checks the version input
  against `VERSION` and the Trust catalog, runs the SM-1 gate, and pins every action to a commit.
- Trust catalog (`uxui_cli/frameworkdata/trust-catalog.json`, append only) lists the `4.0.0-alpha.2` Runtime digest
  next to alpha.1's. The digest is not written here: this file ships in the Runtime, so it would change the digest.

### Changes

- **`PASS` only when every File UI was checked and nothing was self-declared (review C-1, H-3; AD-5):** a live exception
  register entry is `EXCEPTIONS_ACTIVE` even when no Issue matches it. Every File UI suffix of the Framework list
  (`.tsx`, `.jsx`, `.css`, `.html`, `.htm`, `.vue`, `.svelte`, `.astro`, `.mdx`, `.scss`, `.sass`, `.less`, `.pcss`,
  `.postcss`, `.styl`, `.stylus`) is File UI; one without a Source adapter is `UNSUPPORTED` (alpha.1 skipped `.htm`,
  `.astro`, `.mdx`, `.pcss` ... silently). File UI outside every `sourceRoots` (files git lists, or every file without
  git; `vendor/rulebook/` only without a Lock) are `SCOPE_EXCLUDED`; a `--config` other than the root
  `design.config.json` is `EXTERNAL_CONFIG`; so these runs are `NO_NEW_ISSUES` (exit 1 with `--release`), never `PASS`.
  `platform: no-ui` with File UI is `ERROR` / `CONFIG_INVALID`, exit 2 (alpha.1: `N/A`).

- **Consistent Runtime reads during concurrent writes (Story 3.8, FR-10, AD-21):** verify reads the Lock only through
  `frameworkdata.open_runtime` (loaded once with the Runtime bytes, digest checked on those bytes, re-read once; a
  changed Lock is retried once, then `NOT_RUN` / `RUNTIME_CHANGED_DURING_READ`, exit 3). `lockManifestSha256` now
  comes from that same Lock: a run retried after `uxui update` replaced the Lock no longer reports the old Lock's
  value next to the new Runtime. An open Journal (`.uxui/transactions/active.json`, valid or not JSON) stops verify
  (`BLOCKED`) and `context` (`ERROR`) with `INCOMPLETE_TRANSACTION`, exit 4; `status` and `doctor` report it as before.

- **Runtime data only through the Trust catalog (Story 3.3, FR-10, AD-4, AD-20, AD-21):** verify, `context`, `rules`,
  `skills list`, `tokens` and every MCP tool and resource read Runtime data only through `frameworkdata.open_runtime`:
  the Runtime's bytes are read once, the tree is checked against its Artifact manifest with no skip list (an extra
  file or `__pycache__/x.pyc` is `PIN_MISMATCH`), the digest against the Lock's Pin, then graded by the Trust catalog.
  A Runtime whose digest is neither in the catalog nor the CLI's own payload is `BLOCKED` / `UNTRUSTED_RUNTIME`, exit 4
  (so a PR that lowers a Rule and regenerates the manifest and Lock no longer passes), as is a Lock written with
  `--allow-untrusted-runtime`. An open Journal is `INCOMPLETE_TRANSACTION` (exit 4); a Lock that changes during the
  read `RUNTIME_CHANGED_DURING_READ`. Without a Lock the CLI's own data is used (`cli-bundled`): the repo's
  `packagePath`, `packageManifestSha256` and `vendor/rulebook/` are not read (alpha.1 used them, so `rules`, `tokens`,
  Skills and the MCP resources of a repo without a Lock now show the CLI's data). `verify --release` without a Lock
  checks schema, `owner` and `status` first (`ERROR` / `CONFIG_INVALID`, exit 2), then is `BLOCKED` / `LOCK_MISSING`
  (new code, exit 4). Every verify Envelope has `runtimeTrust` (`catalog`, `local-dev`, `cli-bundled`); it is null for
  every `BLOCKED` and `ERROR`, for `NOT_RUN` before the Runtime was read and for `--package` (declared in the Envelope
  schema). `context` no longer reports `pinStatus` `V3_PINNED_OK`. With a Lock the config's `packagePath` and
  `packageManifestSha256` are not compared either, and `rulebookVersion` is not checked (Story 2.12, above).
- **`runtimeVersion` of the Runtime used (Story 3.6 AC 5, AD-5):** `runtimeVersion` is the version of the Runtime the
  run read (`PASS` is conformance to the pinned rulebook), null when `runtimeTrust` is null, and so is
  `rulesNotStaticallyChecked`. A Runtime older than the CLI's own payload adds the warning
  `{code: "RUNTIME_OLDER_THAN_CLI", count: 1}` (status unchanged); one older than `MIN_SUPPORTED_RUNTIME`
  (`4.0.0-alpha.1`) is `BLOCKED` / `RUNTIME_UNSUPPORTED`, exit 4.
- **SARIF and stable Issue fingerprints (Story 3.7, FR-12, AD-5, AD-12):** `uxui verify --format sarif` prints one
  SARIF 2.1.0 document (exit code as `--json`; `--format json` is the Envelope). `runs[0].invocations[0].properties`
  carry the run's `status`, `reasonCode` and `conformanceGaps`, so 0 results is never read as `PASS`; every
  `UNSUPPORTED` file is a tool execution notification with its path and Reason code. Every Issue gains `checkId`,
  `snippet` (from the CSS or HTML Source adapter fact) and `fingerprint` (SHA-256 of Rule ID, Check ID, POSIX NFC path,
  `snippet` and occurrence number; no line number), exported as `partialFingerprints["uxuiFingerprint/v1"]`. HTML
  Issues now have `line`/`column`, and missing ID references are listed in document order (alpha.1: set order).
- **Every verify Envelope describes its run (Story 3.6, FR-12, AD-5; audit MV-20 closed):** added after every
  earlier field: `filesByAdapter` (checked files per Source adapter, `css`/`html`), `checksRun` (kebab-case Check
  IDs: `css-design-values`, `html-document`), `checksDisabled` and `checksNotApplicable` (item shapes in the
  Envelope schema; empty in R1, never because of a Profile), `baselinedIssueCount` and `bridgedTokenUsageCount`
  (0 in R1), and `rulesNotStaticallyChecked` (Rules of the Runtime with no `static` Check; null when the run
  stopped before reading the Runtime; never changes the status: `PASS` says nothing about those Rules). A Runtime
  without `rule-index.json` is `ERROR` `MISSING_RULE_INDEX`. New flag `uxui verify --redact-paths` and MCP argument
  `redactPaths`: every path of the Envelope relative to the project root (`runtimeRoot` and `environment.cwd` null
  when outside it; other absolute paths in messages become `<redacted-path>`); without it the path fields are
  alpha.1's. `runtimeVersion`, `RUNTIME_OLDER_THAN_CLI` and `RUNTIME_UNSUPPORTED` came with Story 3.3 (see above).
- **`--scope changed` / `--scope staged` through git (Story 3.5, FR-11; audit MV-02, TP-02 closed):** `changed` is every
  File UI of the work tree that differs from the base, including files of untracked directories (alpha.1 read
  `git status --porcelain`, which names `?? src/widgets/` instead of its files, so an Issue there was dropped and the
  run was `PASS`). `staged` checks the content in the index, not the disk. Base: `--base <rev>` (new flag and MCP
  argument, fork point with `HEAD`), else the fork point with the upstream (`changed`), else `HEAD`. A narrow run is
  never `PASS`: at best `NO_NEW_ISSUES` with `SCOPE_EXCLUDED` / `partial-scope`; no change is `N/A` /
  `NO_CHANGED_FILES`; missing git `NO_GIT`, git < 2.30 `GIT_VERSION_UNSUPPORTED`, unknown base `BASE_NOT_FOUND`.
  New Envelope fields `base`, `baseRef`, `scopeFileCount`, `changedFiles`, `changedFilesOutsideAppScope`,
  `issuesOutsideScope`; new config key `verify.gitTimeoutSeconds` (default 15).
- **`projectRoot` is relative to the git root (Story 3.5, AD-5):** `apps/web`, `.` at the git root, `null` without
  git (alpha.1 printed the absolute path); every consumer verify Envelope has it.
- **`tools/verify.py --mode consumer` removed (fix after Story 3.4b, AD-5):** the Framework shell printed the alpha.1
  report status, so a repo with a live exception register entry got `PASS` there while `uxui verify` gives
  `NO_NEW_ISSUES` / `EXCEPTIONS_ACTIVE`. No Runtime ships the shell since Story 3.2; its consumer mode now exits 2
  and points to `uxui verify --project <root> --json`, the one path for consumer verify. `--mode package` is
  unchanged.
- **Verify aggregates status and conformance gaps in its engine (Story 3.4b, FR-12, FR-25, AD-5):** `PASS` now
  means every File UI in scope was checked, every applicable Check ran, no Issue and no conformance gap. Intended
  change against alpha.1: a live entry of the exception register (alpha.1 form `file` + `property` + `value`) makes
  a `lite` or `standard` run `NO_NEW_ISSUES` with `reasonCode` `EXCEPTIONS_ACTIVE`, exit 0 (alpha.1: `PASS`); with
  `--release` it stays exit 0 when it is the only gap (Rule `EXC-003`). `strict` is still `FAIL`. Every verify
  Envelope (every status, error Envelopes and `--package` included) adds `conformanceGaps` (`{code, count,
  detail?}` items, empty when there is no gap; `EXCEPTIONS_ACTIVE` counts the exempted places) and the consumer
  Envelope adds `reasonCodes` (every cited code). The verify Envelope schema ships in `uxui_cli/kernel`.
- **Clean uninstall and bounded write targets (Story 2.13, FR-8, AD-6, AD-8, audit `LC-10`, `LC-17`, `LC-18`):**
  `uninstall --apply` also removes the directories the Framework created that are empty once its files are gone
  (Ownership manifest `directories`, the parents of Host Skill projections; for an alpha.1 manifest also above
  `vendor/rulebook`); a directory holding a customer file stays. An Ownership manifest that fails its schema or lists a path
  outside the project (`..`, absolute, drive letter) stops `init`, `update`, `rollback`, `uninstall` and
  `repair` with `MALFORMED_MANIFEST`, exit 4, before anything is written or removed. Envelope adds `directoriesToRemove` and
  `backupSlotsToRemove`, and after apply `directoriesRemoved` and `backupSlotsRemoved`. Backup slots stay by
  default; new flag `uninstall --purge-backups` deletes them. `update`, `rollback`, `uninstall` and `repair` now act
  on `--project` exactly and never search parent directories: a directory without `.uxui/lock.json` is `ERROR`
  `UNINITIALIZED`, exit 2, in dry-run and apply, and nothing is created (alpha.1: `update`/`rollback` exited 2 with
  `INVALID_INPUT`, `uninstall` exited 0 and created `.uxui/`, a subdirectory acted on the installed parent). A Host
  instruction file that is a relative symlink to another instruction file in the repo (`CLAUDE.md -> AGENTS.md`) is
  accepted: the Managed block is written once into the target, the link is kept, and `init`/`update`/`rollback`
  Envelopes list it in `instructionLinks`; any other symlink is still `SYMLINK_FORBIDDEN`, exit 4. An Ownership
  manifest written while that file was a regular file (its block keyed by `CLAUDE.md`) is read as the target's
  block: `update`, `rollback` and `uninstall` no longer stop with exit 5 `INTERNAL_ERROR`.
- **The config is the source of Hosts and Channel (Story 2.12, FR-8, FR-9, AD-9, audit `LC-11`, `LC-14`):**
  once `design.config.json` exists, `init`/`install --agents` and `init`/`update --channel` stop with the new Reason
  code `CONFIG_IS_SOURCE` (`ERROR`, exit 2, nothing written); the Envelope field `configKeys` names the key to edit
  (`agentIntegration.hosts`, `agentIntegration.channel`). The flags only seed a fresh config (defaults `claude,codex,gemini`
  and `preview`, from `uxui_cli/config/defaults.py`). No write command writes the config after `init` creates it:
  `init` reruns and `update` no longer convert it on disk (a schema 1 config stays schema 1 and is read as schema 2 in
  memory; `configDiff` is `""`), and `rollback --apply` keeps the user's config (the Backup slot's copy is only shown
  in `configDiff`), so `ROLLBACK_CONFIG_CONFLICT` is no longer raised (the code stays in the enum). A Host removed from
  `agentIntegration.hosts` loses, at the next `update` or `rollback`, its Skill Projection, its Managed block (the
  instruction file is deleted when nothing else is left) and its Lock `adapters` entry. `agentIntegration.channel` is
  the Channel `update` checks against; it is never copied into the Lock, whose `channel` stays the installed Runtime's.
  Meaning change of three alpha.1 config fields (NFR-5): `rulebookVersion`, `packageManifestSha256` and
  `packagePath` are no longer written or read: version and Pin live in the Lock only. With a Lock, `verify` and
  `context` read `vendor/rulebook/` checked against the Lock's Pin; without one they use the CLI's bundled data and
  ignore the repo's own Runtime directory. `verify` drops the `rulebookVersion` check; `--release` still needs a
  Lock («Production requires installed package pin»). `context` no longer returns `pinStatus` `V3_PINNED_OK` /
  `V3_PIN_MISMATCH`: without a Lock it is `UNINITIALIZED`; `status` shows `installedVersion` null without a Lock.
  The v2 config schema no longer requires `rulebookVersion`. A config that is valid JSON but not an object (array,
  string, number, null) is `CONFIG_INVALID`, exit 2, in every command (alpha.1 crashed with exit 5).
- **`init`/`install` on an installed repo guard the version (Story 2.10a, FR-4, AD-20, audit `LC-04`, `LC-13`):**
  rerunning `init`/`install` applies the same downgrade (`DOWNGRADE_REFUSED`), major (`MAJOR_UPGRADE_REFUSED`) and
  Channel (`CHANNEL_EXCLUDED`) checks as `update`, exit 4, nothing written (alpha.1 silently downgraded). New Reason
  code `CLI_OLDER_THAN_RUNTIME` (exit 4): the CLI install is older than the installed Runtime; checked first. A rerun
  that replaces the Runtime keeps a Backup slot of the old version (Story 2.9 rules); a rerun with the installed
  version and Pin is a no-op (exit 0, 0 bytes, `transaction: null`). `install --version X` must match the Artifact
  manifest's version (`VERSION_MISMATCH`, exit 4; alpha.1 ignored it); `init --version X` without `--artifact` is
  `INVALID_INPUT`, exit 2, unless X is the payload's version. Lock of a payload install: `channel` `dev`, `assetName`
  `uxui-cli-bundled-payload`, `assetSha256` null (alpha.1 copied `manifestSha256`); `commitSha` comes from the
  Artifact manifest or is null (alpha.1 read the CLI checkout's git HEAD). `lock.schema.json` allows null for both.
- **Runtime trust check before installing (Story 2.10b, FR-4, FR-10, FR-39, AD-4):** `init`, `install` and
  `update` refuse a Runtime whose AD-20 digest is neither in the CLI's Trust catalog
  (`uxui_cli/frameworkdata/trust-catalog.json`, append only, outside the payload) nor the CLI's own payload:
  `ERROR` `UNTRUSTED_RUNTIME`, exit 4, nothing written. New flag `--allow-untrusted-runtime` installs it anyway and
  the Lock records `runtimeTrust: "untrusted-allowed"` (dropped by a later trusted update). The release workflow
  fails when the catalog lacks the digest of the version being released (`python tools/trust_catalog.py add`).
- **Backup slots only from committed updates (Story 2.9, FR-6, audit `LC-07`, `LC-15`):** `update` builds the
  Backup slot of the installed version inside `.uxui/transactions/` and moves it into `backups/` only after the
  new Lock is written; a failed or rolled-back `update` adds no slot and removes none (alpha.1 kept a slot before
  committing, so failed updates pushed the good slot out). Slots kept: new config key
  `lifecycle.backupRetention` (integer ≥ 1, default 2), newest first, and never two slots of the same version.
  `rollback --to` takes only a full SemVer: `alpha.1` or `4.0` is `ERROR` `INVALID_SEMVER`, exit 2 (alpha.1 matched
  a suffix of the slot directory name), and the slot is found by the `version` in its `meta.json`, exactly
  (else `BACKUP_NOT_FOUND`, exit 4). `meta.json` gains `schemaVersion: 2` (JSON Schema
  `uxui_cli/lifecycle/backup-slot.schema.json`; the alpha.1 form is still read); a slot whose descriptor fails it
  is refused with `BACKUP_INTEGRITY_FAILED`, exit 4. The Journal adds the optional field `backupSlot`.
- **Verify status and exit code come from Reason codes (Story 3.4a, FR-12, AD-5, audit `MV-15`):** verify no
  longer matches error text (`schema`, `config`, `placeholder`, `pin mismatch`, `manifest`) to pick an exit code.
  Intended changes against alpha.1: `INVALID_SCOPE` and `MISSING_CONFIG` print `status: "ERROR"` (was `FAIL`),
  exit 2 unchanged; config errors print `ERROR` with `CONFIG_INVALID`, exit 2, and `adapters` other than
  `["css-html"]` moves from `FAIL` exit 1 to `ERROR` exit 2 (as do other config checks alpha.1 exited 1 for,
  e.g. «Production requires installed package pin»); a Pin or Artifact manifest mismatch prints `BLOCKED` with
  `PIN_MISMATCH`, exit 4 (was `FAIL`, exit 4); a `--scope full` run where the CSS or HTML adapter selects no file
  is `NOT_RUN` with `REQUIRED_ADAPTER_EMPTY`, exit 3, and empty `sourceRoots` is `NOT_RUN` with
  `NO_SUPPORTED_FILES`, exit 3 (both were `FAIL`, exit 1); the CSS+HTML condition no longer applies to
  `--scope changed`. A file with an unsupported suffix (`.ts` included in R1) still makes the run `NOT_RUN`,
  exit 3, now with `UNSUPPORTED_SOURCE_FILE` and the file listed in the new `unsupportedFiles` field. Other
  errors take their own code (e.g. a symlink in `sourceRoots` is `BLOCKED` `SYMLINK_FORBIDDEN`, exit 4; was exit
  1); a repo or Runtime file that cannot be read is `ERROR` `MISSING_PATH` (absent) or `INVALID_INPUT`, exit 2
  (was `FAIL`, exit 1; e.g. «Missing path: vendor»). `--release` runs only with `--scope full` at the git root (or with no git): a subdirectory of a git repo
  is `ERROR` `INVALID_SCOPE`, exit 2, and `.git` present with git failing is `NOT_RUN` `NO_GIT`, exit 3.
  `--scope staged` is accepted and refused with `INVALID_SCOPE` until Story 3.5 resolves it. New config key
  `verify.timeoutSeconds` (integer ≥ 1, default 90): a run past it is `NOT_RUN` `TIMEOUT`, exit 3. An
  unexpected exception in a check is `ERROR` `INTERNAL_ERROR`, exit 5, with the diagnostic on stderr (the
  traceback with the new common flag `--verbose`). MCP `uxui_verify` marks such `ERROR` results `isError` (exit
  other than 0 or 1, as before) and lists `staged` in its scope enum. The Envelope adds `reasonCode` and `unsupportedFiles` after
  `warnings`.
- **Verify runs only the installed CLI (Story 3.2, FR-10, audit `MV-01`):** `uxui verify` and the MCP tool
  `uxui_verify` run the verify engine of the installed `uxui_cli` in process and read `vendor/rulebook/` as data
  only; a script in the Runtime or the repo is never run or imported. The Runtime payload (consumer ZIP and
  `uxui_cli/_data/runtime`) ships no `.py`/`.pyc`/`.sh`/`.js`/`.mjs`/`.cjs` file and no executable file, so
  `vendor/rulebook/tools/` is gone after `update`. The Consumer CI template runs `uxui verify --json` from the
  checked wheel. `environment.os` in reports is now `<system>-<release>-<machine>` (read without starting
  `uname`/`file`). The MCP server is again documented as strictly read-only.
- **Consumer verify moved into the `uxui_cli/verify` package (Story 3.1, FR-10):** `tools/lint_consumer.py`
  and the consumer mode of `tools/verify.py` are thin shells; `uxui_cli/verifier.py` is gone (import
  `run_verify` from `uxui_cli.verify`).
- **No more JS syntax Issue (Story 3.1, AD-2):** verify no longer starts `node` on files of the Consumer repo,
  so the Issue `JS-SYNTAX` is removed and a machine without Node no longer gets `NOT_RUN` («Node not
  installed; JS syntax check NOT RUN»). `.js`/`.mjs` files are still listed in `checkedFiles`; the Envelope
  cites `{code: "JS_SYNTAX_NOT_CHECKED", count}` in `warnings` (a warning: no status, no exit code).
- **Release workflow rehearsal (Story 1.9b, FR-20):** `.github/workflows/release.yml` ran once in rehearsal mode
  (`workflow_dispatch`, `release_version` = `4.0.0-alpha.1`, the current `VERSION`; no tag, no GitHub release,
  publish job disabled): run `48947356003` on commit `8c21550`, jobs `check-input`, `sm1-gate`, `build` succeeded.
  Run artifact `uxui-release-8c21550980988f28ea52f6ab48a5740d614bd1b7` holds the wheel, the ZIPs, the SBOM,
  `release-manifest.json` and `SHA256SUMS.txt` (wheel `uxui_engineering-4.0.0a1-py3-none-any.whl`,
  SHA-256 `700822f6082c218218475b89c29c50ac0ad24ec08df20aae59a4f661315fb7c3`, identical in both builds).
- **Release wheel from the git export:** `tools/build_release_wheel.py` builds the wheel from the export of the
  commit; `uxui release build --wheel` checks it file by file against the commit and lists it in `SHA256SUMS.txt`.
- **Consumer CI template:** `templates/ci/uxui-verify.yml` downloads the wheel asset with `gh release download`
  and a read-only token, checks its SHA-256 against the value the Consumer pins, then installs it.
- **MCP on the CLI services (Story 4.1b):** the MCP server is the `uxui_cli/mcp` package; each tool calls the
  service function and typed request of its CLI command. `uxui_context` now stops with `[PIN_MISMATCH]` or
  `[API_INCOMPATIBLE]` like `uxui context` (alpha.1 MCP returned the mismatch under `gaps`).
- **MCP survives bad lines (Story 4.2, MV-03, MV-04, MV-18):** a `method` that is not a string, an `id` that is
  null, and any non-object message get `-32600` and the server keeps serving; messages without `id` are never
  answered; lines longer than `uxui mcp serve --max-line-bytes` (default 4 MiB) get `-32600` without being read
  whole. Changed on purpose: requests other than `initialize` and `ping` sent before `initialize` now get `-32600`.
- **MCP validates tool arguments (Story 4.3, FR-13, audit `MV-05`):** every `tools/call` argument is checked with
  `jsonschema` against the tool's published `inputSchema`, which is now built from the request type of the tool's
  service. A wrong type (`{"release": "false"}`), a value outside `enum` (`{"scope": "everything"}`), an unknown
  argument or a missing required one gives a tool result with `isError: true`, Reason code `INVALID_ARGUMENTS`
  (new: `run`, `ERROR`, exit 2) and the JSON Pointer of each bad argument; no service runs and nothing is coerced
  or dropped. Every tool in `tools/list` carries `annotations.readOnlyHint: true`. Changed on purpose: an unknown
  tool name, a `tools/call` without a string `name`, and non-object `params` of `tools/call`, `resources/read` or
  `prompts/get` now get the protocol error `-32602` (alpha.1: an `isError` tool result for an unknown tool,
  `-32603` for non-object `params`).
- **MCP reads the project each call names and pages Rules (Story 4.4, FR-14, audits `MV-08`, `MV-16`, `MV-17`):**
  a relative `projectPath` is resolved against `uxui mcp serve --project`, not the server's working directory.
  Every resource (`uxui://config`, `uxui://rulebook`, `uxui://rule-index`, `uxui://skills`) takes
  `?projectPath=<path>` with the same boundary rules (alpha.1 always read the server's project); another query
  parameter gets `-32602`. Tool text is no longer cut at 120 000 characters (alpha.1 appended `[TRUNCATED]` and
  broke the JSON): `uxui rules` and `uxui_rules` return at most 50 Rules and a `nextCursor` while more remain;
  pass it back as `--cursor` / `cursor` for the next page (`matchedCount` still counts every match). A cursor of
  another query is `INVALID_ARGUMENTS`. Changed on purpose: a `projectPath` outside the boundary
  (`PATH_BOUNDARY_DENIED`), a missing project directory (`MISSING_PATH`) and a bad cursor are now `isError` tool
  results with the Reason code (alpha.1: JSON-RPC error `-32000`). The results of `uxui context`, `uxui rules`,
  `uxui skills list` and of `uxui_context`, `uxui_rules`, `uxui_skills_list`, `uxui_skill_read`, `uxui_tokens` carry
  `runtimeTrust` (`catalog`, `local-dev`, `cli-bundled`) of the Runtime read, so a call after `update` shows the new
  Runtime and its trust without a server restart. While `.uxui/transactions/active.json` exists these five tools
  and `uxui_verify` return an `isError` result with `INCOMPLETE_TRANSACTION` (was JSON-RPC `-32000` for all but
  `uxui_verify`); `uxui_status` and `uxui_doctor` still answer with `incompleteTransaction: true` and the finding.
- **Consumer CI template trust root (audit `TP-13` closed):** the template states that its trust root is the Trust
  catalog inside the SHA-256-checked wheel; its lint rejects a `pip install` of anything but that wheel (`.`, `-e`,
  a path of the repository being verified).
- **One JSON-RPC line never stops `uxui mcp serve` (review H-4, Story 4.2):** a line nested deeper than the JSON
  decoder's stack, an integer over Python's digit limit or `NaN`/`Infinity` is a `-32700` parse error; a string `id`
  holding a lone surrogate (`"\ud800"`) is `-32600` with `id` null; a reply echoing such text is written with
  `\uXXXX` escapes. Before, the server stopped on such a line and answered nothing after it.

## 4.0.0-alpha.1 — 2026-12-09

> Historical text as released. Later audit findings are counterexamples to some of it: «strictly read-only» MCP (`MV-01`), Claude Code «0 manifest warnings» and host statuses (`SA-04`, `SA-05`), the local `112/112` / `52/52` runs (no CI run for alpha.1). See `docs/v4-verification-report.md`.

Agent-native UX/UI Engineering Framework built directly on top of `v3.0.0-rc.1`:

- **Portable `uxui` CLI (`uxui_cli/`):** `init`, `install`, `status`, `doctor`, `context`, `check-update`, `update`, `rollback`, `uninstall`, `verify`, `rules`, `skills list`, `release build`, and optional `mcp serve` with structured JSON output and `SPEC.md §7` exit codes (`0..5`).
- **Safe Transactional Lifecycle (`L-01..L-16`):** Cross-platform per-project locking (`fcntl` POSIX + `msvcrt` Windows), crash-recovery transaction journal, bounded backup retention, secure ZIP validator (SHA-256 pre-check, path traversal/symlink/casefold duplicate/zip-bomb guards), deep `vendor/rulebook/` file-hash tamper verification, managed-block merging preserving CRLF and BMAD/Superpowers files, and `design.config.json` `schemaVersion 1 -> 2` migration.
- **18 Portable Agent Skills & Workflow Contracts:** 9 Alpha + 9 Beta `skills/<name>/SKILL.md` skills conforming to `agentskills.io`, machine-readable `workflows/workflow-contracts.json`, and `tools/validate_skills.py`.
- **5 Generated Host Adapters:** `adapters/claude/` (validated with Claude Code `2.1.334`, 0 manifest warnings), `adapters/codex/`, `adapters/gemini/`, `adapters/antigravity/`, and optional strictly **read-only stdio MCP server** (`adapters/mcp/`, 8 tools, 4 resources, 4 prompts, per-repo or global setup).
- **Cross-Platform CI & Reproducible Releases:** GitHub Actions verified green (6/6 jobs: `ubuntu-latest`, `macos-latest`, `windows-latest` × Python `3.11` & `3.13`), byte-identical double-build release bundles + CycloneDX SBOM, plus full local `112/112` Chromium + `52/52` `V-01..V-20` pass.

## 3.0.0-rc.1 — 2026-12-07

Breaking scope tuple/config/distribution contract; source/consumer/evidence separated. 12 mode tuples, required contrast contract, dynamic overlays, rule metadata/index generator, CSS AST consumer lint, adversarial suite, 55-row WCAG worksheet, new UX patterns and two reference consumers. Candidate only; independent audit, rights, cross-platform/AT/product gates open.

## 2.0.0 — 2026-12-07

Breaking documentation/token API: Core + six profiles + patterns; MUST/SHOULD/MAY; ID mới không trùng; DTCG 2025.10 typed token, alias 3 lớp, light/dark + 3 density, generated CSS, contrast tests; WCAG 2.2 AA và field/lab chính xác; Enterprise/AI UX/security/data ops; source provenance, migration map, verify scripts và demo. Thay 10 hình bằng SVG minh họa cập nhật, thêm AI draft; giữ archive ảnh cũ và Markdown nguyên văn. Không tự triển khai trên repo thật.

Added RSP-005: marketing hero, campaign/category and in-app banner sizing by profile, with responsive text-only demo and browser checks.

Migration: tên token CSS đổi sang `--ds-*`, dùng [migration map](references/migration-map.md) và [token map](tokens/migration.md); không cung cấp alias legacy tự động vì một số nghĩa thay đổi (divider/control). Cần kiểm thử consumer trước adopt.

## 1.2 / 1.1 / 1.0 — 2026-12-05

Lịch sử đầy đủ trong bản gốc trong evidence package. v1.2 bổ sung kinh nghiệm community; v1.1 thêm ảnh; v1.0 tổng hợp design-system playbook và audit website. Claims trong bản lịch sử không được tái xác nhận toàn bộ ở v2.0.
