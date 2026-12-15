# Proposal: an explicitly public-only alpha release lane

**For review only.** This document changes neither the current release gate
nor eligibility. PR #3 merged source; nothing in this branch authorizes a tag,
release, hosted artifact, change to the trust catalog, or deployment. No private
history or credentials are involved.

## Decision and labels

- **Public alpha candidate / public-product verified:** Opt-in GitHub
  prerelease for a precise commit and tested scopes. No stable/latest marker.
  A reviewed public policy change may authorize this lane after the requirements
  below are met. Release notes must state what was and wasn't verified.
- **Historical reproduction:** Independent evidence status. The original
  43 history cases and 46 findings/83 alpha.1 baseline CLI nodes were
  **NOT_REPRODUCED** by this branch. No override should promote that status.
- **Stable/roadmap/compliance:** Out of scope. Requires separately reviewed
  policy, supported-platform/native Host and release milestone evidence,
  and independent release authorization. Passing this lane is not R3
  completion, original alpha.1 equivalence or external certification.

## Evidence on hand

Source is public merge `cbb4ce1ea68f175e192d730f434ad77d321ae824` / tree
`7064b8775424ba1bd7714d5410f17a818a2bde45`; paired comparisons used public
parent `39f90254783b71681509bc3da743abca681ae501` / tree
`07d398da42218ee70e44c2d2599768c0a0ad0433`.

| Public evidence | Scope | Historical meaning |
|---|---|---|
| [Inventory and scoped fixtures](public-evidence-prototype.md) | 104 local named cases: 21 scoped public/synthetic contracts + 83 current CLI nodes; 5 separate map guards | Enumeration keeps all 43 originals and the 46/83 baseline obligation labels. Current green is not alpha.1 negative proof. |
| [Paired CLI/context/verifier](public-paired-cli-verifier.md) | 8 public paired product controls + 2 retired-wrapper refusal controls | The wrapper tests prove bypass refusal now, not the prior wrapper's execution. |
| [Paired Host/package](public-paired-host-package.md) | 8 public comparisons against exact source; shared trusted old pin, ownership conflicts, repeat builds and installable wheels | Generated projections tested, not execution in the four native Host applications. |
| Archival-only | 4: original alpha.1 digest, old 70% footprint ratio, original version-checklist failure, pre-move function-body identity | No public artifact in this run supports those claims. Keep NOT_REPRODUCED. |

Thus the 43 rows have **37 present public-behavior controls, 2 explicit
retirement/refusal controls, and 4 archival-only dispositions** in this
proposal. The existing history list and gate still say what they always did.
Do not convert retirements, fixtures, or unmeasured cases into historical PASS.

### Observed local checksums, not publication receipts

| Exact alpha.4 item | SHA-256 observed on the local public build |
|---|---|
| Runtime digest (trust pin, not a ZIP checksum) | `5e438f10b3f0e2fbec88c06d52be8f2466afe68831419ec2e7f1808af650aab5` |
| Consumer ZIP | `caf238b4e49b107f51fd17859981db9d2941b68c6a503a133fbb0523cbc43417` |
| CLI wheel (POSIX umask 022) | `49ee4ea0cee7a79c114eb5c3c35a750610bd70bfbb8ae32f25545b8c6970de93` |
| Release manifest (includes commit identity) | `4364bde5a43bad2c22f9f52c25c00bc8ba038d067565542d29bc012622c43fdf` |

The paired Host/package check built each anchor twice. These hashes identify
the tested **local** files, not an intent to publish them. Public build inputs,
versions, per-asset hashes and lengths must come from the exact approved hosted
build before any promotion. A modified commit/tree or artifact set requires
rerun and a new attestation; a new Runtime digest must not overwrite an earlier
catalog entry. Use a new version if the Runtime bytes need to change.

## Proposed alpha pass criteria (all required in a subsequent approved policy)

1. **Approve scoped policy in public.** A reviewed policy PR chooses this
   release lane and names supported OS, Hosts and workflows. Bind each of the
   43 rows to reviewed named present evidence, explicit retirement controls
   or archival-only reason. For each of the 46 current findings, preserve
   the 83-node inventory and review the existing positive and exact-reason
   negative controls; add missing public controls where the claim depends on
   one. A recorded old-runtime-shaped synthetic failure may prove a
   modern regression guard, not the original alpha.1 historical assertion.
   Missing, skipped, unapproved retirement, or unexpected outcomes block
   the release's affected claim. Do not relabel an entire proof mode.
2. **Pass all public checks.** Package, docs, wheel package checks,
   generated adapter/runtime drift, trust pin, declared OS/Python matrix and
   hosted install/update/rollback tests run against exactly the reviewed
   commit/tree. Run native Host workflows for any native support claim.
   If not run, leave it unverified and explicitly out of the label, not green.
3. **Build and attest once, verify byte-for-byte.** From clean reviewed Git
   export with pinned build inputs, record repo, commit, tree, version,
   builder/workflow identity and run attempt, Runtime digest, software
   bill of materials, manifest SHA-256, and every filename/size/SHA-256.
   Rebuild independently with the same inputs; if a supported OS build
   differs, resolve or narrow the scope with explicit approval. Verify
   archive provenance and checksums before install and after upload. Never
   promote a floating `main`, generated GitHub source ZIP, or a matching
   filename with a mismatched digest. Protect the tag and don't replace
   published assets under the same tag.
4. **Rehearse recovery before launch.** In a synthetic owned repo, install the
   verified new CLI wheel first, use the independently verified consumer ZIP
   and SHA, then dry run, apply, `status`, `doctor`, and paired pinned
   audit context. Confirm preserved user instructions/config/brand, collision
   and tamper refusal, and a retained prior Runtime. Dry-run and restore that
   exact prior Runtime using the newer trusted CLI; confirm exact app bytes
   and lock/pin. The public alpha.3 parent is the test source, not a claim of an
   existing official alpha.3 GitHub tag. Never automatically update downstream
   repos. If public artifacts don't match, stop the rollout and report the
   observed digests and the verified recovery path.
5. **Release by named approval only.** After the applicable gates, a maintainer
   approves the attested exact artifact set and the notes with tested scopes and
   material limitations. Publish as prerelease only, then download and verify
   the user-facing artifacts and links. Keep legacy history label separate.

**Open before publication:** no reviewed public-only adoption of this lane;
no public artifact publication receipt or attestation captured by this
prototype; no new exact-commit hosted OS/native support claim here.
Two separate gates must not be merged by a wording change. Existing release
policy still applies today.
