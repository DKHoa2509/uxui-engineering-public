# Audit of SPEC-004 (`SPEC.md`) & PLAN-004 (`PLAN.md`) and Autonomous Architectural Decisions

- **Date:** 2026-12-09
- **Baseline verified:** `universal-ux-ui-rulebook-v3.0.0-rc.1-source.zip` (SHA-256 `ee7e9e5d505f08e12a3fbb51e10654499f115aacbc7ba532cc0e83dfb165efb9`)
- **Result:** Spec and plan architecture are **sound and enterprise-grade**; 6 concrete discrepancies/gaps were identified and resolved below during v4.0.0-alpha.1 implementation.

## 1. Audit Findings on SPEC.md & PLAN.md

| ID | Finding | Decision & Resolution |
|---|---|---|
| SP-01 | **MCP Scope Mismatch:** User requested MCP deployment, while `SPEC.md` (§1, §3, FR-18, D-08) puts MCP as optional/P2 (`No MCP service in MVP`). | **Hybrid compliant solution:** Keep core 100% deterministic Python CLI (`uxui`) + Portable Agent Skills (`SKILL.md`) + Native Host Adapters with `mcp.enabled: false` default (preserving D-08), AND implement a zero-dependency, strictly **read-only stdio MCP server** (`uxui mcp serve`, JSON-RPC 2.0) as an opt-in adapter (`adapters/mcp/`). |
| SP-02 | **v3 `check_manifest` `.venv` Symlink Bug:** `tools/common.py:56` ran `root.rglob('*')` without excluding `.venv/.git/__pycache__/node_modules`, causing `--manifest` to fail whenever a local `.venv` existed. | Fixed `check_manifest` in `tools/common.py` to skip ignored directories consistently with `files(root)`. |
| SP-03 | **Python 3.15 Upper Bound:** v3 `pyproject.toml` pinned `requires-python = ">=3.11,<3.15"`, rejecting macOS Homebrew default Python 3.15.2. | Relaxed to `>=3.11` and verified on CPython 3.13.17 (with `.venv`) while keeping stdlib-safe syntax across 3.11–3.15. |
| SP-04 | **Hardcoded v3 Schema Constants:** v3 `schemas/design.config.schema.json` hardcoded `rulebookVersion: const "3.0.0-rc.1"`, `schemaVersion: const 1`, and `adapters: const ["css-html"]`. | Preserved `schemas/design.config.v1.schema.json` for legacy migration; created `schemas/design.config.v2.schema.json` with semver pattern, `agentIntegration` block, and optional `mcp` block. |
| SP-05 | **Host Availability Honesty:** Local environment has Claude Code `2.1.334` and Codex CLI `0.173.0`; `gemini` CLI is not installed. | Generated & validated all adapters (`claude`, `codex`, `gemini`, `antigravity`, `mcp`), probed real `claude`/`codex` binaries, and explicitly marked live Gemini CLI host execution as `NOT_RUN` (never faked PASS). |
| SP-06 | **CLI Exit Code Alignment:** v3 `verify.py` returned exit code `2` for all failures, whereas `SPEC.md §7` defines `0` (PASS), `1` (findings), `2` (invalid config/usage), `3` (missing dep/`NOT_RUN`), `4` (conflict/trust failure), `5` (internal/tx failure). | Implemented exact `SPEC.md §7` exit codes in `uxui_cli/constants.py` and across all CLI subcommands. |

## 2. Decisions Recorded for Open Items D-01..D-12

| ID | Topic | Local Alpha Decision | Status |
|---|---|---|---|
| D-01 | Product name & version | `uxui-engineering` · `4.0.0-alpha.1` (working name) | Proposed |
| D-02 | Repo & visibility | Local git repository `<home>/github/uxui-engineering`; no remote push/publication | Local-only |
| D-03 | License / redistribution | Preserved `LICENSE-NOTICE.md` (no unauthorized license granted; public release remains BLOCKED) | Owner required |
| D-04 | CLI stack | Python-first `uxui` CLI (`>=3.11`), optional read-only stdio MCP server | Adopted |
| D-05 | Channels | `stable` default, `preview` opt-in (`alpha`/`beta`/`rc`), `dev` local | Adopted |
| D-06 | Legacy v3 compatibility | Keep root `design.config.json` and `vendor/rulebook/tokens/tokens.css` & `runtime.css` paths | Adopted |
| D-07 | Host discovery | Support both project skill projection and native plugin/extension manifests; enforce single effective source via `uxui doctor` | Adopted |
| D-08 | Telemetry & MCP default | `telemetry: false`, `hooksEnabled: false`, `mcp.enabled: false` by default; MCP opt-in via `uxui mcp serve` | Adopted |
| D-09 | Trust root & retention | SHA-256 + manifest binding + approved origin check; backup retention default `2` releases | Adopted (signing policy pending before stable) |
| D-10 | Host & OS matrix | Recorded in `docs/compatibility.md`; tested locally on macOS arm64 + Python 3.13.17 | Measured locally |
| D-11 | Pilots & agent eval | Deferred to P8 with explicit `NOT_RUN` status until authorized pilot repos/budget assigned | Pending |
| D-12 | Documentation language | English public quickstart/CLI errors + Vietnamese technical docs preserved | Adopted |
