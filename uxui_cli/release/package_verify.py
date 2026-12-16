"""Verify gói (FR-10, AD-15): the Framework package checks itself; no subprocess, no `tools/` import.

Moved from alpha.1 `tools/verify.py:package` and its `main` (Story 1.2c). Every function takes the
Framework root as a parameter, so the negative regression suite can point it at an edited copy.
"""
from __future__ import annotations

import re
from collections import Counter
from pathlib import Path
from typing import Any

from uxui_cli.frameworkdata import bundled_runtime, bundled_runtime_dir, check_bundled_payload, runtime_digest
from uxui_cli.kernel import (
    VERSION,
    Status,
    UnavailableError,
    UxuiError,
    env_info,
    exit_code,
    load_source_json,
    new_run_id,
    now_utc,
    platform_info,
    read_text,
    require,
)
from uxui_cli.rules import index
from uxui_cli.tokens import build_outputs, combinations, contrast, get_base, overlays, verify_presets

from .distribution import check_manifest, ships_in, tree_kind
from .docs_check import check_docs
from .payload import check_payload_current

# WCAG 2.2 level A + AA success criteria; the inventory and the worksheet must list each one.
WCAG_CRITERIA_COUNT = 55
PACKAGE_SCOPE = "Package static, declared mode/contrast and documentation only"
# Story 1.7 (AD-3): a wheel install has no Framework source; Verify gói checks the bundled payload.
# Every check of PACKAGE_SCOPE runs on it, documentation links included (the Runtime docs are self-contained).
WHEEL_PACKAGE_SCOPE = "Bundled Runtime payload of a wheel install: Artifact manifest, package static, declared mode/contrast and documentation"
INSTALL_MODE_WHEEL = "wheel"
# alpha.1 status strings of the package report (the space in "NOT RUN" is the alpha.1 spelling).
REPORT_PASS = "PASS"
REPORT_FAIL = "FAIL"
REPORT_NOT_RUN = "NOT RUN"
# Per-check detail kept in the report file but left out of the printed/Envelope result (alpha.1).
DETAIL_KEYS = ("contrastDetail",)


def verify_package(
    root: Path, *, version: str, manifest: bool = False, payload: bool = False
) -> dict[str, Any]:
    """Run every package check under `root`; raise `UxuiError` on the first failure.

    `payload=True` (the CLI, Story 1.6a) also checks the bundled `_data` payload against the generator
    output for `root`; `tools/verify.py` on a copy or a consumer tree has no payload to check.
    """
    # Resolved like alpha.1 `ROOT`: link checks compare against resolved paths (/var -> /private/var on macOS).
    root = Path(root).resolve()
    if manifest:
        check_manifest(root, version=version)
    td = root / "tokens"
    _, base = get_base(td)
    ov = overlays(td, base)
    checked = contrast(td, base, ov)
    verify_presets(td)
    kind = tree_kind(root)
    for name, expected in build_outputs(td, version=version).items():
        if ships_in(f"tokens/{name}", kind):
            require(read_text(td / name) == expected, "Generated token drift: " + name)
        else:  # Story 8.5: a source-only output must be absent from a Runtime tree, not stale
            require(not (td / name).exists(), "Source-only file in Runtime: tokens/" + name)
    generated = index(root, version=version)
    require(load_source_json(root / "rule-index.json") == generated, "Rule index drift")
    criteria = load_source_json(root / "testing/wcag-criteria.json")["criteria"]
    require(
        len(criteria) == WCAG_CRITERIA_COUNT and len({x["id"] for x in criteria}) == WCAG_CRITERIA_COUNT,
        "WCAG inventory drift",
    )
    worksheet = read_text(root / "testing/accessibility-checklist.md")
    require(
        all(re.search(r"^\| " + re.escape(x["id"]) + r" \| " + x["level"] + r" \|", worksheet, re.M) for x in criteria),
        "Missing individual criterion in worksheet",
    )
    assets = check_docs(root)
    if payload:
        check_payload_current(root, version=version)
    return {
        "status": REPORT_PASS,
        "scope": PACKAGE_SCOPE,
        "version": version,
        "rules": len(generated["rules"]),
        "levels": dict(Counter(x["level"] for x in generated["rules"])),
        "baseTokens": len(base),
        "modes": len(list(combinations(base, ov))),
        "contrastPairs": len(load_source_json(td / "contrast-pairs.json")),
        "contrastChecks": len(checked),
        "lowestContrast": min(x["ratio"] for x in checked),
        "contrastDetail": checked,
        "assets": assets,
        "wcagWorksheetRows": WCAG_CRITERIA_COUNT,
        "generatedDrift": "none",
    }


def verify_installed_package(*, version: str) -> dict[str, Any]:
    """Verify gói of a wheel install (AD-3): `_data/runtime` matches its bundled Artifact manifest, then
    every package check (documentation links included) runs on that Runtime tree, so Rule and contrast
    counts equal the checkout's."""
    bundled = check_bundled_payload()
    require(
        bundled["version"] == version,
        f"Bundled Runtime version {bundled['version']} does not match the CLI version {version}",
    )
    report = verify_package(bundled_runtime_dir(), version=version)
    report.update(
        scope=WHEEL_PACKAGE_SCOPE,
        payload={"artifactManifest": "match", "files": len(bundled["files"]), "runtimeDigest": runtime_digest(bundled)},
    )
    return report


def package_report(root: Path | None, *, version: str, manifest: bool = False, payload: bool = False) -> dict[str, Any]:
    """alpha.1 package report: a failed check becomes `FAIL` with its message; stamped like `tools/verify.py`.

    `root=None` is a wheel install (no Framework source): `verify_installed_package` (Story 1.7).
    """
    try:
        if root is None:
            report = verify_installed_package(version=version)
        else:
            report = verify_package(root, version=version, manifest=manifest, payload=payload)
    except UnavailableError as e:
        report = {"status": REPORT_NOT_RUN, "error": str(e)}
    except (UxuiError, ValueError, KeyError, TypeError, OSError) as e:
        report = {"status": REPORT_FAIL, "error": str(e)}
    report.update(version=version, environment=platform_info(), timestamp=now_utc())
    return report


def printable(report: dict[str, Any]) -> dict[str, Any]:
    """The report without per-check detail, as alpha.1 printed it."""
    return {k: v for k, v in report.items() if k not in DETAIL_KEYS}


def run_package_verify(root: Path | None, *, version: str = VERSION) -> tuple[dict[str, Any], int]:
    """Envelope and exit code of `uxui verify --package` (same fields as alpha.1).

    `root` is the Framework source checkout, or None in a wheel install (`frameworkdata.source_checkout_root`).
    """
    run_id = new_run_id()
    reason_code: str | None = None
    try:
        bundled_runtime()  # payload present before any check (Story 1.6b, AD-3)
    except UnavailableError as e:
        reason_code = e.reason_code  # FRAMEWORK_DATA_MISSING: NOT_RUN, exit 3
        raw = {"status": REPORT_NOT_RUN, "error": str(e), "version": version, "environment": platform_info(), "timestamp": now_utc()}
    else:
        raw = printable(package_report(root, version=version, payload=True))
    if root is None:
        raw["installMode"] = INSTALL_MODE_WHEEL  # added in wheel mode only (Story 1.7); checkout keeps alpha.1 fields
    raw_status = raw.get("status", REPORT_FAIL)
    if raw_status == REPORT_PASS:
        status = Status.PASS
    elif raw_status == REPORT_NOT_RUN:
        status = Status.NOT_RUN
    else:
        status = Status.FAIL
    code = exit_code(status, reason_code)
    envelope = {
        "runId": run_id,
        "mode": "package",
        "scope": "package",
        "version": VERSION,
        "status": raw_status,
        "exitCode": code,
        "result": raw,
        "environment": env_info(),
        "timestamp": now_utc(),
    }
    if reason_code is not None:
        envelope["reasonCode"] = reason_code  # added field; alpha.1 fields keep their order
    return envelope, code
