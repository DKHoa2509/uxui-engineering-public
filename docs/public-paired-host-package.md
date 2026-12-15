# Public paired Host and package evidence (research only)

`python tools/demo_public_host_package.py` runs in an existing dev environment on
POSIX. It needs `uv`, `build==1.2.2`, `setuptools==80.9.0`, and the existing
project dependencies. Both commits and Git trees come from the locally available
public repository, fetched into separate temporary repositories with no remotes.
No standalone release, dependency install from the network, or native Host app
is involved. The fixtures and locally built binaries are deleted on exit.

| Public observation | What was compared |
|---|---|
| Host config and projections | The four Host tables, defaults, schema acceptance/refusal, managed body and paths/content hashes of one shared alpha.3 Runtime. |
| Host generators | Each public commit regenerates its exact tracked bytes. With version stamps masked, the only cross-version differences are the audit Skill and its Claude, Codex and Gemini copies. Antigravity's project projection is tested via shared `.agents/skills`. |
| All-Host initialization | Both CLIs preview and apply the same checksum-checked alpha.3 consumer ZIP without adding trust exceptions. Compare managed file hashes, pin and customer instructions. Ownership collision, malformed block and edited managed-file controls must refuse with the exact code and leave every file unchanged. |
| Package and status | Identical uninitialized consumer status. Package reports match apart from the reviewed five new SHOULD rules and docs/link counts; everything else remains compared. |
| Maintainer wrapper | `tools/verify.py --mode package` reports exactly the same result as `uxui verify --package` on each anchored source. |
| Release build surface | Build both public trees twice under same POSIX umask (including actual wheels), verify per-file and manifest checksums, compare non-content manifest fields, then install each verified wheel into an isolated import target with no dependency fetch. No alpha.3 artifact hash is expected to equal alpha.4 across different inputs. |
| Identical-input builder | Feed both public builder implementations the exact same alpha.3 source, version and commit; compare full output path/digest maps including SHA256SUMS. |
| Init preview and skill catalog | Exact old pin plan and no writes for both CLIs. Catalog contents remain equal after the version stamp and the specific reviewed audit-description change. |

Not a substitute for historical alpha.1 or story-parent execution; the original
history and historical failure proofs remain NOT_REPRODUCED. Not a substitute
for native Claude/Codex/Gemini/Antigravity execution, OS matrix, artifact hosting
or review. Output describes these fixture inputs only and does not enter a
ledger, eligibility assessment, or publication workflow.
