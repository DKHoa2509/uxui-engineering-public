# Exact public alpha.4 rehearsal, not a publication gate

The [read-only rehearsal workflow](../.github/workflows/public-alpha4-rehearsal.yml)
runs on relevant changes in same-repository pull requests and uses no configured
secrets. Its run artifacts are test receipts, not release assets or
authorization. It does not alter the separate protected release build, its
trust checks, SM-1, or any historical evidence status.

The control revision is not the released source. Keep alpha.4 on merged public
`cbb4ce1ea68f175e192d730f434ad77d321ae824`, tree
`7064b8775424ba1bd7714d5410f17a818a2bde45`. The baseline is the independently
reviewed public parent `39f90254`, not a private alpha.1 checkout and not a
claim that alpha.3 has an official downloadable tag. Do not change alpha.4
Runtime bytes or overwrite its append-only Trust entry. Re-run against a new
version if the payload ever changes.

## Local and hosted receipt

Run `python tools/rehearse_public_alpha4.py PATH_TO_ALPHA3_BUNDLE PATH_TO_ALPHA4_BUNDLE`
in an environment that already has the declared dependencies. The harness rejects
extra or missing files and mismatches among reviewed manifest, SHA256SUMS and
every artifact's size/hash. It installs both exact wheels in fresh, isolated
temporary targets without downloading dependencies; it checks trusted install
and pins, bad checksums, dry-run, upgrade, repeat preview and exact rollback.
It never installs in an existing consumer repo. The local receipt binds source
and asset identities and records observed case IDs; it is not a signed
attestation or an authorization. It must always retain historical
`NOT_REPRODUCED` and release eligibility `NOT_EVALUATED`.

For hosted use, keep the receipt and exact bundle together and record workflow
file/control revision, approved tested head/tested source SHA and tree,
repository ID/name, event, run ID and attempt, job outcomes and time, Ubuntu
image, Python/tool versions, Actions artifact ID/digest, manifest and receipt
digest, Runtime digest and every uploaded asset SHA/size. Obtain run identity
directly from GitHub, not a PR comment, log snippet or an uploaded JSON claim.
A failure or missing value leaves that cell out of the release statement.

## Required steps before any distinct publication workflow

| State | Observable required check |
|---|---|
| Policy | An explicitly reviewed **public-only prerelease** policy, exact target source and delegated approver. Original private alpha.1 cases and historical proof remain `NOT_REPRODUCED`, not passed or removed. Existing stable/R3 conditions stay unchanged. |
| Source checks | Existing public Verify on the exact anchor: Ubuntu/macOS/Windows × Python 3.11/3.13 for Verify and wheel-install, plus hosted browser and negative regressions. Preserve current SM-1 evidence and `release.yml` check-input → trust catalog → SM-1 → protected double build. Use the current verified-public paired and explicit unmapped/retired control reports separately. |
| Exact bits | Preserve one clean Ubuntu builder candidate, two identical reruns, pinned expected receipt manifest and per-file hashes. Hosted downloaded archive and manifest must agree with reviewed asset SHA and GitHub artifact provenance. Hash equality between different commits is not required. If the host's build bytes do not match, stop and investigate; do not retarget the pin or revise the accepted checksum by inference. |
| Consumer lifecycle | Exact new wheel and old/new consumer ZIP hashes; clean install, expected trust/rules, dry-run and same-pin preview without writes, checksum and ownership conflict refusal, upgrade, rollback and preserved customer bytes. An approved OS matrix is declared separately from managed binary parity. |
| Host scopes | Treat Hosted native Claude/Codex install results as scoped evidence. Gemini static spec and Antigravity file placement are not native execution. Unrun tests are not green. This rehearsal covers only Linux and does not close dependency-lock/transitive SBOM or cross-OS reproducibility. |
| Publish + verify | New, separately reviewed default-branch workflow, explicitly dispatched for the approved target (or an equivalent authorized release API). No PR, push, schedule, or automatically activating the publisher via an untrusted artifact. Protected environment requires the designated maintainer's review. Build/test jobs get only `contents: read`; only the final isolated publish job gets `contents: write`. |

Publication design: check out steps that run code only in the read-only proof
job. Use an approved control ref and hard-code or allowlist the one target.
The publisher takes only earlier in-run verified, digest-bound artifacts and
a confirmed approval, not arbitrary paths, ref, manifest, branch input or
external run IDs. In the isolated publish job do not execute the wheel,
ZIP contents, PR code, external scripts or unpinned actions. An existing tag
must resolve to the exact target or block. Never move an existing tag, overwrite
a published asset, promote as latest/stable or auto-update downstream repos.
Use a draft prerelease to attach every approved asset; verify GitHub's uploaded
hashes before publishing, prefer immutable releases, then verify the
public tag, prerelease status, assets and consumer instructions.

## Access boundary

- Connector code PR/merge/rerun access alone is not Actions dispatch,
  workflow-edit permission, contents-level release publication or hosted shell
  access. Do not attempt a workaround with credentials.
- GitHub documents [Actions write for dispatch](https://docs.github.com/en/rest/actions/workflows),
  [Workflows permission for Actions files](https://docs.github.com/en/apps/creating-github-apps/registering-a-github-app/choosing-permissions-for-a-github-app),
  and [job-scoped release permission](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax).
  If no authorized surface supports installing or dispatching the approved
  workflow, the hosted step remains blocked; the local receipt doesn't publish.
- Use [Actions artifact metadata](https://docs.github.com/en/rest/actions/artifacts)
  and [immutable release attestations](https://docs.github.com/en/code-security/concepts/supply-chain-security/immutable-releases)
  as separate proofs. Artifact rehearsal is not a GitHub Release receipt.
