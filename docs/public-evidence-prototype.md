# Public-only release evidence prototype (non-binding)

This is an inventory and an optional local demo, **not a release gate**. No
workflow, ledger status, history marker, trust pin or released content changed.
Do not pass the output to `tests.ledger.gate` as baseline evidence.

## Exact scope

- Source: merged public PR #3 at `cbb4ce1ea68f175e192d730f434ad77d321ae824`
  (tree `7064b8775424ba1bd7714d5410f17a818a2bde45`).
- **43 history cases**, every exact node ID in
  [history_parity_ids.txt](../tests/history_parity_ids.txt), each classified in
  [the review map](public-history-evidence.tsv). **46 closed baseline-cli findings
  / 83 distinct tests**, resolved from the exact [ledger](../tests/audit-regression-ledger.json).
- All original history and baseline claims remain **NOT_REPRODUCED** in this
  prototype, even if every selected public test passes.

| Map class | Count | What it can show |
|---|---:|---|
| `SYNTHETIC_LEGACY_BEHAVIOR` | 12 | Known legacy lock, managed instructions, skill folders or scanner states yield the same scoped outcome on fixtures. Not a reconstruction of the old install. |
| `CURRENT_PUBLIC_CONTRACT` | 8 | Current MCP/tokens behavior for both installed and uninstalled reference consumers. Not old-versus-new equality. |
| `PUBLIC_ANCESTOR_SNAPSHOT` | 1 | Existing fingerprints of the 127 public Rules and metadata preserve their content/levels. Not older private parity. |
| `UNRESOLVED` | 22 | No proposed replacement in this demo. The map states the exact gap. |

The 83 baseline nodes, when run, test the **current** CLI only. The original
proof additionally required the exact historical CLI to fail at the finding's
own assertion, not because setup failed or the flag was rejected. Neither a
new synthetic failure nor a passing test now proves that.

## Practical disposition of the 22 unresolved history nodes

The later [CLI/verifier paired probe](public-paired-cli-verifier.md) exercises
ten of the forward-product controls below. The inventory and original proof
statuses remain unchanged.

All 22 original claims remain **NOT_REPRODUCED**. This table separates four
historical-only assertions from 18 where a paired public fixture could preserve
the product contract. Existing current-only tests can help compose those fixtures;
their presence alone is not an old-versus-new comparison.

| Group | Nodes | Smallest honest next step |
|---|---:|---|
| Historical-only: original alpha.1 Runtime digest, historical 70% size ratio, checklist failure on that original baseline tree, and pre-move lifecycle function-body identity | 4 | Archive as not reproducible from the public repository. To prove the original claims, require the corresponding independently verified historical artifacts/source and signed measurements. For forward releases, measure an absolute bundle budget, verify the public trust catalog, and exercise a knowingly wrong public version stamp; label these as new claims. |
| CLI/help and context/status/doctor/rules | 6 | Pin the public parent source at `39f90254783b71681509bc3da743abca681ae501`. Run both CLIs against identical marketing/enterprise repos before and after init, with the same supported inputs; assert exit, JSON contract, mandatory floor and skill behavior. Allow only volatile fields and explicitly reviewed ARC deltas. Where old CLI rejects the new pin by design, assert that as its own case, not as comparable output. |
| Verifier CLI and wrapper | 4 | Replay existing public enterprise/marketing CSS and JSX fixtures through prior and current CLI, with a known failing negative fixture and known clean positive fixture. Compare exact issue IDs, severity, locations, exit/result envelopes and the wrapper boundary. Fail on missing evidence, not just changed count. |
| Host config, generators and all-host initialization | 3 | Build generated projections from the pinned public parent and candidate; compare ordered path/content hashes for all four Hosts. Use one shared pinned Runtime when testing only the config/Host API, and separately verify intentional generated changes and preservation of customer instructions. Include ambiguous or edited managed entries that must refuse rather than overwrite. |
| Earlier CLI/package split, builder outputs and hashes | 5 | From exact public Git trees, run status, package verify, init dry-run and skill listing on identical consumers. Record fixed assembly inputs, twice-build artifacts from the public tree, compare manifest/checksums for identical inputs, then smoke installed older and current CLI/wheel. Do not compare hashes across different commit inputs as though they must match. |

The 18 forward-contract comparisons would use actual public source bytes and
observed outputs, not simulated historical IDs. Suitable public artifacts still
need independent commit/hash and scope checks before use.

## Run without credentials

Use the project's already prepared Python dev environment. Run from this source
checkout; the tool transfers only Git objects reachable from the exact local
public commit into a disposable repo without remotes, validates its tree, and
checks the current CLI source path. Optional demo outputs are disposable:

```bash
python tools/demo_public_evidence.py > /tmp/uxui-public-inventory.json
python tools/demo_public_evidence.py --run > /tmp/uxui-public-demo.json
```

Choose a short scratch path with no `.git` marker in its ancestors, even an
invalid marker. The public CLI source and consumer test paths stay isolated
from one another. If the system temp directory is unsuitable, pass
`--scratch-parent /path/to/existing/non-git-directory` to both commands.

The demo runs the exact 21 linked fixture IDs and 83 CLI node IDs. Missing,
skipped, unexpected or failed evidence cannot produce a complete public
observation. This is local Linux evidence only, not a hosted run or
authorization, and not release-, OS-, Host-, or historical-grade by itself.

## Decision before any future public-only release

**Strict historical equivalence:** Keep the current condition. Refuse promotion
until real historically bound evidence exists. A public archive or fixture can
substitute for original execution only if it verifiably preserves the exact
source/artifact, inputs, test semantics and provenance required by that claim.
Alpha.1 runtime size, old-build artifact hashes and original CLI failure records
cannot be inferred from current outputs.

**Public-only prerelease:** A separate reviewed policy change can define a
product gate based on fully public, reproducible evidence without claiming
historical reproduction. Map every obligation to an independently reviewed
public behavioral contract, independently provenance-bound unreproducible
history, or a named outstanding blocker. For future claims, compare against
verified source or the last immutable public tag, artifact and manifest at exact
commits, not a floating main. Negative fixtures must fail for the precise expected
reason, and prove the viable positive path too. Never convert a missing case
into green or reclassify the existing ledger to make release pass.

Before any public-only promotion, prove update/rollback/no-change/conflict and
previous public CLI/MCP/adapter behavior, lock and verify dependencies, run the
declared host matrix, bind results and built artifacts to the exact reviewed
Git tree, and keep the historical limitation visible. The two lanes must be
reported separately. This prototype does not change either publication policy.
