"""Audit regression TP-04 (`proof: baseline-cli`, FR-17, AD-15): `release build --version X` never ships a
Release whose artifacts carry two versions.

TP-04 (audit `tests-ci-packaging.md`): alpha.1 `uxui release build --version 9.9.9` stamps `MANIFEST.json`,
`rule-index.json` and `tools/common.py` with 9.9.9, but the adapter manifests and `tokens/tokens.bundle.json`
keep the version of the code. The fix (Story 1.5, AD-15): a version other than the declared one is refused before
anything is written (`RELEASE_VERSION_MISMATCH`, exit 2), so no partly stamped Release can exist.

Calls the CLI only through `tests.ledger.cli.run_cli` with alpha.1 commands and flags (`--version`,
`release build --out --version --json`) and imports nothing from `uxui_cli`: the audit-regression-proof job runs
this file under the alpha.1 interpreter, where it must fail by assertion. Only the version of the code counts as a
leftover, so stale `v3` strings (TP-05, DOC-06) never decide this test.
"""
from __future__ import annotations

import json
import zipfile
from pathlib import Path

from tests.ledger.cli import run_cli
from tests.ledger.constants import finding_marker

# A version no checkout declares: `release build` must either refuse it or stamp it everywhere.
OTHER_VERSION = "9.9.9"
# alpha.1 and R1 exit code of a refused input (`RELEASE_VERSION_MISMATCH`, PRD §3).
EXIT_INVALID = 2
VERSION_KEY = "version"


def _code_version(tmp_path: Path) -> str:
    shown = run_cli("--version", cwd=tmp_path)
    assert shown.returncode == 0, shown.stderr
    return shown.stdout.split()[-1]


def _members_keeping(zip_path: Path, code_version: str) -> list[str]:
    """JSON members of one Release ZIP whose top-level `version` is still the code's version."""
    kept: list[str] = []
    with zipfile.ZipFile(zip_path) as zf:
        for name in zf.namelist():
            if not name.endswith(".json"):
                continue
            try:
                data = json.loads(zf.read(name).decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                continue  # not a manifest; the version checklist test reads the rest
            if isinstance(data, dict) and data.get(VERSION_KEY) == code_version:
                kept.append(f"{zip_path.name}!{name}: {VERSION_KEY} {code_version}")
    return kept


def test_TP_04_release_build_with_another_version_never_ships_two_versions(tmp_path: Path) -> None:
    code_version = _code_version(tmp_path)
    assert code_version != OTHER_VERSION
    out = tmp_path / "release"
    built = run_cli("release", "build", "--version", OTHER_VERSION, "--out", str(out), "--json", cwd=tmp_path)
    if built.returncode != 0:
        # The fixed CLI refuses the version as bad input and writes nothing.
        assert built.returncode == EXIT_INVALID and not out.exists(), "\n".join(
            [finding_marker("TP-04"), f"exit {built.returncode}, output exists: {out.exists()}", built.stdout + built.stderr])
        return
    kept = [line for z in sorted(out.glob("*.zip")) for line in _members_keeping(z, code_version)]
    assert kept == [], "\n".join([finding_marker("TP-04"), f"release build --version {OTHER_VERSION} kept the code version:", *kept])
