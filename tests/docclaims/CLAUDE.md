# tests/docclaims — doc status claims backed by runs

Story 1.10 (FR-58, AD-19; audit DOC-01, DOC-02, DOC-03, DOC-05). Test infrastructure only. Standard library only.

## Files

| File | Concern |
|---|---|
| `checks.py` | Pure checkers: open-finding claims (`docClaims` of `../audit-regression-ledger.json`), status lines need a reproduce command and `CI run \`<id>\``, «strictly read-only» wording, superseded label of `docs/SPEC.md` / `docs/PLAN.md`. |

Tests using it: `tests/test_doc_claims.py`.

## Rules

- `docClaims` (ledger schema): `{doc, claim}`; `claim` is an ID (`L-02`, matched inside ranges such as
  `L-01..L-16`) or the first cell of a Markdown table row (`Claude Code`). While the entry is open, a line
  stating the claim has no `PASS` / `MANIFEST_PASS` / `ADAPTER_GENERATED` / `ADAPTER_VALIDATED` and says
  «chưa xác minh» with the entry ID. Closing the entry lifts the check; restating a status still needs a CI run.
- In `docs/v4-verification-report.md` and `docs/compatibility.md`, any line with one of those status words names
  a reproduce command (backticked, with arguments) and `CI run \`<id>\``. Never add a status word without a real
  run id you have looked at (`gh run view <id>`).
- `adapters/mcp/README.md` is generated: change its wording in `uxui_cli/hosts/adapter_mcp.py` (Story 8.1), then rerun `tools/build_adapters.py`.
- Test names use `doc01`…`doc05`, never a ledger finding ID such as `lc_01`: those would have to be listed in the
  ledger entry (see `tests/ledger/CLAUDE.md`).
