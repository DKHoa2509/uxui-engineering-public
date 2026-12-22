# verify/exceptions — the exception register (Story 6.9)

- `register.py`: `load_register` validates every entry against the opened Runtime's Rule index (`rules.mandatory_floor`:
  no exception for `SEC-*`, `A11Y-*` or a Rule with a WCAG mapping), the Check -> Rule map (`VERIFY_CHECKS`), the run
  date (the UTC day, as the Envelope `timestamp`: an entry is in force to the end of its `expires` day, UTC; `EXCEPTION_MAX_DAYS` = 365, Rule EXC-002 / FR-25, both forms) and the File UI of each App scope (a `glob`
  matching all of one is refused). First broken condition: `EXCEPTION_INVALID` (ERROR, exit 2), Envelope
  `invalidException` `{id, condition}`. Never a written list of Rule IDs.
- Forms: alpha.1 `{file, property, value}` (raw-length Issues of that declaration, `ticket` optional) and scoped
  `{checkId, glob, ticket, value?}` (`value` required for `css-design-values`; compared with the Issue `literal`,
  both canonical: `css_literals`).
- `apply.py`: per file, before the Scope filter and any Baseline (AD-10). Live entries -> gap `EXCEPTIONS_ACTIVE` per
  App scope of the files they match (count = places accepted, at least 1; detail = sorted IDs), in every scope and
  tier; never `PASS`. Expired entry -> one run-level Issue + run code `EXCEPTION_EXPIRED` (FAIL, exit 1). Strict tier
  adds its alpha.1 Issue when a place was accepted (`consumer_scan`).
- Envelope: `exceptionsApplied` (`[{id, count}]`, live entries sorted by ID), `invalidException`.
- Tests: `tests/test_verify_exceptions_register.py`, `tests/test_verify_exceptions_cli.py`,
  `tests/test_verify_structural_values.py`.
