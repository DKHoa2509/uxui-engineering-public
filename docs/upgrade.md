# Install or update UXUI Engineering 4.0.0-alpha.6

Install the **CLI** once. Then initialize **new** projects or update the pinned
**Runtime** of each **existing** project separately. You do not need a source
checkout, a release build or a new baseline.

## 1. Install the matching CLI first

Use the [official v4.0.0-alpha.6 prerelease](https://github.com/DKHoa2509/uxui-engineering-public/releases/tag/v4.0.0-alpha.6).
Download the wheel and consumer ZIP named below, plus `SHA256SUMS.txt`, from
**that same release**. Do not use GitHub's automatic source ZIP. Confirm both
expected hashes against the approved release before continuing. A checksum
file from an untrusted mirror is not proof of origin.

Run these blocks separately in a fresh Bash shell in the download directory
(Python 3.11+, POSIX paths). Keep that shell open. Use a new environment
outside the project and approved dependency sources.

```bash
set -e
TARGET=4.0.0-alpha.6
WHEEL=uxui_engineering-4.0.0a6-py3-none-any.whl
ZIP=uxui-engineering-$TARGET-consumer.zip
SHA256="$(python3 - "$WHEEL" "$ZIP" <<'PY'
from hashlib import sha256
from pathlib import Path
import sys

lines = Path("SHA256SUMS.txt").read_text(encoding="utf-8").splitlines()
for name in sys.argv[1:]:
    hashes = [row.split("  ", 1)[0] for row in lines if row.endswith("  " + name)]
    if hashes != [sha256(Path(name).read_bytes()).hexdigest()]:
        raise SystemExit(f"Missing, duplicate or invalid checksum: {name}")
print(hashes[0])  # the consumer ZIP, checked last
PY
)"
ENV="$HOME/.venvs/uxui-$TARGET"
test ! -e "$ENV" || { echo "Choose a new environment path"; exit 1; }
python3 -m venv "$ENV"
"$ENV/bin/python" -m pip install "./$WHEEL"
UXUI="$ENV/bin/uxui"
export UXUI_BIN="$UXUI"
test "$("$UXUI" --version)" = "uxui $TARGET"
"$UXUI" verify --package --json
set +e
```

Require package `PASS`. Set the Host's `UXUI_BIN` or `PATH` to use this CLI;
repoint and restart any configured MCP server. Keep older environments separate.
For another project reuse this verified installation, not an older CLI.

## 2. Choose one path per project

Work from a clean tree with an independent backup. Substitute the absolute
project root. This alpha is for approved preview projects. A pre-existing
`design.config.json` controls `agentIntegration.channel` and Hosts: `stable`
rejects prereleases. Do not override trust or change policy to force an update.

```bash
PROJECT=/absolute/path/to/your-project
"$UXUI" status --project "$PROJECT" --json
```

**New project only** (no existing UXUI config or lock): preview initialization.
Review the detected settings, Hosts and files. Only then rerun this command with
`--apply` **instead of** `--dry-run`, and go to step 3.

```bash
"$UXUI" init --project "$PROJECT" --channel preview --dry-run --json
```

**Existing installation:** confirm `projectRoot`, `initialized: true`, `pinMatch: true`,
no incomplete transaction and empty `managedDrift.modified` and `managedDrift.missing`.
Record `installedVersion` as the prior version. If already at the target, skip
the update: reapplying can rotate backups. If newer, inconsistent or untrusted,
stop and reconcile instead. Otherwise preview:

```bash
"$UXUI" update --project "$PROJECT" --to "$TARGET" --artifact "$ZIP" \
  --sha256 "$SHA256" --dry-run --json
```

Check `fromVersion`, `toVersion`, managed writes, deletions, skill projections
and instruction changes. Stop on unexpected changes or errors. Only after
review, with the same project and verified files:

```bash
"$UXUI" update --project "$PROJECT" --to "$TARGET" --artifact "$ZIP" \
  --sha256 "$SHA256" --apply --json
```

## 3. Verify the result

```bash
"$UXUI" status --project "$PROJECT" --json
"$UXUI" doctor --project "$PROJECT" --json
"$UXUI" context --project "$PROJECT" --task audit --json
"$UXUI" verify --project "$PROJECT" --scope full --json
```

Confirm the intended `installedVersion`, matching pin, clean managed files
and expected Hosts. Review project findings and compare the diff with your
backup, including custom text, config and token exports. A package check does
not certify project or Host behavior. Resolve any failures before proceeding.

## Recovery only

Keep the new CLI. Match the recorded prior version to the `version` in a
retained `.uxui/transactions/backups/<slot>/meta.json` **in this project**.
Use that full version, not a directory name or an arbitrary older release.

```bash
read -r -p 'Retained prior version: ' PRIOR
"$UXUI" rollback --project "$PROJECT" --to "$PRIOR" --dry-run --json
```

The preview checks slot integrity. Inspect the target, file changes, exports
and `configDiff`: rollback keeps the current config. If the slot is missing,
invalid or conflicts with local edits, stop and reconcile with your separate
backup. Only after review, replace `--dry-run` with `--apply` and repeat step 3
for the restored pin.

**Scope of the direct upgrade check.** Two generated projects (Next.js
`landing-content` and Vite `saas-erp-crm`) went from a locally built,
catalog-trusted [alpha.3 pilot](https://github.com/DKHoa2509/uxui-engineering-public/commit/39f90254783b71681509bc3da743abca681ae501)
to the published alpha.6 and back. This was not a published alpha.3 package
or a test of existing customer repositories.

**Token export conflict:** That older slot refused a new Clarity export.
Preserve your files and check the original preset, format and output directory.
Only if a compatible preset is intended, preview `uxui tokens export` with
those explicit settings and `--dry-run`. Review before applying and preview
rollback again. The pilot used `--preset default`; do not assume it is yours.
