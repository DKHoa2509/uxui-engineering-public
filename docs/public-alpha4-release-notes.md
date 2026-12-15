# UXUI Engineering v4.0.0-alpha.4

**Opt-in public prerelease.** This does not replace a stable release or
automatically update existing projects.

- Added five advisory frontend-architecture checks to `uxui-audit`: folder
  ownership, direction of imports, shared UI/component boundaries, layout
  and template choices, and token or styling boundaries.
- English and Vietnamese audit prompts surface the new rules. They are
  manual **SHOULD** guidance, not a new automatic lint gate or mandatory
  folder structure.
- Existing pins, projects and customer instructions stay unchanged until
  you explicitly update.

## Install or upgrade

Verify the wheel and consumer ZIP against the release's `SHA256SUMS.txt`.
Install the new wheel in a separate Python environment, then use the verified
consumer ZIP with `uxui update --dry-run`. Apply only after reviewing the plan.
Use `uxui rollback` to return to your retained pin if needed. Follow the
[upgrade guide at the release source](https://github.com/DKHoa2509/uxui-engineering-public/blob/cbb4ce1ea68f175e192d730f434ad77d321ae824/docs/upgrade-alpha4.md).
Do not use GitHub's automatically generated source archive as a consumer ZIP.

## What was tested

On the exact public release source, [GitHub Verify](https://github.com/DKHoa2509/uxui-engineering-public/actions/runs/49595505999/attempts/2)
passed 13 jobs across Ubuntu, macOS and Windows with Python 3.11 and 3.13,
including browser and negative regression cases. The [exact-artifact Linux
rehearsal](https://github.com/DKHoa2509/uxui-engineering-public/actions/runs/49626046568)
checked clean wheel installation, same-pin behavior, update previews,
rejection of bad checksums and edited managed files, and rollback preserving
customer files.

Historical private alpha.1 proofs were **not reproduced**. This release does
not claim full R3, identical build outputs across operating systems or native
integration coverage beyond the published evidence.
