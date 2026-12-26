# UXUI Engineering Framework v4 (`4.0.0-alpha.13`)

Agent-native, deterministic UX/UI engineering framework upgraded directly from Universal UX/UI Rulebook `v3.0.0-rc.1`. Install once, initialize any repository without overwriting existing files, discover 18 portable skills across coding agents, verify deterministically without an AI model, and optionally connect via a strictly **read-only local MCP server** (per-repo or global).

> **Status:** Public source, alpha pilot candidate. CLI and package version `4.0.0-alpha.13` (see [CHANGELOG.md](CHANGELOG.md)). This is a prerelease, not a production release or a claim of complete roadmap coverage. CI: `.github/workflows/verify.yml` (`ubuntu-latest`, `macos-latest`, `windows-latest` × Python `3.11` & `3.13` on pull requests and `main`).

---

## 1. Installation (One-Time Setup)

Requires **Python 3.11+** (Linux, macOS, or Windows).

```bash
git clone https://github.com/DKHoa2509/uxui-engineering-public.git
cd uxui-engineering-public

# Option A: using uv (recommended, fastest)
uv venv --python 3.13 .venv
uv pip install --python .venv/bin/python -e ".[dev]"

# Option B: standard Python venv + pip
python3 -m venv .venv
.venv/bin/python -m pip install -e ".[dev]"

# Optional: add browser/mutation suite dependencies (Chromium + BeautifulSoup)
.venv/bin/python -m pip install -e ".[browser]"
.venv/bin/python -m playwright install chromium   # the build the pinned playwright needs; or set CHROMIUM_PATH

# Build the Runtime payload (uxui_cli/_data, untracked) before Verify gói, tests or a wheel build
.venv/bin/python tools/build_runtime_payload.py

# Verify installation
.venv/bin/uxui --version
.venv/bin/uxui verify --package --json
```

*(On Windows PowerShell, replace `.venv/bin/uxui` with `.venv\Scripts\uxui.exe`.)*

---

## 2. Initialize & Use on Any Repository

Every write command defaults to **dry-run (zero writes)** until you pass `--apply`.

```bash
UXUI=/path/to/uxui-engineering/.venv/bin/uxui

# 1. Preview initialization (detects stack/profile, zero writes)
$UXUI init --project /path/to/your-repo \
  --agents claude,codex,gemini \
  --profile saas-erp-crm \
  --tier standard \
  --dry-run --json

# 2. Apply initialization explicitly (installs vendor/rulebook, .uxui/lock.json, skills & managed blocks)
$UXUI init --project /path/to/your-repo \
  --agents claude,codex,gemini \
  --profile saas-erp-crm \
  --tier standard \
  --apply --json

# 3. Inspect status, health, context & applicable rules
$UXUI status --project /path/to/your-repo --json
$UXUI doctor --project /path/to/your-repo --json
$UXUI context --project /path/to/your-repo --task enterprise --json
$UXUI rules --project /path/to/your-repo --profile saas-erp-crm --level MUST --json

# Export the pinned tokens for Tailwind v3/v4 or TypeScript (write command: dry-run unless --apply; see tokens/README.md)
$UXUI tokens export --project /path/to/your-repo --format tailwind-v4 --out src/styles --apply --json

# Record today's Issues as the Baseline (write command: dry-run unless --apply); later runs only shrink it,
# --rewrite records every current Issue again. verify then fails only on Issues not in the Baseline (never PASS).
$UXUI baseline --project /path/to/your-repo --apply --json

# 4. Run deterministic verification (offline, zero AI required)
$UXUI verify --project /path/to/your-repo --scope changed --json
$UXUI verify --project /path/to/your-repo --scope full --json
$UXUI verify --project /path/to/your-repo --scope full --release --json
```

### What the result means

`verify` prints one `status` and exits with one code. A CI job or hook needs only the exit code; a report must name the
status, because exit 0 is not always `PASS`.

| `status` | Meaning | Exit | Exit with `--release` |
|---|---|---|---|
| `PASS` | Everything selected was checked and nothing is wrong or waived | 0 | 0 |
| `NO_NEW_ISSUES` | Nothing new, but something keeps it from being `PASS`; `conformanceGaps` lists it: a partial or excluded scope, a disabled Check, a Token bridge, a Baseline, an active exception, an external config | 0 | 1 (0 when active exceptions are the only gap) |
| `N/A` | `--scope changed` or `staged` found no UI change to check | 0 | 0 |
| `PARTIAL` | Some files or Checks could not be checked; `partialFiles`, `notRunFiles` and `unsupportedFiles` name the files | 0 | 3 |
| `FAIL` | Issues found, or an exception has expired | 1 | 1 |
| `ERROR` | Wrong input, such as an invalid config, Token bridge or exception (2), or an internal error (5) | 2 or 5 | 2 or 5 |
| `NOT_RUN` | Nothing could be checked: no supported file, a timeout, git missing | 3 | 3 |
| `BLOCKED` | Refused for safety: changed or untrusted Runtime, pin mismatch, unfinished transaction | 4 | 4 |

The full JSON of a large project is hundreds of KB. `--format summary` prints the same status and exit code, the gaps, the
counts and the first 20 Issues in under 12 KB; its `cut` says how much of each list is left out, and `--part issues --page 2`
(or `partialFiles`, `unsupportedFiles`, ...) reads that list 50 entries at a time. MCP `uxui_verify` returns the summary unless
`part` asks for more. When `--release` refuses, `configPaths` or `releaseBlockers` names the keys of `design.config.json` to change.

**What verify does not read.** Markup it finds and cannot read is `PARTIAL`, never `PASS`: `.vue`, `.svelte`, `.astro` and
`.mdx` files, template files that write HTML (`.php`, `.twig`, `.erb`, `.hbs`, `.cshtml` and the like; one without an HTML tag
outside its code is not counted), HTML in a string tagged `html` or `svg` or under a `template:` key, and Angular bindings such as
`[ngClass]`. It does **not** notice HTML built in other ways: `innerHTML`, `el.style.x = ...`, or a template kept in a constant.
Review those by hand.

`reasonCode` says why. Static checks cover part of the Rules; `rulesNotStaticallyChecked` counts the rest, which still
need a person or a browser test.

### Read-only verify with a config outside the repository

`verify` writes nothing to the checked repository, so you can evaluate the Framework on a repo you have not installed
it into: put a config file anywhere outside the repo and pass it with `--config`. The roots the config declares
(`sourceRoots`, `generatedRoots`, App scope `sourceRoots`) are relative to `--project`. The governance files it names
(`paths.*`: performance budget, support matrix, exception register, Baseline, token bridge, also the alpha.1 `*Ref`
names and the `paths.root` defaults) are relative to the directory of the config file, or absolute; a missing one is
`MISSING_PATH`. (A repo's own `design.config.json` keeps `paths.*` relative to the project; an absolute one there is
`PATH_TRAVERSAL`.) Without a Lock the run uses the Runtime bundled with the CLI (`runtimeTrust: cli-bundled`). The Envelope records
`configPath` and `configSource: "external"`.

Any `--config` other than `<project>/design.config.json` (also a file inside the repo, tracked, untracked or ignored)
adds the conformance gap `EXTERNAL_CONFIG` with the path as `detail`: such a run is never `PASS` (at best
`NO_NEW_ISSUES`, exit 1 with `--release`). When the repo has its own `design.config.json`, only the `--config` file is
used and the Envelope warns `PROJECT_CONFIG_IGNORED`.

A config `init` drafts lists in `generatedRoots` only the generated roots that exist in the repo when it runs
(`vendor` when the repo has a `vendor/` directory), so a draft for a repo without `vendor/` does not stop the run with
`MISSING_PATH`; a declared root that does not exist still does. A review folder outside the repo, with the default
`paths.*` (exception entries' `file` and every root stay paths
of the checked repo):

```text
/tmp/uxui-review/
├── design.config.json            # passed with --config
├── governance/
│   └── exceptions.json           # paths.exceptions (default)
└── testing/
    ├── performance-budget.json   # paths.performanceBudget (default)
    └── support-matrix.json       # paths.supportMatrix (default)
```

```bash
$UXUI verify --project /path/to/your-repo --config /tmp/uxui-review/design.config.json --scope full --json
```

### Pre-commit hook snippet (you add it yourself)

`init` never writes hooks into your repo. To check the staged content before every commit, copy this snippet into
`.git/hooks/pre-commit` (or the hook directory your repo uses, such as `.githooks/pre-commit`) and make it executable.
It needs only `uxui` on `PATH`. A staged raw design value fails verify and blocks the commit; a clean staged change is
`NO_NEW_ISSUES` (`SCOPE_EXCLUDED` `partial-scope`, exit 0) and the commit goes through.

<!-- uxui:pre-commit-hook -->
```sh
#!/bin/sh
# uxui verify on the staged content; a non-zero exit code blocks the commit.
uxui verify --scope staged
```

### Safe Lifecycle Operations (`update`, `rollback`, `uninstall`)

**Installing or updating?** Follow the step-by-step guide `docs/upgrade.md` in the source repository. In short: upgrade
the CLI first (an older CLI does not trust a newer Runtime), check the wheel and the consumer ZIP against the
`SHA256SUMS.txt` of the same release, then update each project from a clean work tree. The ZIP is not the CLI. If
`status` already reports the target version with no managed drift, skip the update: applying it again can rotate the
rollback backups.

**Maintainers: build a release bundle.** Users of a published release skip this block.

```bash
# Build reproducible release artifacts (source, thin consumer <1 MiB, adapters, SBOM, SHA256SUMS).
# --version must equal VERSION in uxui_cli/kernel/version.py (else exit 2, RELEASE_VERSION_MISMATCH):
# bump it there, run every generator of tools/generated-files.json, commit, then build.
# Run it in a git checkout of the Framework: the ZIPs hold the files of `git ls-files` with their bytes at
# HEAD, never the work tree. A dirty work tree stops the build (exit 4, WORKTREE_DIRTY); `--allow-dirty`
# builds HEAD as a dev build (commitSha <sha>+dirty, channel dev). A wheel install cannot build releases
# (exit 3, NOT_A_FRAMEWORK_CHECKOUT).
# The release wheel is built from the git export of HEAD, never from the checkout (needs build==1.2.2,
# setuptools==80.9.0); `--wheel` checks every wheel file against the commit and adds it to SHA256SUMS.txt.
WHEEL="$(python tools/build_release_wheel.py --version 4.0.0-alpha.13 --out dist/wheel-4.0.0-alpha.13)"
$UXUI release build --version 4.0.0-alpha.13 --wheel "$WHEEL" --out dist/v4.0.0-alpha.13 --json
```

**Inspect and preview.** Stop on drift, a checksum error, or an unexpected plan.

```bash
# Inspect current pin; set SHA256 to the expected consumer ZIP hash from the verified release.
$UXUI status --project /path/to/your-repo --json
# Dry-run first. Review managed changes before running the separate --apply command.
$UXUI update --project /path/to/your-repo --to 4.0.0-alpha.13 \
  --artifact /path/to/uxui-engineering-4.0.0-alpha.13-consumer.zip \
  --sha256 "${SHA256:?set the verified consumer ZIP hash}" --dry-run --json
```

**Apply only after review.** Check the new pin and audit context.

```bash
$UXUI update --project /path/to/your-repo --to 4.0.0-alpha.13 \
  --artifact /path/to/uxui-engineering-4.0.0-alpha.13-consumer.zip \
  --sha256 "${SHA256:?set the verified consumer ZIP hash}" --apply --json

$UXUI status --project /path/to/your-repo --json
$UXUI doctor --project /path/to/your-repo --json
$UXUI context --project /path/to/your-repo --task audit --json
```

**Optional recovery or removal.** These are not upgrade steps. Preview only; if a recovery
or uninstall is intended, review its plan separately before applying.

```bash
# Optional recovery only: roll back to a retained prior release (refuses to overwrite newer customer config edits)
$UXUI rollback --project /path/to/your-repo --to "${PRIOR:?set the version installed before the update}" --dry-run --json
# After review, replace --dry-run with --apply for recovery.

# Uninstall cleanly (removes only unchanged managed files/blocks; keeps design.config.json & modified files)
$UXUI uninstall --project /path/to/your-repo --dry-run --json
```

---

## 3. Optional Read-Only MCP Server (Per-Repo or Global)

Core CLI and skills have **zero dependency on MCP** (`D-08`). If you want AI hosts (Claude Code, Codex, Gemini CLI, Antigravity, Cursor) to query rules, context, skills, tokens, and deterministic verification over MCP, connect the built-in strictly **read-only stdio MCP server**. `uxui_verify` runs the verify engine of the installed CLI and reads `vendor/rulebook/` as data only; it never executes a file of the checked repository (audit `MV-01`, closed). It returns a summary; its `part` and `page` arguments read a list of the result page by page, or all of it:

- **Per-repo (Recommended — strictest path boundary):** Put `.mcp.json` (or `.cursor/mcp.json`) inside the target repository with `"--project", "/path/to/your-repo"`.
- **Global (Multi-repo):** Register once in your host's global MCP config with `"--project", "/path/to/your-workspace-root"` (or add `"--allow-external-paths"`). Agents pass `projectPath` per call and each repo still resolves its own pinned `design.config.json` and `vendor/rulebook/`.

See full setup snippets for Claude Code, Codex, Gemini CLI, Antigravity, and Cursor in `adapters/mcp/README.md` and `adapters/mcp/mcp-config.example.json` of the source repository (host adapters are not part of the installed Runtime).

---

## 4. Architecture (5 Layers + Optional MCP Adapter)

**Frontend architecture audit (read-only).** Ask `uxui-audit` to trace a route to its shared UI,
imports and theme sources. For example: “Audit the checkout UI. Which component owns each interaction,
and where would one brand color change propagate?” The [Core rubric](core/frontend-architecture.md)
covers five manual SHOULD rules, evidence, alternatives and staged adoption. It does not prescribe a folder
tree. `uxui context --task "frontend architecture" --json` retrieves the rules, not an import analysis.
An older project pin keeps its previous Rulebook until you explicitly update it.

1. **Canonical Standards, Tokens & Visual Presets:** [RULEBOOK.md](RULEBOOK.md) (145 rules, 392 base tokens, 12 mode tuples, 1,920 contrast checks per preset, 55-criterion WCAG 2.2 worksheet), plus verified visual presets (`clarity`, see [tokens/README.md](tokens/README.md)) and optional companion skill integration ([governance/companion-skills.md](governance/companion-skills.md)).
2. **Portable Agent Skills & Workflows:** 18 canonical `skills/<name>/SKILL.md` skills (9 Alpha + 9 Beta) + [workflows/workflow-contracts.json](workflows/workflow-contracts.json), validated by `tools/validate_skills.py`.
3. **Generated Native Host Adapters:** `adapters/claude/`, `adapters/codex/`, `adapters/gemini/` (byte-identical skill projections; Antigravity has no adapter and reads the `.agents/skills` Projection), plus optional read-only MCP adapter (`adapters/mcp/README.md`). See `adapters/README.md` in the source repository; adapters ship as per-host release packages, not in the consumer Runtime.
4. **CLI, Transactional Lifecycle & Deterministic Verifier:** `uxui_cli/` (`init`, `install`, `status`, `doctor`, `context`, `check-update`, `update`, `rollback`, `uninstall`, `verify`, `rules`, `skills list`, `release build`, `mcp serve`).
5. **Reproducible Release & CI Pipeline:** `.github/workflows/verify.yml`, `.github/workflows/release.yml`, `templates/ci/uxui-verify.yml`.

---

## 5. Documentation & Verification Evidence

- Vietnamese Canonical Rulebook & Agent Entry: [RULEBOOK.md](RULEBOOK.md) · [AGENTS.md](AGENTS.md) · [DESIGN.md](DESIGN.md)
- Framework maintainer documents, kept in the `docs/` folder of the Framework source repository and not shipped in the Runtime (`vendor/rulebook`, ZIP, wheel):
  - Verification Report (which alpha.1 checks are «chưa xác minh», and the CI runs on later commits): `docs/v4-verification-report.md`
  - Host/OS Compatibility Matrix: `docs/compatibility.md`
  - Spec & Plan Audit + ADR Decisions (`D-01..D-12`): `docs/SPEC-PLAN-AUDIT.md`
  - v4 Technical Specification & Plan: `docs/SPEC.md` · `docs/PLAN.md`
- Changelog: [CHANGELOG.md](CHANGELOG.md)

## License

Apache License 2.0: see [LICENSE](LICENSE), [NOTICE](NOTICE) and [LICENSE-NOTICE.md](LICENSE-NOTICE.md).
