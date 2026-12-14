# tests/version — version checklist scanner

Story 1.5 (FR-17; AD-15; audit TP-04, TP-05, CT-13, DOC-06). Test infrastructure only.

## Files

| File | Concern |
|---|---|
| `scan.py` | Read `tools/version-checklist.json` as data; find Framework version strings (checklist `patterns`, group `v`) that differ from an expected version; report `file:line`. |

Tests using it: `tests/test_version_stamps.py` (Story 1.5 ACs), `tests/test_release_version.py` (TP-04 `fixTests`); the TP-04 `baseline-cli` test is `tests/test_release_version_stamp_baseline.py` (`release build --version`).

## Rules

- Standard library only, no `uxui_cli` import: TP-04 runs under the alpha.1 interpreter in the
  baseline-cli proof of the history gate, which copies `tools/version-checklist.json` next to the copied `tests/`.
- Never import `tools/stamp_version.py`; the checklist file is the only shared source.
- The scanner checks only files the checklist names. Files kept on an old version on purpose
  (`CHANGELOG.md`, historical docs, schema v1, `governance/audit-register.md`) stay off the list.
- A `lines` regex on an entry limits the check to those lines (files with WCAG numbers or free text).
