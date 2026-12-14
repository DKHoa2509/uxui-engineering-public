# UXUI Engineering Framework v4.0.0-alpha.1 — Live Verification Report

- **Date (UTC):** 2026-12-09
- **Environment:** macOS-27.2.1-arm64 · CPython 3.13.17 (`.venv`) · Chromium `chromium-1255` (Google Chrome for Testing) · Claude Code `2.1.334` · Codex CLI `0.173.0`
- **Scope:** Local engineering verification of `v4.0.0-alpha.1` (not hosted CI, not public release approval, not WCAG/legal certification).

## 1. Verification Matrix of `v4.0.0-alpha.1`

Status rule (FR-58, Story 1.10, audit `DOC-01`): a row is marked as passed only when it names a reproduce command and a CI run id. A row without a CI run, or a row the 2026-12-11 audit disproved, reads «chưa xác minh» (not verified) with the finding ID. Local runs of 2026-12-09 are not reproducible evidence.

CI run `48228529858` ran on commit `8c64166`; its code equals alpha.1 (`a1e18fb`), which changed only docs and the MCP README generator (`git diff --stat 8c64166 a1e18fb`). It ran 6 jobs: ubuntu/macos/windows × Python 3.11/3.13.

| Gate / Suite | Command | Status | CI run | Observed Evidence |
|---|---|---|---|---|
| Canonical Package Verify | `uxui verify --package --json` | **PASS** | CI run `48228529858` (6 jobs) | Job log: status PASS, 127 rules, 359 base tokens, 1,092 contrast checks |
| Portable Skills Validator | `python tools/validate_skills.py` | **PASS** | CI run `48228529858` (6 jobs) | Job log: status PASS, 18 skills |
| Real Host Manifest Validation | `python tools/host_install_probe.py --out r.json` then `python tools/host_adapter_status.py --install r.json --out docs/status/host-adapters.json` (marketplace add, plugin install, Skill listing with Claude Code and Codex; Gemini CLI spec check) | «chưa xác minh» | none (local only) | Story 8.8: the Claude marketplace sits in `.claude-plugin/` (`SA-04` closed) and the Codex marketplace follows the Codex schema (`SA-03` closed); local macOS runs installed both and listed 18/18 Skills each. Story 8.9: per-Host statuses live in `docs/status/host-adapters.json` (Claude Code and Codex `NOT_RUN` until `.github/workflows/host-install.yml` runs; Gemini CLI `SCHEMA_ONLY`; Antigravity has no Host adapter; `SA-05` closed) |
| Consumer Apps (Installed Thin Package) | `python tools/run_suite.py` | «chưa xác minh» | none for alpha.1 (local only) | See §2 for a CI run on a later commit |
| Headless Chromium Browser Suite | `python tools/run_suite.py` (`browser_smoke.py`) | «chưa xác minh» | none for alpha.1 (local only) | See §2 for a CI run on a later commit |
| Negative Regression Suite (`V-01..V-20`; called "Mutation" in alpha.1, it is not mutation testing: `TP-09`) | `python tools/run_suite.py` (`mutation_tests.py`) | «chưa xác minh» | none for alpha.1 (local only) | See §2 for a CI run on a later commit |
| v4 Lifecycle, Release, CLI & MCP Suite | `pytest -v tests/test_v4_suite.py` | «chưa xác minh» (`LC-01..LC-04`, `DOC-01`) | CI run `48228529858` exited 0 (12 tests) | The claims `L-01..L-16` are not verified: audit findings `LC-01..LC-04` are counterexamples to L-02, L-03, L-10, L-11, L-12, and the suite does not test them |
| Deterministic Double-Build Release Parity | `uxui release build` (A vs B) | «chưa xác minh» | none (local only) | alpha.1 built the release from the filesystem, not from a commit (`MV-06`, `TP-03`, closed later) |

## 2. CI Runs After alpha.1 (branch `feat/r1`, not alpha.1 code)

These rows describe commit `58b6d33` (Story 1.9b), not alpha.1. Reproduce: `python tools/release.py --out <dist>` then the command below, as job `browser-and-negative` of `.github/workflows/verify.yml` does.

| Gate / Suite | Command | Status | CI run | Observed Evidence |
|---|---|---|---|---|
| Consumer Apps (Installed Thin Package) | `python tools/run_suite.py --dist <dist>/consumer --out <evidence>` | **PASS** | CI run `48948216213`, job `browser-and-negative` (commit `58b6d33`) | Job log: `Consumer marketing PASS`, `Consumer enterprise PASS` |
| Headless Chromium Browser Suite | `python tools/run_suite.py --dist <dist>/consumer --out <evidence>` | **PASS** | CI run `48948216213`, job `browser-and-negative` (commit `58b6d33`) | Job log: `Browser: {'PASS': 112} ran 112/112 declared` |
| Negative Regression Suite (`V-01..V-20`) | `python tools/run_suite.py --dist <dist>/consumer --out <evidence>` | **PASS** | CI run `48948216213`, job `browser-and-negative` (commit `58b6d33`) | Job log: `Mutation: {'PASS': 20} {'PASS': 52} ran 52/52 declared` |

## 3. Fixes Made Before Sealing alpha.1 (local, not re-verified)

1. **Silent `vendor/rulebook` Tampering Bypass:** `project_status`, `project_doctor`, `resolve_context`, and `run_verify` previously checked only `MANIFEST.json`'s own SHA-256. Upgraded to `verify_installed_runtime_integrity()` verifying every file hash inside `vendor/rulebook/` against `MANIFEST.json`.
2. **Fresh `init` & `uninstall` Crash Recovery Gaps:** Added `hadPriorVendor` and `vendorTouched` journal fields, moved `uninstall`'s vendor removal inside `_commit_transaction` with backup preimage, and moved `src/` directory creation inside `project_lock`.
3. **Immutable Vendor Bytecode Pollution:** Added Python `-B` (`PYTHONDONTWRITEBYTECODE`) to subprocess verifier invocations so read-only MCP/CLI verification writes 0 bytes (`__pycache__`) into `vendor/rulebook/`.
4. **Backup Slot Collision Within Same Second:** Switched backup slot naming from `int(time.time())` to `time.time_ns()` + random suffix.
5. **Real Claude Code `2.1.334` Schema Warnings:** Moved `runtimeApiRange` to `adapters/claude/uxui-compat.json`, added `author` to `plugin.json` and `description` to `marketplace.json` → 0 plugin manifest warnings (local run; the alpha.1 marketplace could not be added; Story 8.8 moved it to `.claude-plugin/marketplace.json`, `SA-04` closed).
6. **Stale v3 `MANIFEST.json` & Browser Transition/Picture Timing Flakes:** Removed stale v3 `MANIFEST.json` from repo root, aligned `lint_consumer.py` `rulebookVersion` error message for `V-13`, and stabilized `browser_smoke.py` CSS transition / `<picture>` decode waits (local run; CI results are in §2).

## 4. Explicitly NOT_RUN / Out of Local Scope

- Hosted CI of the browser, negative regression and consumer suites on alpha.1 code (§2 covers a later commit only).
- Live Gemini CLI host tests (`gemini` binary not installed locally).
- Multi-trial stochastic live LLM agent evaluation (`216` runs across 3 hosts — requires owner budget/consent).
- Physical devices, real screen readers (NVDA/VoiceOver/TalkBack), and real production repository pilots.
- Legal redistribution license approval (`LICENSE-NOTICE.md` preserved; publication remains blocked per `D-03`).
