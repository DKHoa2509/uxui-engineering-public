"""Reproducible release bundle: source, thin consumer, host adapter ZIPs, SBOM, SHA256SUMS (FR-10, D-01..D-06).

Moved from `uxui_cli/release_builder.py` (Story 1.2c); output bytes are unchanged.
"""
from __future__ import annotations

import shutil
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from uxui_cli.kernel import (
    PRODUCT_NAME,
    RUNTIME_API_VERSION,
    VERSION,
    InvalidError,
    now_utc,
    require,
    semver_channel,
    sha256_file,
    write_json,
    write_text,
)
from uxui_cli.hosts import LAUNCHER_EXECUTABLES

from .distribution import iter_repo_files, populate_distribution
from .payload import build_runtime_tree
from .wheel import check_wheel_name, require_wheel_from_tree

# Fixed ZIP entry timestamp so two builds of the same tree are byte-identical (D-01).
FIXED_ZIP_DATE = (2026, 12, 9, 0, 0, 0)
# `SOURCE_DATE_EPOCH` of the release wheel build (Story 1.9b): the same date, so two wheel builds of one
# commit are byte-identical (setuptools stamps every wheel entry with it).
WHEEL_SOURCE_DATE_EPOCH = int(datetime(*FIXED_ZIP_DATE, tzinfo=timezone.utc).timestamp())
# Hosts whose canonical `adapters/<host>` directory is packaged as its own ZIP when present.
ADAPTER_HOSTS = ("claude", "codex", "gemini", "mcp")  # Story 8.9: no Antigravity adapter
# Story 8.6: the adapter whose launchers (`hosts.LAUNCHER_EXECUTABLES`) are stored executable in its ZIP.
LAUNCHER_ADAPTER_HOST = "claude"
ZIP_FILE_MODE, ZIP_EXEC_MODE = 0o100644, 0o100755
# Placeholder commit when the caller has no git checkout (alpha.1 default).
NO_COMMIT_SHA = "0000000"


def zip_deterministic(tree_root: Path, out_zip: Path, *, prefix: str, executables: tuple[str, ...] = ()) -> str:
    """Produce a byte-identical deterministic ZIP from tree_root (D-01); `executables` (paths relative to tree_root)
    get mode 755, every other entry 644."""
    root = Path(tree_root).resolve()
    out = Path(out_zip).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for p in iter_repo_files(root):
            rel = p.relative_to(root).as_posix()
            arcname = f"{prefix}/{rel}"
            zi = zipfile.ZipInfo(arcname, FIXED_ZIP_DATE)
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = (ZIP_EXEC_MODE if rel in executables else ZIP_FILE_MODE) << 16
            zf.writestr(zi, p.read_bytes(), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    with zipfile.ZipFile(out, "r") as zf:
        require(zf.testzip() is None, f"ZIP integrity check failed: {out}")
    return sha256_file(out)


def build_sbom(version: str) -> dict[str, Any]:
    """Minimal deterministic CycloneDX 1.5 SBOM of pinned runtime dependencies."""
    return {
        "bomFormat": "CycloneDX",
        "specVersion": "1.5",
        "version": 1,
        "metadata": {
            "component": {
                "type": "application",
                "name": PRODUCT_NAME,
                "version": version,
            }
        },
        "components": [
            {"type": "library", "name": "tinycss2", "version": "1.5.1", "purl": "pkg:pypi/tinycss2@1.5.1"},
            {"type": "library", "name": "tree-sitter", "version": "0.27.0", "purl": "pkg:pypi/tree-sitter@0.27.0"},
            {"type": "library", "name": "tree-sitter-typescript", "version": "0.23.2",
             "purl": "pkg:pypi/tree-sitter-typescript@0.23.2"},
            {"type": "library", "name": "jsonschema", "version": "4.26.0", "purl": "pkg:pypi/jsonschema@4.26.0"},
            {"type": "library", "name": "markdown-it-py", "version": "4.2.0", "purl": "pkg:pypi/markdown-it-py@4.2.0"},
            {"type": "library", "name": "defusedxml", "version": "0.7.1", "purl": "pkg:pypi/defusedxml@0.7.1"},
            {"type": "library", "name": "pyyaml", "version": "6.0.2", "purl": "pkg:pypi/pyyaml@6.0.2"},
        ],
    }


def check_release_version(version: str, *, declared: str = VERSION) -> None:
    """`uxui release build --version X` builds only the declared version (AD-15, Story 1.5).

    Raised before anything is written, so the output directory is never created.
    """
    if version != declared:
        raise InvalidError(
            f"Release version {version} differs from the declared version {declared} "
            "(uxui_cli/kernel/version.py); change VERSION, re-run the generators and commit first",
            reason_code="RELEASE_VERSION_MISMATCH",
        )


def build_release_bundle(
    source_root: Path,
    out_dir: Path,
    *,
    version: str = VERSION,
    commit_sha: str = NO_COMMIT_SHA,
    channel: str | None = None,
    wheel: Path | None = None,
) -> dict[str, Any]:
    """Build deterministic source, thin consumer, host adapter ZIPs, SBOM, release-manifest.json & SHA256SUMS.txt.

    `channel` overrides the channel derived from `version` (`dev` for an `--allow-dirty` build, Story 1.8).
    `wheel` (Story 1.9b) is a wheel built from the same source tree; it is checked file by file against
    `source_root` and its Runtime tree, then copied into the bundle and listed like the ZIPs.
    """
    wheel_path = check_wheel_name(wheel, version) if wheel is not None else None
    out = Path(out_dir).resolve()
    require(not out.exists(), f"Release output directory already exists: {out}")
    out.mkdir(parents=True, exist_ok=True)
    staging = out / "_staging"
    # MV-19: a failure at any step after `_staging` exists must not leave it behind.
    try:
        src_tree = populate_distribution(source_root, staging / "source", kind="source", version=version)
        # The consumer ZIP holds the Runtime tree made by the one payload generator (AD-3, Story 1.6a).
        con_tree = build_runtime_tree(source_root, staging / "consumer", version=version)
        if wheel_path is not None:
            require_wheel_from_tree(wheel_path, source_root, con_tree, version)

        artifacts: dict[str, dict[str, Any]] = {}
        src_zip = out / f"{PRODUCT_NAME}-{version}-source.zip"
        con_zip = out / f"{PRODUCT_NAME}-{version}-consumer.zip"
        src_sha = zip_deterministic(src_tree, src_zip, prefix=f"{PRODUCT_NAME}-{version}-source")
        con_sha = zip_deterministic(con_tree, con_zip, prefix=f"{PRODUCT_NAME}-{version}-consumer")

        artifacts[src_zip.name] = {
            "kind": "source",
            "sha256": src_sha,
            "bytes": src_zip.stat().st_size,
            "manifestSha256": sha256_file(src_tree / "MANIFEST.json"),
        }
        artifacts[con_zip.name] = {
            "kind": "consumer",
            "sha256": con_sha,
            "bytes": con_zip.stat().st_size,
            "manifestSha256": sha256_file(con_tree / "MANIFEST.json"),
        }

        # Optional per-host adapter packages (generated from canonical adapters/)
        for host in ADAPTER_HOSTS:
            hdir = Path(source_root) / "adapters" / host
            if hdir.is_dir():
                hzip = out / f"{PRODUCT_NAME}-{version}-adapter-{host}.zip"
                execs = LAUNCHER_EXECUTABLES if host == LAUNCHER_ADAPTER_HOST else ()
                hsha = zip_deterministic(hdir, hzip, prefix=f"{PRODUCT_NAME}-{version}-adapter-{host}", executables=execs)
                artifacts[hzip.name] = {"kind": f"adapter-{host}", "sha256": hsha, "bytes": hzip.stat().st_size}

        if wheel_path is not None:
            wheel_out = out / wheel_path.name
            shutil.copyfile(wheel_path, wheel_out)
            artifacts[wheel_out.name] = {"kind": "wheel", "sha256": sha256_file(wheel_out), "bytes": wheel_out.stat().st_size}

        sbom_path = out / f"{PRODUCT_NAME}-{version}-sbom.cdx.json"
        write_json(sbom_path, build_sbom(version))
        artifacts[sbom_path.name] = {"kind": "sbom", "sha256": sha256_file(sbom_path), "bytes": sbom_path.stat().st_size}

        manifest = {
            "schemaVersion": 1,
            "product": PRODUCT_NAME,
            "version": version,
            "runtimeApiVersion": RUNTIME_API_VERSION,
            "channel": channel if channel is not None else semver_channel(version),
            "commitSha": commit_sha,
            "artifacts": artifacts,
        }
        manifest_path = out / "release-manifest.json"
        write_json(manifest_path, manifest)

        sums_lines = [f"{meta['sha256']}  {name}" for name, meta in sorted(artifacts.items())]
        sums_lines.append(f"{sha256_file(manifest_path)}  release-manifest.json")
        write_text(out / "SHA256SUMS.txt", "\n".join(sums_lines) + "\n")
    except BaseException:
        # The build created `out` (it did not exist): a failed build leaves no half bundle without SHA256SUMS.
        shutil.rmtree(out, ignore_errors=True)
        raise
    finally:
        shutil.rmtree(staging, ignore_errors=True)
    return {
        "outDir": str(out),
        "version": version,
        "artifacts": artifacts,
        "releaseManifestSha256": sha256_file(manifest_path),
        "consumerZip": str(con_zip),
        "consumerZipSha256": con_sha,
        "consumerManifestSha256": artifacts[con_zip.name]["manifestSha256"],
        "sourceZip": str(src_zip),
        "sourceZipSha256": src_sha,
        "generatedAt": now_utc(),
    }
