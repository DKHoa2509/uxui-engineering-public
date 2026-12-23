# Install or update UXUI Engineering 4.0.0-alpha.9

Install the **CLI** once. Then initialize **new** projects or update the pinned **Runtime** of each **existing**
project separately. You do not need a source checkout, a release build or a new Baseline.

## 1. Install the matching CLI first

Use the [official v4.0.0-alpha.9 prerelease](https://github.com/DKHoa2509/uxui-engineering-public/releases/tag/v4.0.0-alpha.9).
Download the wheel (`uxui_engineering-*.whl`), the consumer ZIP and `SHA256SUMS.txt` from **that same release** into an
empty directory. Do not use GitHub's automatic source ZIP. A checksum file from an untrusted mirror is not proof of
origin.

Run the blocks in order in one fresh Bash shell in the download directory (Python 3.11+, POSIX paths) and keep that
shell open. Use a new environment outside the project.

```bash
set -e
TARGET=4.0.0-alpha.9
WHEEL="$(ls uxui_engineering-*-py3-none-any.whl)"
ZIP="uxui-engineering-$TARGET-consumer.zip"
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
# A wheel that lists its locked dependencies: install exactly those files. An older wheel has no list.
if "$ENV/bin/python" -I -c 'import sys, zipfile; z = zipfile.ZipFile(sys.argv[1]); n = sys.argv[2]; sys.exit(3) if n not in z.namelist() else open(sys.argv[3], "wb").write(z.read(n))' \
  "$WHEEL" uxui_cli/frameworkdata/runtime-requirements.txt "$ENV/requirements.txt"; then
  "$ENV/bin/python" -m pip install --require-hashes --only-binary :all: -r "$ENV/requirements.txt"
  "$ENV/bin/python" -m pip install --no-deps --no-index "./$WHEEL"
else
  "$ENV/bin/python" -m pip install "./$WHEEL"
fi
UXUI="$ENV/bin/uxui"
export UXUI_BIN="$UXUI"
test "$("$UXUI" --version)" = "uxui $TARGET"
"$UXUI" verify --package --json
set +e
```

Require package `PASS`. Set the Host's `UXUI_BIN` or `PATH` to use this CLI; repoint and restart any configured MCP
server. Keep older environments separate. Reuse this installation for every project, not an older CLI: an older CLI does
not trust a newer Runtime.

**Build provenance (optional).** When the release notes say that the files carry a GitHub attestation, check who built
them before you install: `gh attestation verify "$WHEEL" --repo DKHoa2509/uxui-engineering-public`, and the same for
`"$ZIP"`. A release without one fails that command; its checksums still apply.

## 2. Choose one path per project

Work from a clean tree with an independent backup. Substitute the absolute project root. An existing
`design.config.json` controls `agentIntegration.channel` and the Hosts: the channel `stable` refuses a prerelease. Do not
override trust or change that policy only to force an update.

```bash
PROJECT=/absolute/path/to/your-project
"$UXUI" status --project "$PROJECT" --json
```

**New project** (`initialized: false`): preview, then review the detected settings, Hosts and files. Only then
rerun the command with `--apply` **instead of** `--dry-run`, and go to step 3.

```bash
"$UXUI" init --project "$PROJECT" --channel preview --dry-run --json
```

**Existing installation:** confirm `initialized: true`, `pinMatch: true` and empty `managedDrift.modified` and
`managedDrift.missing`, and record `installedVersion` as the prior version. If it is already the target, skip the update:
applying it again can rotate the rollback backups. If it is newer, inconsistent or untrusted, stop and reconcile first.
Otherwise preview:

```bash
"$UXUI" update --project "$PROJECT" --to "$TARGET" --artifact "$ZIP" \
  --sha256 "$SHA256" --dry-run --json
```

Check `fromVersion`, `toVersion` and the planned writes and deletions. Stop on an unexpected change or an error. Only
after review, with the same project and files:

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

Confirm the `installedVersion`, the matching pin, no managed drift and the expected Hosts. A new version can report
Issues the old one missed: read the [changelog](../CHANGELOG.md) and review them before you update CI. Compare the diff
with your backup, including custom text, config and token exports. A package check does not certify a project or a Host.

**Windows clones.** Git for Windows usually converts line endings (`core.autocrlf=true`). A CLI newer than
4.0.0-alpha.9 accepts such a clone as it is. The Runtime is pinned by its bytes, so with 4.0.0-alpha.9 or older `verify`
stops there with `PIN_MISMATCH`. If someone on the project still uses such a CLI, commit this line in the project's
`.gitattributes`, then clone again:

```gitattributes
vendor/rulebook/** -text
```

## Recovery only

Keep the new CLI. The prior version must be the `version` in a retained `.uxui/transactions/backups/<slot>/meta.json`
**of this project**; use that full version, not a directory name.

```bash
read -r -p 'Retained prior version: ' PRIOR
"$UXUI" rollback --project "$PROJECT" --to "$PRIOR" --dry-run --json
```

The preview checks the backup's integrity. Inspect the target, the file changes and `configDiff`: rollback keeps the
current config. If the backup is missing or invalid, or conflicts with local edits, stop and use your own backup. Only
after review, replace `--dry-run` with `--apply` and repeat step 3 for the restored version.
