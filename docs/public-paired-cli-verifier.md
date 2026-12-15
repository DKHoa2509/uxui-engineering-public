# Public paired CLI and verifier observations (non-binding)

The [inventory](public-evidence-prototype.md) keeps old history statuses. This
separate experiment measures behavior supported by two exact public anchors:
`39f90254783b71681509bc3da743abca681ae501` (alpha.3 parent) and
`cbb4ce1ea68f175e192d730f434ad77d321ae824` (merged alpha.4). It cannot
reproduce any pre-story assertion or change publication eligibility.

Run locally using the prepared Python dev environment:

```bash
python -m tools.public_paired > /tmp/uxui-public-paired-cli-verifier.json
```

The runner only transfers Git objects reachable from the two named public
anchors into disposable local repos with no remotes, checks both commit and
tree plus their Runtime versions/digests, and dispatches CLI calls into each
actual checkout. Each side copies the same app files from the old public anchor.
After init, the same app owns each side's own independently checked Runtime;
each comparison has its own empty temporary cache. No network account or private
repository is used. Use `--only` to debug a named case without reporting the rest.

| Original family | Public evidence exercised | What remains unavailable |
|---|---|---|
| 2 CLI | Equal help for all 22 public command paths; version/status/doctor/skill catalog; invalid option/command/scope exits; no app file edits. | Original CLI split corpus and its exact pre-story output. |
| 4 context | Six exact command envelopes for each enterprise/marketing × installed/uninstalled; old CLI rejects a new Runtime that the latest CLI trusts; tampered Runtime and invalid rule level refuse. | Original pre-story CLI execution. |
| 2 verifier envelopes | Both consumers PASS clean; an identical one-line raw CSS color produces the same `FND-001` issue, path and FAIL report on both CLIs; no edits by verifier. | Original pre-move CLI evidence. |
| 2 legacy wrappers | Both public checkouts refuse the retired package wrapper's consumer mode, exit 2 with the remediation string, and still PASS via the supported consumer CLI. | This is a refusal test of today's supported behavior, **not** equivalent execution of the original old wrapper. |

Allowed deltas are explicit: versions, checked own Runtime/manifest identities,
temporary absolute paths, volatile timestamps/run IDs, the audit skill's
declared description, five manual ARC rows in unfiltered/audit context, the
exact catalog total, and the verifier's measured count of Rules not statically
checked (124 → 129). There is no tolerance for a changed verdict, issue, count
outside that set, undisclosed new field, or reordered data. The secure/ARIA floor
and configured project pins are not normalized away. Expected errors are
asserted by exact exit and reason where the CLI emits a reason.

Treat these as **eight public paired product contracts** and **two paired
retired-wrapper refusal controls**, not 10 historical passes. The report uses
`OBSERVED`, `INCOMPLETE` or `NOT_RUN` for public cases and preserves
`NOT_REPRODUCED` for original history. Original evidence gates and Runtime
trust pins are untouched.
