# tests/story_parity — Epic 1 «same output before and after the story» checks

Epic 1 review M4 (Stories 1.2a, 1.2b, 1.2c, 1.6b). Test infrastructure only. Test using it:
`tests/test_story_parity_epic1.py`.

## Files

| File | Concern |
|---|---|
| `sides.py` | `STORY_COMMITS` (story → parent commit, story commit), `code_root_at` (clone at a commit, optional own `_data` payload built by that commit's generator), `run_commands` (CLI via `tests.ledger.cli.run_cli` on a fresh sample Consumer repo), `run_python` (a `tools/` script or build function with only that clone on `PYTHONPATH`), `normalize`, `markdown_delta`. |
| `stack_view.py` | Story 5.2 (FR-24, MV-11): `stack_view(value, after=)` — post side: asserts and drops the new `detectedStack` fields and `appScopeProfiles` (`context`, `doctor`); pre side: drops `filesScanned` / `boundedScanCapped`. Used by `tests/test_context_parity.py`, `tests/test_mcp_replay_parity.py`. |
| `skill_views.py` | Story 8.10: `skill_text_view` — the Story 8.2 (contract metadata, marker), 8.3 (descriptions, flag line) and 8.10 (full Consumer paths, Rule families, own Task hint) rewrites of Skill texts, applied to both sides of `tests/test_mcp_replay_parity.py`. |
| `versions.py` | R1 release prep: `code_version(code_root)` (that side's `VERSION`), `mask_versions` (every SemVer / PEP 440 spelling of the given versions → `<FRAMEWORK_VERSION>`), used by `tests/test_context_parity.py`, `tests/test_mcp_replay_parity.py`, `tests/test_verify_move_parity.py` once the checkout's VERSION moved past the pre-story commit's. |
| `precedence_view.py` | Story 5.5 (FR-54): `precedence_view(value, after=)` — post side: asserts the 3-tier `policyPrecedence`, `projectRules == []`, floor-first `rules` (`mandatoryFloorRuleCount`) and drops the added fields; pre side: Rules reordered with `rules.floor_first`, summary ID lists rebuilt; `policyPrecedence` one token on both. Used by `tests/test_context_parity.py`, `tests/test_mcp_replay_parity.py`. |
| `doctor_view.py` | Story 5.8 (FR-24; E2E-03): `doctor_view(value)` — post side: asserts and drops the `ADAPTER_UNUSABLE` / `HOST_NOT_AVAILABLE` findings and their `repairPreview` lines, status from the remaining findings; `doctor_exit` (alpha.1 exit). Used by `tests/test_context_parity.py`, `tests/test_mcp_replay_parity.py`. |
| `story_7_1b_view.py` | Story 7.1b (FR-51): `story_7_1b_view` — rewrites the new `FND-001`, `AGENTS.md`, Skill, Workflow contract and MCP `instructions` texts back to their Story 7.1a text (pairs read with `git show 49ad917:` against this checkout), on both sides of `tests/test_context_parity.py` and `tests/test_mcp_replay_parity.py`. |
| `task_hints.py` | Story 9.1 (FR-26): `mask_context_env(env, task, post=)`, `mask_session_tasks` (MCP replay, in place) — post side: every Rule returned for the Task hint is selected by `rules.match_task_hint` (and at least one); both sides: the selection fields (`rules`, `applicableRulesSummary`, counts, `exclusionsSample`, `nextCursor`) become `<TASK_HINT_SELECTION>`. Used by `tests/test_context_parity.py`, `tests/test_mcp_replay_parity.py`. |
| `verify_keys.py` | The verify Envelope keys and `uxui_verify` arguments later stories added on purpose (Stories 3.4a–6.9, Envelope order), asserted then dropped on the post side of `tests/test_mcp_replay_parity.py`. |
| `mcp_session.py` | Story 4.1b AC 4: the recorded alpha.1 MCP `SESSION` (`CALLS`, `URIS`, `TOOLS_LIST_ID`, `VERIFY_CALL_ID`) and `replay(code, run_root, project)` through `uxui mcp serve` of one code root, normalized (`runId`, `timestamp`, code root and run directory paths). Split out of `tests/test_mcp_replay_parity.py`, which compares two replays. |
| `consumer_css.py` | Story 6.9 (CT-20): `before_story_6_9_css` puts back the `.sr-only` border token in a Reference consumer copy, so pre-story code replayed by `tests/test_mcp_replay_parity.py` reads the same file. |

## What is compared

| Story | Pre → post | Compared |
|---|---|---|
| 1.2a | `f969205` → `9272127` | exit codes + Envelopes of `status`, `verify --package` |
| 1.2b | `9272127` → `b06ed5c` | `verify --package` Envelope; `python tools/verify.py --mode package` exit code + output |
| 1.2c | `b06ed5c` → `47f6b3f` | `verify --package` Envelope; `release build` Envelope shape; `SHA256SUMS.txt` of `build_release_bundle` of old and new code on one source tree (clone at `b06ed5c`, same version and `commitSha`) |
| 1.6b | `f5606dd` → `726d90c` | exit codes + Envelopes of `status`, `verify --package`, `init --dry-run`, `skills list` |

## Normalized (and why)

- `timestamp`, `generatedAt`, `runId`: differ between two runs of the same code.
- `commitSha` (Lock preview of `init --dry-run`): names each side's own HEAD.
- Absolute paths of the clone (`<CODE>`) and of the run directory (`<RUN>`).
- `result.assets.markdown` of `verify --package`: the command counts the Markdown files of the
  side's own tree, and each story added `CLAUDE.md` files. The pre-side count is shifted by exactly
  the Markdown files the story added minus deleted (`git diff --diff-filter=AD`); any other change fails.
- `release build` (1.2c): ZIP `sha256`/`bytes`/`manifestSha256` and the top-level ZIP/manifest
  hashes. Each side builds its own tree, and the story changed `uxui_cli/` and `tools/verify.py`,
  which are inside the ZIPs. Byte identity is proven instead by the `SHA256SUMS` test on one tree.
- `skills list` (1.6b): `runtimeRoot` changed on purpose from the checkout root to
  `<CODE>/uxui_cli/_data/runtime` (AD-3 payload). The test asserts both exact values, then compares
  the rest. This is a deviation from the AC wording «identical Envelope», recorded here.

## Not covered (and why)

- Comparing with HEAD: Stories 1.5 (version stamps), 1.6a/1.6b (payload), 1.8 (git-built release)
  changed these outputs on purpose, so only parent vs story commit is meaningful.
- 1.2b «negative regression suite: same case count, names and results»: the suite needs Chromium and
  the staged consumer fixtures (minutes per side); the case catalog that pins names/counts only
  exists from Story 1.4 on (`tools/regression-cases.json`). Not re-run against the pre-story code.
- 1.2b generator byte identity: already a test (`tests/test_tokens_rules_packages.py`, generator re-run
  gives byte-identical files) and CI `generated-drift`.

## Rules

- Commits are full ids; each pre commit is the parent of the story commit. Never compare two builds
  whose source trees differ and call it byte identity.
- `PYTHONDONTWRITEBYTECODE=1` on both sides, so a clone stays exactly its commit (verify scans it).
- Needs git history with these commits: the tests are `history_parity` (history gate, private checkout with full
  history); public CI runs one commit and deselects them; tests skip outside git.
- Scratch data lives under pytest `tmp_path` / `tmp_path_factory`.
