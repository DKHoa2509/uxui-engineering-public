# Public paired CLI and verifier observations (non-binding)

This experiment measures behavior supported by two exact public anchors:
`39f90254783b71681509bc3da743abca681ae501` (alpha.3 parent) and
`cbb4ce1ea68f175e192d730f434ad77d321ae824` (merged alpha.4). It is
run by hand and does not change publication eligibility.

Run locally using the prepared Python dev environment:

```bash
python -m tools.public_paired > /tmp/uxui-public-paired-cli-verifier.json
```

The runner only transfers Git objects reachable from the two named public
anchors into disposable local repos with no remotes, checks both commit and
tree plus their Runtime versions/digests, and dispatches CLI calls into each
actual checkout. Each side copies the same app files from the old public anchor.
After init, the same app owns each side's own independently checked Runtime;
each comparison has its own empty temporary cache. No network account is used.
Use `--only` to debug a named case without reporting the rest.

| Cases | Behavior exercised |
|---|---|
| 2 CLI | Equal help for all 22 public command paths; version/status/doctor/skill catalog; invalid option/command/scope exits; no app file edits. |
| 4 context | Six exact command envelopes for each enterprise/marketing × installed/uninstalled; old CLI rejects a new Runtime that the latest CLI trusts; tampered Runtime and invalid rule level refuse. |
| 2 verifier envelopes | Both consumers PASS clean; an identical one-line raw CSS color produces the same `FND-001` issue, path and FAIL report on both CLIs; no edits by verifier. |
| 2 legacy wrappers | Both public checkouts refuse the retired package wrapper's consumer mode, exit 2 with the remediation string, and still PASS via the supported consumer CLI. |

Allowed deltas are explicit: versions, checked own Runtime/manifest identities,
temporary absolute paths, volatile timestamps/run IDs, the audit skill's
declared description, five manual ARC rows in unfiltered/audit context, the
exact catalog total, and the verifier's measured count of Rules not statically
checked (124 → 129). There is no tolerance for a changed verdict, issue, count
outside that set, undisclosed new field, or reordered data. The secure/ARIA floor
and configured project pins are not normalized away. Expected errors are
asserted by exact exit and reason where the CLI emits a reason.

These are **eight public paired product contracts** and **two paired
retired-wrapper refusal controls**. The report uses `OBSERVED`, `INCOMPLETE` or
`NOT_RUN` per case. Runtime trust pins are untouched.
