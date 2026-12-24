# verify/sweep — the raw-literal sweep (Story 6.9b)

Story 6.9b (FR-22, FR-23; AD-2, AD-10, AD-11, AD-12, AD-13). The Check `raw-literal-sweep` (`checks/raw_literal_sweep.py`,
Rule `FND-001`, tier `static`) reads raw colours and lengths in every code and style file git lists, so a value cannot
escape by moving to a `.ts` file, out of `sourceRoots`, into a prop the JSX adapter does not read, behind a variable, or
behind a decoy Tailwind config. It is fed by its own lexers (pseudo adapter `raw-literal-sweep`), never by the Source
adapters, and never makes a file File UI. Lists come from `config` (`sweep_defaults.py`).

## Files

| File | Concern |
|---|---|
| `candidates.py` | `sweep_candidates`: every listed path with a sweep suffix (`file_kinds.is_swept`) whatever `sourceRoots`, `inScope`, `excludeGlobs`, `generatedRoots` say; left out: Framework test/story files not reached through the import graph (unknown graph: the run's `NOT_RUN` files), `vendor/rulebook/` under a trusted Lock. Owner = the App scope in scope reading the file, else None (shared). `groups()`: by suffix and by App scope (exception globs); `for_run`: `--app-scope` keeps shared files and its own. |
| `literals.py` | `Literal`, value parsing over tinycss2 tokens: hex colours, colour functions (`token_refs`: the custom properties of a function whose channels are all `var()`, or of a relative colour keeping them: `../token_color.py`), named colours (in CSS text also inside `drop-shadow()` or a gradient, whatever the property), lengths; condition (a) `whole_value`. |
| `hits.py` | `SweepHit`, `matchRule` names (`css`, `d`, `c`, `b`, `a`, first match in that order), CSS declaration/stylesheet/block hits with positions (`@theme` namespace resets read as names, as the CSS adapter does). |
| `string_hits.py` | Hits of one string: (c) CSS property value, (b) Tailwind arbitrary values `[...]`, (a) whole literal. `href`/`id`/`for`/`htmlFor`/`to` values are never colours; prose (`Issue #123`, `chiều rộng 12px`) is no hit. |
| `js_values.py`, `lexer_js.py` | JS/TS (tree-sitter, in process): static values of strings, templates with static substitutions and `+` chains; the operands of `\|\|`, `??`, `&&` are values like ternary branches, those of comparisons are none; style objects, style props, factory calls (`createTheme`, `cva`, `css` ...), tagged templates (`styled.*`, also with type arguments: `adapters.typed_templates`), JSX `<style>`. A bare number at a length key is px, except a style-system spacing key outside a React `style` object. alpha.11: an object of nothing but `width`/`height`/… numbers that no style, animation or styled name takes is a size, not a style (`{ width: 1440, height: 900 }`). A dynamic value at (c)/(d) is `unanalyzed` unless the JSX adapter already counts that place. |
| `lexer_css.py` | `.css`/`.pcss`/`.postcss` through tinycss2 (`@apply` classes as (b)); `.scss`/`.sass`/`.less`/`.styl`/`.stylus` through `preprocessor.py`. |
| `preprocessor_scan.py`, `preprocessor.py` | Audit 2026-12-22 item 10: one linear pass cuts a preprocessor file into statements and value pieces (maps without their keys, values over several lines, one-line rules; comments, strings, interpolations skipped; what does not close is `recovered`), then what each statement gives: declarations, mixin arguments (with a block: colours only), parameter defaults, `@use … with (…)`, `@each`/`@return` map entries. Selectors, `@media`, `@if` hold no value; an interpolated value is `unanalyzed`. |
| `lexer_markup.py` | HTML/Vue/Svelte/Astro/MDX markup: `style` attributes (c), other attributes, bound attributes (`:x`, `v-bind:x`) as JS, `<style>` (d, or by `lang`), inline `<script>` as JS, Astro front matter. `markup_expressions.py`: a `>` inside an unquoted `{…}` of a Svelte/Astro/MDX tag does not end it. |
| `scan.py` | `sweep_file` (dispatch by suffix; `tailwind.config.*`/`postcss.config.*` of any suffix read as TS) → `SweptFile` (facts, `unanalyzed`, `recovered`, `has_jsx`, `not_run`; Story 7.6a: `sources`, file code -> `lexer_of` the suffix or the JSX adapter); `holds_jsx`. |
| `run.py` | `plan_sweep` (main process: reads each target once — staged text from the index, Framework token files skipped by `tokens.is_framework_token_file`, disabled App scopes skipped; a shared file only when every selected App scope disables the Check); Story 6.10a: `summarize` (one file's sweep, in a worker: `SweptSummary`), `merge_issues` (dedupe: no sweep Issue where a specialized Check reported the same file, line and start column of the literal), `merge_partial` (`PARSE_ERROR_RECOVERED`, `CLASS_EXPRESSION_UNANALYZED`); `SweepRun.collect`/`rest` (files no Source adapter read), Envelope `sweptFileCount` (by suffix). |

## Rules

- Never `PASS` by omission: a dynamic value is `CLASS_EXPRESSION_UNANALYZED`, an unparsable file `PARSE_ERROR_RECOVERED`,
  a parser that cannot load `ADAPTER_DEPENDENCY_MISSING`; Issues of shared files carry `appScope: null`.
- Every file is read through `verify.safe_read.read_project_file` (staged: the index blob, same cap
  `SWEEP_MAX_FILE_BYTES`): a symlink, a path outside the root, a non-regular file or one over the cap is never read;
  it is `NOT_RUN` / `SOURCE_FILE_REFUSED` (`notRunFiles`) and no Source adapter reads it either. So is a file whose
  name is not UTF-8, one nested past `source_limits`, and one only the sweep reads whose content is not UTF-8 (a Source
  adapter's file that is not UTF-8 stops the run: `INVALID_INPUT`, exit 2, the file named).
- A chain of operands (`+`, `?:`, `||`) is walked with a loop (`adapters.operands`) and climbed through
  `js_values.Parents`, never `node.parent` once per operand (tree-sitter finds it from the root: quadratic).
- Regexes of the lexers must run in linear time (no group a later `\s*`/`;?` can backtrack over; trailing `;` cut in
  Python; possessive quantifiers). A CSS preprocessor or markup file with a line over `SWEEP_MAX_LINE_CHARS` is
  refused the same way (`scan.long_line_reason`). Test: `tests/test_verify_raw_literal_sweep_redos.py`.
- Token use: a colour function whose channels are all `var()` of approved tokens (`ctx.known` minus `--ds-primitive-*`).
  Story 7.1a (merged): `known` holds the repo tokens the Token bridge maps in the file's App scope (a shared file,
  e.g. a root `tailwind.config.js`: the ones every selected App scope using the bridge maps, `ScanJob.shared_known`;
  none in use: Framework only); a hit at the value of a declaration whose `var()` a specialized Check reported
  (`Unknown token`) is the same place (`run._reported`); custom properties of a `.css` `tokenSources` file of a bridge in use (a shared one: in use in a
  selected App scope) are token definitions, never swept Issues (`ScanJob.definitions`).
- In a narrow run a Scope file only the sweep read is a checked file; in a full run a project with no File UI stays
  `NOT_RUN` / `NO_SUPPORTED_FILES` unless the sweep found an Issue. `platform: no-ui` with JSX in a `.js` file is
  `CONFIG_INVALID`.
- No process is started; no fixture file is run (AD-2). Files ≤ 300 lines; this file ≤ 150 lines.

Tests: `tests/test_verify_raw_literal_sweep_lexer.py` (golden: `tests/fixtures/verify_sweep/golden.json`,
`python -m tests.verify_sweep.golden` rewrites it), `tests/test_verify_raw_literal_sweep_run.py`,
`tests/test_verify_raw_literal_sweep_scopes.py`, `tests/test_verify_raw_literal_sweep_narrow.py`,
`tests/test_verify_sweep_logical_values.py`, `tests/test_verify_sweep_preprocessor.py`,
`tests/test_verify_jsx_styled_type_arguments.py`.
