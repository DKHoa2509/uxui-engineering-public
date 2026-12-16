# Exact public alpha.4 release policy proposal

**Status: review only; no publish authority.** PR #4 merged read-only evidence
at `744dbd3bafd3da59f11ce43e922332f0004ece84`. It did not adopt an alternative
release gate or change published state. The owner asked Dot to finish this
release; that authorizes the requested result, not omitting repository gates
or an authenticated release approval.

Adopt this policy in a reviewed public PR only if the maintainer chooses to
approve the exact target below as a **GitHub prerelease** independent of the
unreproduced private historical claims. The permission is one use, one tag,
one source and one byte set. It excludes stable/latest, package registries,
future tags and changes to the pin, reviewers or historical ledger. If the
owner does not adopt it, leave the original private-history requirement in
force; do not publish through either route below.

## Evidence and remaining preflight

| Item | Exact binding |
|---|---|
| Public repository and owner | `DKHoa2509/uxui-engineering-public`, repository ID `1496612992`; owner ID `211655512`. |
| Source target | `cbb4ce1ea68f175e192d730f434ad77d321ae824`, tree `7064b8775424ba1bd7714d5410f17a818a2bde45`, tag `v4.0.0-alpha.4`. Never target current main or proof branch. |
| Verify matrix | [Run 49595505999](https://github.com/DKHoa2509/uxui-engineering-public/actions/runs/49595505999/attempts/2), attempt 2, cbb4ce1 push. Exactly 6 Verify + 6 wheel-install + 1 browser/negative jobs successful. The Ubuntu 3.13 public SM-1 step succeeded, job 152768156901. |
| Host adapter | [Run 49595505996](https://github.com/DKHoa2509/uxui-engineering-public/actions/runs/49595505996) on cbb4ce1, job 152724260027 successful. Report only per-Host statuses supported by its receipt; not a general native support claim. |
| Exact hosted rehearsal | [Run 49626046568](https://github.com/DKHoa2509/uxui-engineering-public/actions/runs/49626046568), attempt 1, job 152833995126 successful; public control `eb37622c46390a805b6568e15e34ea801d6dcdb8`. This builds and tests cbb4ce1; the control commit is not the release target. |
| Artifact | ID `16919473188`, raw ZIP SHA-256 `aafb9407b3b574496204de9a1dc41385ac7c34429e981053df2106e2266d778b`, expected 3,910,181 bytes. Expires Dec 29 19:21 UTC; this authorization also refuses proof older than 7 days. Expired proof requires fresh reviewed artifact identity. |
| Assets | Publish the exact 10 allowlisted files under target-a: eight manifest-listed artifacts plus the manifest and SHA256SUMS. Verify manifest SHA `4364bde5a43bad2c22f9f52c25c00bc8ba038d067565542d29bc012622c43fdf` and sums SHA `3b0874954213992e95a3c70114cf55635ff3f5941a00821fa309ece4e0c953b9`. Runtime digest `5e438f10b3f0e2fbec88c06d52be8f2466afe68831419ec2e7f1808af650aab5`. Never publish the outer Actions ZIP, the unsigned rehearsal receipt or the prior bundle. |
| Protected release build | **Pending hosted proof**: no exact-tag protected `release.yml` dispatch conclusive for cbb4ce1. Preserve it, or explicitly review an equivalent read-only job executing its check-input, trust catalog, release-mode SM-1 and protected double build against detached cbb4ce1. Ephemeral checkout verifies exact tree and artifact bytes. Public SM-1 PR-mode and hosted rehearsal are separate, already verified and not relabeled protected dispatch. |
| Historical proof | Original 43 cases and 46/83 historical proofs remain **NOT_REPRODUCED**. No change to history markers, outcomes, stable or mandatory R3 milestones. This policy does not claim full FR-18, checksum equality across OS, native verification for all Hosts, or legal/compliance certification. |

The read-only equivalent must invoke existing `tools/check_release_input.py`
with the intended tag identity, `tools/trust_catalog.py check`, the original
public-regression suite with outcomes, and the untouched release invocation of
`tests.ledger.gate --version=4.0.0-alpha.4 --pr-outcomes … --history-parity-ids …`.
Use tool versions and explicit checks from anchored `release.yml`, not shortened
pytest filters, vendored fixtures alone or fabricated verdict JSON. Keep
`SHA256SUMS.txt` identical for both clean builds and match the independently
reviewed hosted archive. Use the entire exact verified matrix above.

## Preferred: separately reviewed GitHub Actions dispatch

1. Install one approved publishing workflow on protected default `main` using
   actual Workflows permission. It has **only** `workflow_dispatch`, no
   user-controlled repo, target, command, asset or proof ID. Pin its reviewed
   control SHA in protected configuration. Accept initial owner actor ID and
   login only; reject all reruns and changed control ref. Use one concurrency
   group specific to repo ID and tag; do not cancel jobs in flight.
2. Read-only preflight has `contents:read, actions:read`. Bind live REST
   metadata for the exact runs, attempts, job set and one artifact. Validate
   archive hash/length, allowlist, inner manifest and individual asset
   checksums. Read known safe archive members as data only, with size caps,
   symlink rejection and no extra/duplicate names; no blanket ZIP extraction.
   Recheck same-repo control SHA, successful jobs and evidence age. Perform
   exact protected release checks and the tested install/update/rollback path.
   Accept only completed, successful proofs restored from this known boundary.
3. A separate environment-protected job uses an independent named reviewer,
   prevents self-review, disallows admin bypass, and restricts deployment to
   protected main. The approval binds repo, version, commit/tree, artifact
   ID/raw SHA, manifest/sums, `NOT_REPRODUCED` status and displayed release
   notes. The app must verify actual review and protected-environment settings;
   an unprotected environment name or a synthetic receipt is not approval.
4. Only the final job has `contents:write` (and `actions:read` if fetching
   its same-run read-only transport). No repository or PR checkout there, no
   package install, no actions or scripts from artifacts. Pinned reviewed
   workflow logic handles approved bytes and public GitHub API only. Do not
   enable this job until review data and release preflight are implemented and
   validated against real GitHub. Local `tools/public_alpha4_publish_guard.py`
   exercises the fail-closed comparisons; it neither verifies the caller's
   identity by itself nor uploads/releases any asset.
5. Before any write, confirm tag is absent and an authenticated paginated
   release list has no existing release/draft for the tag. No update, reuse
   or deletion of conflicting state. Create a draft prerelease for the exact
   SHA. Upload only the approved asset names. Verify returned lengths and
   GitHub asset SHA-256 and compare downloaded bytes for all ten; publish
   prerelease with latest false, then independently re-check public tag
   resolution, release flags and assets. GitHub ignores target_commitish if the
   tag exists: verify the tag before and after transition; if changed or digest
   mismatch, stop. Never overwrite a released asset. Prefer immutable release
   settings and verify the resulting GitHub release attestation if enabled.
   On partial failure, preserve draft as a blocker, never auto-retry writes
   or delete the current state. After completion remove/disable the one-use
   publisher separately; replay guard still refuses the now-existing tag.

## Do not use issue comments now

GitHub supports authenticated issue-comment writes. A user-token GitHub App
may attribute a comment to that user; an installation token may attribute it
to the bot. Reading the connector's owner identity does **not** prove the
comment write path, account binding or an actual protected approval. A
same-repository comment is not proof (comments on pull requests also emit the
event), and collaborator/association/display-name checks alone are insufficient.
Do not use comment, label, git push, pull_request_target, rerun, or
workflow_run as permission workarounds. If a future reviewed public policy
explicitly authorizes a comment trigger, require numeric owner as both
sender and comment author, human type, exactly one preapproved non-PR
issue ID/repo ID, `created` only, exact entire command bound to version,
commit, artifact hash and one-use nonce, and repeat preflight/review checks.
Handle comment body only as data. None of that route is enabled here.

## Shortest supported handoff if dispatch is unavailable

After the public-only policy and exact protected proof are approved, the
maintainer can publish via [GitHub Releases](https://github.com/DKHoa2509/uxui-engineering-public/releases/new)
with their already authorized GitHub session. Use a draft at the **full**
cbb4ce1 SHA, attach the existing exact (10) verified assets, insert the
[prepared notes](public-alpha4-release-notes.md), and choose pre-release,
not latest. Review the draft and verify bytes, publish, and verify tag/assets
from the public release page. An already authenticated `gh` on a maintainer
environment can perform the same draft and publish steps; no credential
sharing or change needed. No additional action-free path has been demonstrated
with current connector capabilities: workflow-file editing, dispatch, and
GitHub Release creation/upload/publication are distinct permissions.

Official sources: [manual dispatch](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow),
[Actions events](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows),
[environments](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments),
[issue comments](https://docs.github.com/en/rest/issues/comments),
[GitHub App actor identity](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/authenticating-with-a-github-app-on-behalf-of-a-user),
[GitHub Releases](https://docs.github.com/en/rest/releases/releases), and
[immutable releases](https://docs.github.com/en/code-security/concepts/supply-chain-security/immutable-releases).
