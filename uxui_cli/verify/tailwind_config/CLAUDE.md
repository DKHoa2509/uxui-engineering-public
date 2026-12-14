# verify/tailwind_config — Tailwind configuration read statically (Story 6.7)

- NEVER run consumer code (AD-2): no `node`, no `import()`. JS/TS configs are parsed with the JSX/TSX adapter's
  tree-sitter grammars (`js_values.JsModule`); a value that is not a literal is `Unread` with a reason, never guessed.
- Candidates per App scope (`scope_setup`): every `tailwind.config.*` from each `sourceRoots` folder up to the root,
  the `config` paths of `postcss.config.*` in those folders, CSS `@config`, and `adapterOptions.tailwind.configPath`
  (root or `scopes[i]`: only adds; outside the root after symlinks: `CONFIG_INVALID`). Every candidate is read.
- Themes (`theme_build`): Tailwind defaults of the major (`adapters.tailwind_defaults`, raw values: FND-001) overlaid
  with the config (presets lowest first, `theme.<key>` replaces, `theme.extend` merges); v4 from CSS `@theme`.
- A class is resolved under every theme of its App scope (`apply`): declarations are the union (a literal under any
  candidate is an Issue); unresolved under all: `TAILWIND_CLASS_UNRESOLVED`; used theme section unread in a
  candidate: `TAILWIND_CONFIG_UNRESOLVED` (Check `NOT_RUN` for the file). Plugins are only listed.
- Imports resolve on listed files only (`modules`): relative, workspace `name` (`config.list_workspaces`, never
  `context`), `tailwindcss/colors` (shipped palette). No `node_modules`.
- Envelope: `tailwindConfigPaths` ({appScope: [paths]}), `tailwindUnresolved` ([{appScope, file, keyPath, reason}]).
- Limits (`run_setup`, `budget`): a candidate is read (`verify.safe_read.read_project_file`, shared with the sweep) only as a regular file inside the root reached without a symlink,
  opened without following a symlink, at most `MAX_CONFIG_BYTES`; else refused -> `tailwindUnresolved`, Check `NOT_RUN`. Each value node is evaluated
  once per module within `MAX_EVALUATION_VISITS` / `MAX_VALUE_SIZE`; `+` results and spread copies within
  `MAX_TOTAL_SIZE` per run, also charged with theme names and key paths (`BudgetExceeded` -> the candidate is one
  unresolved part); keys at most `MAX_KEY_LENGTH` and counted in sizes; listed parts capped (`MAX_UNRESOLVED_PARTS`).
- Tests: `tests/test_verify_tailwind_config*.py`.
