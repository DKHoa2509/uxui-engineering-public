# tests/ci — CI and release workflow file checks

Story 1.9a (FR-17, FR-20, AD-18, AD-19; audit MV-13, TP-10, TP-11, TP-12). Test infrastructure only.

## Files

| File | Concern |
|---|---|
| `workflows.py` | List `.github/workflows/*.yml` + `templates/ci/*.yml`; `uses_pins` (SHA + `# vX.Y.Z` comment per `uses:` line), `hardening_errors` (concurrency, `timeout-minutes`, `persist-credentials: false`), `run_input_expressions` (`${{ }}` of inputs, `github.event.*`, `github.head_ref`, `steps/needs.*.outputs` inside `run:`), job `needs` graph helpers. |
| `consumer_lint.py` | Story 3.2 (TP-13, TP-10): `consumer_template_errors` — pins and hardening, a SHA-256 check of the wheel against `UXUI_WHEEL_SHA256` before `pip install` before `uxui verify --json`, no step running, installing from or importing a path under `vendor/rulebook/`; TP-12: `pip install` only hash-locked (`--require-hashes --only-binary :all: -r`) or `--no-deps --no-index`; TP-13: `pip install` only of a file under `$RUNNER_TEMP` (never the work tree); review H-7 (AD-2): `checkout_code_errors` — every `python` call `-I`/`-P` or run from a working directory under `runner.temp`, bare `pip`/`uxui` only from there. |
| `consumer_template.py` | Story 1.9b: `run_template` runs the `run:` steps of the Consumer CI template in bash like Actions (job/step env, `GITHUB_ENV`, stop at the first failing step) with stub `gh` (copies one given file) and stub `python [-I|-P] -m pip` (logged, no install; `working-directory` is not simulated); no network. |

Tests using it: `tests/test_ci_workflows.py` (pins, Dependabot, job hardening, pytest pin),
`tests/test_release_workflow.py` (release input via env, SemVer first step, VERSION/tag check, SM-1 gate, clean build),
`tests/test_dependency_locks.py` (audit 2026-12-22 items 78, 79: locks equal `pyproject.toml`, every workflow install hash-locked, SBOM),
`tests/test_release_wheel.py` (Story 1.9b: wheel from the git export, `--wheel` checks, SHA256SUMS line),
`tests/test_consumer_ci_template.py` (Story 1.9b: pinned version and SHA-256, check before `pip install`;
Story 3.2: the lint and one failing mutation per guard).

## Rules

- Checks return error lists and take text or parsed YAML, so a test can feed a broken sample and
  prove the check fails; never assert only on the real files.
- Every action of a workflow or Consumer template is pinned to a 40-char commit SHA of a release tag,
  tag in the trailing comment. The same action uses the same pin in every file: Dependabot bumps
  `.github/workflows/` only, so a bump must be copied into `templates/ci/` in the same change.
- No input, event field, head ref or step/job output reaches a `run:` script through `${{ }}`; it goes through `env:`.
- Imports: `yaml` and the standard library only; never `uxui_cli` or `tools/`.
