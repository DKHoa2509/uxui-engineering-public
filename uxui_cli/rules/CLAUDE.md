# uxui_cli/rules — Rule index

Story 1.2b (FR-19; AD-1, AD-15, AD-22). Domain foundation package; owns the Rule index and, since Story 9.1
(FR-26; AD-4, AD-15), the Task hint keyword table and its one matcher (AD-22).

## Imports (AD-1)

- May import: `kernel` and `frameworkdata` (barrels only). No other package.
- Imported by: `verify`, `context`, `hosts`, `release`, `tools/` — always through this barrel.
- Never imports `tools/`.

## Files

| File | Concern |
|---|---|
| `__init__.py` | Barrel. Import only from here: `from uxui_cli.rules import ...`. |
| `indexer.py` | `parse_rules(root)` (Markdown rule headings outside fences) and `index(root, version=...)` (metadata join, checks). |
| `hint_text.py` | Story 9.1: `normalize_task_hint` (NFC, lower case, words at Unicode boundaries: letters, marks, digits), `HintWord` (`text` + `folded`: no diacritics, `đ` → `d`), `fold_diacritics`. |
| `task_hints.py` | Story 9.1: `TASK_HINTS_FILE` (`governance/task-hints.json`, in the Runtime), `load_task_hints(runtime)`, `parse_task_hints` / `task_hints_errors` (schema + duplicate ids and keywords), `match_task_hint` (the only matcher; Story 9.3: longest keyword wins), `TaskHintMatch.selects(rule_id)`. |
| `hint_homographs.py` | `is_other_word`: English `in an` and Vietnamese `ai` (who) are not the keywords `in ấn` / `ai`; decided by neighbouring words, in the matcher, not in the table (released CLIs refuse a table with unknown fields). Tests: `tests/rules/test_hint_homographs.py`. |
| `hint_suggest.py` | Story 9.2: `require_task_hint_match` (no keyword matched → `InvalidError` `TASK_HINT_NO_MATCH`, field `suggestions`), `suggest_task_hints` (table keywords by `difflib` ratio on the folded normalized text, ties by text, at most `MAX_TASK_HINT_SUGGESTIONS` = 10). |
| `floor.py` | Story 5.5 (FR-54): `mandatory_floor(rule_index)` — IDs of the floor computed from the Rule index (`SEC-*`, every `A11Y-*`, every Rule with a non-empty `wcag`; no Rule ID list), `in_mandatory_floor`, `floor_first` (stable: floor, then the rest). `context` ranks its Rules with it. |
| `task-hints.schema.json` | JSON Schema (draft 2020-12) of the keyword table, `schemaVersion` 1. Shipped as package data. |

## Rules

- Functions take the Framework source root as a parameter; none locates it (`FRAMEWORK_ROOT`,
  `find_repo_root`) or reads `tools/common.py`. The caller passes the version to stamp.
- Errors are `InvalidError` with the alpha.1 message text verbatim (the negative regression suite
  matches on it). JSON sources are read with `kernel.load_source_json`.
- `tools/build_rule_index.py` is a thin shell over this barrel (arguments, call, write `rule-index.json`).
- Story 9.1: the keyword table is data (`governance/task-hints.json`: groups of `en`/`vi` keywords → Rule targets, a
  target ending in `-` is a group prefix, else one Rule ID). It is read from the `OpenedRuntime` the caller got from
  `frameworkdata.open_runtime`; a Runtime released without it (alpha.1, alpha.2) uses the table of the CLI's own
  payload, never a project file. No keyword table lives in Python (`tests/test_rules_task_hints.py` scans `uxui_cli/`
  and `tools/`). Matching is whole words; a multi-word keyword matches adjacent words in order; an unaccented hint
  word matches the accented keyword word by its folded key, an accented hint word only its exact form.
- Story 9.2 (FR-26): a non-blank Task hint matching no keyword is an input error (`TASK_HINT_NO_MATCH`, exit 2) with
  `suggestions`; callers that filter by Task hint use `require_task_hint_match`. A blank hint is no Task hint.
- Story 9.3 (FR-26, FR-56): a keyword inside a longer matched keyword does not count (`design tokens` → `tokens`,
  not `design`). Every table target exists in the Rule index; per-Skill MUST groups and the labeled question set
  (precision and recall ≥ 0.8) are measured in `tests/test_task_hint_quality.py` with labels in `tests/rules/`.
- Audit 2026-12-22 item 17: list the English plural of a noun as its own keyword. A word backend tasks use too (payment,
  pagination, chat, settings) goes in only as a UI phrase (`payment page`). Check the unaccented form of a Vietnamese
  keyword for a second reading (`hiển thị bảng` ~ `hiển thị bằng`); a keyword that hides a shorter one drops its group.
- Files ≤ 300 lines; this file ≤ 150 lines.
