# tests/rules — Task hint quality labels and measures

Story 9.3 (FR-26, FR-56; AD-15, AD-19, AD-22). Test data and helpers only; nothing here ships in `uxui_cli`.
Tests live in `tests/test_task_hint_quality.py`.

## Files

| File | Concern |
|---|---|
| `skill-default-hints.json` | Skill name → Rule groups that must each get at least one MUST Rule for the Skill's default Task hint (Profile from the Workflow contract; `all` → `saas-erp-crm`). Every Skill of `workflows/workflow-contracts.json` needs an entry. |
| `labeled-questions.json` | Labeled question set: `lang` (`vi`/`en`), `task`, `profile`, `expectedGroups`. At least 40 questions; Vietnamese and English counts differ by at most 2. `noMatchQuestions` (`lang`, `task`): backend tasks and misread unaccented words that must match no keyword. |
| `quality.py` | Pure helpers: Skill defaults from the contract (`defaultTaskHint`, alpha.1 `task`), unlabeled Skills, missing MUST groups, keyword-table targets absent from the Rule index, micro precision/recall. Standard library only; imports nothing from `uxui_cli`. |

## Rules

- Labels say what a developer asking that question needs, judged from the Rule text in `rule-index.json`, not
  what the keyword table returns. Change a label only to fix a labeling mistake, and say why in the commit.
- Tune `governance/task-hints.json` with evidence from the Rule text; never lower the 0.8 thresholds to pass.
- A new Skill in the Workflow contract needs a label here, or `test_sa01_…` fails naming it.
