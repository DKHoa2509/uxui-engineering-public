"""Build a fake alpha.1-format consumer Release artifact for `baseline-cli` tests (Story 1.1).

Standard library only; imports neither `uxui_cli` nor `tools/`. Layout matches
`tools/release.py` at a1e18fb: one top directory holding the data tree plus `MANIFEST.json`
`{"version", "kind": "consumer", "files": {posix path: sha256}}`. Output is byte-identical for
the same input: fixed entry timestamp and mode, sorted entry order, stored (uncompressed)
entries so the bytes do not depend on the zlib build.
"""
from __future__ import annotations

import hashlib
import json
import zipfile
from pathlib import Path

FAKE_CONSUMER_ROOT = Path(__file__).resolve().parent / "fake-consumer"
# Same fixed timestamp tools/release.py uses at a1e18fb, so entries never carry build time.
FIXED_ZIP_DATE = (2026, 12, 7, 0, 0, 0)
# Regular file, rw-r--r-- (as tools/release.py); the high 16 bits of external_attr hold st_mode.
REGULAR_FILE_MODE = 0o100644
# Files a checkout or editor may leave in the data tree; never part of the artifact.
_SKIP_NAMES = frozenset({".DS_Store", "__pycache__"})


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _tree_files(root: Path) -> dict[str, bytes]:
    out: dict[str, bytes] = {}
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root)
        if any(part in _SKIP_NAMES for part in rel.parts) or not path.is_file():
            continue
        if path.is_symlink():
            raise ValueError(f"symlink in fake consumer tree: {rel}")
        out[rel.as_posix()] = path.read_bytes()
    return out


def build_manifest(files: dict[str, bytes], version: str) -> dict[str, object]:
    return {"version": version, "kind": "consumer", "files": {p: _sha256(b) for p, b in sorted(files.items())}}


def _zip_entry(name: str) -> zipfile.ZipInfo:
    info = zipfile.ZipInfo(name, FIXED_ZIP_DATE)
    info.compress_type = zipfile.ZIP_STORED
    info.external_attr = REGULAR_FILE_MODE << 16
    info.create_system = 3  # Unix, so external_attr mode bits are read the same on every OS.
    return info


def build_fake_consumer_zip(out_dir: Path, version: str, *, source: Path = FAKE_CONSUMER_ROOT) -> tuple[Path, str]:
    """Write `uxui-engineering-<version>-consumer.zip` into out_dir; return (zip path, SHA-256)."""
    files = _tree_files(Path(source))
    manifest = json.dumps(build_manifest(files, version), ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    files["MANIFEST.json"] = manifest.encode("utf-8")
    top = f"uxui-engineering-{version}-consumer"
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    zip_path = out / f"{top}.zip"
    with zipfile.ZipFile(zip_path, "w") as zf:
        for rel in sorted(files):
            zf.writestr(_zip_entry(f"{top}/{rel}"), files[rel])
    return zip_path, _sha256(zip_path.read_bytes())


# Root descriptor of a consumer tree; the AD-20 digest is computed from its `version` and `files`.
DESCRIPTOR_NAME = "MANIFEST.json"


def runtime_digest_of_manifest(manifest: dict[str, object]) -> str:
    """AD-20 Runtime digest (Story 2.10b): SHA-256 of `{files, version}` serialised with sorted keys, indent 2, LF.

    Defined here again with the standard library only (no `frameworkdata` import, so it runs on a1e18fb);
    `tests/test_frameworkdata_trust.py` checks it equals `frameworkdata.runtime_digest` on the same ZIP.
    """
    files = manifest["files"]
    if not isinstance(files, dict):
        raise ValueError("MANIFEST.json files is not an object")
    canonical = {"files": dict(sorted(files.items())), "version": manifest["version"]}
    return _sha256((json.dumps(canonical, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8"))


def zip_runtime(zip_path: Path) -> tuple[str, str]:
    """(version, AD-20 Runtime digest) of a consumer ZIP, read from its one top-level `MANIFEST.json`."""
    with zipfile.ZipFile(zip_path) as zf:
        names = [n for n in zf.namelist() if n.count("/") == 1 and n.endswith("/" + DESCRIPTOR_NAME)]
        if len(names) != 1:
            raise ValueError(f"{zip_path}: expected one top-level {DESCRIPTOR_NAME}, found {len(names)}")
        manifest = json.loads(zf.read(names[0]).decode("utf-8"))
    if not isinstance(manifest, dict):
        raise ValueError(f"{zip_path}: {DESCRIPTOR_NAME} is not an object")
    return str(manifest["version"]), runtime_digest_of_manifest(manifest)
