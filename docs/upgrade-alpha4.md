# Upgrading an existing project from alpha.3 to alpha.4

> **Historical guide (alpha.4 only).** For the current release follow the
> [installation and upgrade guide](upgrade.md) instead. Do not mix files of different releases.

Two different things change: **the CLI** installed in a Python environment, then
**the pinned Runtime** in each project you choose to update. Do not try the new
Runtime with an older CLI. Never bypass a failed trust check.

## 1. Verify the bundle and install the new CLI

Use the official bundle for the intended commit, or the corresponding verified
maintainer build. Do not substitute GitHub’s automatic source archive for the
consumer ZIP. Obtain `SHA256SUMS.txt` from the trusted release channel and check
its provenance independently. Hashes copied from an untrusted download alone
are not proof of origin. In a fresh shell in the bundle directory (Bash, Python
3.11+, POSIX paths), use an unused virtual environment outside the target repo:

```bash
set -e
WHEEL=uxui_engineering-4.0.0a4-py3-none-any.whl
ZIP=uxui-engineering-4.0.0-alpha.4-consumer.zip
SHA256="$(python3 - "$WHEEL" "$ZIP" <<'PY'
from hashlib import sha256
from pathlib import Path
import sys

rows = Path("SHA256SUMS.txt").read_text(encoding="utf-8").splitlines()
for name in sys.argv[1:]:
    records = [line.split("  ", 1)[0] for line in rows if line.endswith("  " + name)]
    if records != [sha256(Path(name).read_bytes()).hexdigest()]:
        raise SystemExit("Missing, duplicate or invalid checksum: " + name)
print(records[0])
PY
)"
ENV="$HOME/.venvs/uxui-alpha4"
test ! -e "$ENV" || { echo "Choose a new environment path"; exit 1; }
python3 -m venv "$ENV"
"$ENV/bin/python" -m pip install "./$WHEEL"
UXUI="$ENV/bin/uxui"
export UXUI_BIN="$UXUI"
"$UXUI" --version
"$UXUI" verify --package --json
```

Keep the same shell open. On Windows use the environment's `Scripts` executables.
A project with `agentIntegration.channel` set to `stable` rejects this prerelease.
Use only for projects already approved for the preview channel. The update
command has no channel override; do not weaken policy to force it through.
The installer needs access to approved dependency sources. Set `UXUI_BIN` or `PATH` in the Host environment as well. Point any separately
configured MCP server at the new executable and restart it before checking MCP.

## 2. Preview, then decide

Back up customer files and use a clean working tree. Substitute the project path;
repeat per project. Stop on unexpected drift, collisions, version or trust errors.

```bash
PROJECT=/absolute/path/to/your-project
"$UXUI" status --project "$PROJECT" --json
```

If already at the target with `pinMatch` true and no managed drift, skip the
update. Reapplying can rotate the backup slot. Otherwise preview the plan:

```bash
"$UXUI" update --project "$PROJECT" --to 4.0.0-alpha.4 \
  --artifact "$ZIP" --sha256 "$SHA256" --dry-run --json
```

Inspect managed paths, adapter projections and instruction blocks. Do not apply
if the plan is unexpected. An approved update is a separate action:

```bash
"$UXUI" update --project "$PROJECT" --to 4.0.0-alpha.4 \
  --artifact "$ZIP" --sha256 "$SHA256" --apply --json
"$UXUI" status --project "$PROJECT" --json
"$UXUI" context --project "$PROJECT" --task audit --json
"$UXUI" doctor --project "$PROJECT" --json
```

Confirm the new pin, no unexpected changes to local configuration, brand,
exceptions or user-authored text, and the five `ARC-` rules. A missing optional
Host must be resolved for that Host before claiming it works. Re-run the normal
project checks and compare with the pre-upgrade baseline. No static check
automatically certifies frontend architecture.

## 3. Recovery (only if needed)

Keep the new CLI. Preview restoration to the retained alpha.3 slot:

```bash
"$UXUI" rollback --project "$PROJECT" --to 4.0.0-alpha.3 --dry-run --json
```

Only after checking the plan, replace `--dry-run` with `--apply`. Check status,
doctor and project files again. If the backup is absent or customer changes
conflict, stop and reconcile with the backup instead of overwriting changes.
