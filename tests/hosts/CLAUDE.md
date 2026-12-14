# tests/hosts — inputs of the Skill reference checks

Story 8.10 (FR-33; AD-1, AD-15, AD-19; audit SA-17, SA-20). Test helpers and the tests that need an installed tree or
the CLI command list; the `hosts` checks themselves live in `uxui_cli/hosts/skill_refs.py`.

## Files

| File | Concern |
|---|---|
| `consumer_inputs.py` | `install_every_host(project)` (`init --apply` for every Host through `tests.ledger.cli.run_cli`, AD-19), `tree_paths`, `installed_skill_texts`, `rule_ids` (installed `vendor/rulebook/rule-index.json`), `cli_command_table()` (command path → long flags, walked from `uxui_cli.cli.build_parser`). |
| `test_skill_references.py` | AC 1, 2: paths, `uxui` commands/flags and Rule IDs named by every Skill exist; failing fixtures (`uxui verfy`, `patterns/...`, `MBN-*`); `hosts` and `tools/validate_skills.py` import neither `cli` nor `lifecycle`. |
| `test_skill_catalog_rules.py` | AC 3-5: `--task` values, `descriptionBudget`, `tools/validate_skills.py` exit code, CI job steps. |

## Rules

- `hosts` gets the tree, the command table and the Rule IDs as parameters; only this folder imports `uxui_cli.cli`
  (the barrel) to build the table. Never add a `cli` or `lifecycle` import to `uxui_cli/hosts/` or `tools/`.
- The CLI runs only through `run_cli` (the running interpreter), never `uxui` from PATH.
- Test names carry the finding ID (`_sa17_`, `_sa20_`) and are listed in the ledger entry; parametrized IDs hold no
  whitespace (ledger node-id pattern).
