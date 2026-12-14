#!/usr/bin/env python3
"""CI parity check (Story 1.6a, AD-3): the consumer ZIP and `uxui_cli/_data/runtime` carry one Runtime.

Build the release bundle into a temporary directory, extract the consumer ZIP, and compare the
Runtime digest of the extracted tree with the digest of `_data/runtime`, both computed by
`frameworkdata`. Run on a clean working tree after `tools/build_runtime_payload.py`.

Exit status: 0 = digests equal, 1 = digests differ, 2 = the check could not run.
"""
import json
import sys
import tempfile
import zipfile
from pathlib import Path

from common import ROOT, VERSION, Invalid
from uxui_cli.frameworkdata import DATA_DIR_REL, REBUILD_COMMAND, RUNTIME_DIR_NAME, bundled_runtime_digest, tree_digest
from uxui_cli.kernel import UxuiError
from uxui_cli.release import NO_COMMIT_SHA, build_release_bundle

EXIT_EQUAL, EXIT_DIFFERENT, EXIT_UNUSABLE = 0, 1, 2


def digests(root: Path = ROOT, version: str = VERSION) -> dict[str, str]:
    with tempfile.TemporaryDirectory(prefix="uxui-payload-parity-") as tmp:
        bundle = build_release_bundle(root, Path(tmp) / "release", version=version, commit_sha=NO_COMMIT_SHA)
        con_zip = Path(bundle["consumerZip"])
        extracted = Path(tmp) / "extracted"
        with zipfile.ZipFile(con_zip) as zf:
            zf.extractall(extracted)
        top = extracted / con_zip.stem
        return {"zipDigest": tree_digest(top, version=version), "dataDigest": bundled_runtime_digest()}


def main() -> int:
    try:
        d = digests()
    except (UxuiError, Invalid, OSError, ValueError, zipfile.BadZipFile) as e:
        print("ERROR:", e, file=sys.stderr)
        return EXIT_UNUSABLE
    print(json.dumps(d, indent=2, sort_keys=True))
    if d["zipDigest"] != d["dataDigest"]:
        print(f"FAIL: consumer ZIP Runtime digest differs from {DATA_DIR_REL}/{RUNTIME_DIR_NAME}; "
              f"run {REBUILD_COMMAND} on a clean tree", file=sys.stderr)
        return EXIT_DIFFERENT
    print(f"OK: consumer ZIP and {DATA_DIR_REL}/{RUNTIME_DIR_NAME} carry the same Runtime")
    return EXIT_EQUAL


if __name__ == "__main__":
    sys.exit(main())
