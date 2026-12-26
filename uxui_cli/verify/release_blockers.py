"""What to change in `design.config.json` when `verify --release` refuses (alpha.13; AD-5, AD-9). Pure.

`releaseBlockers` is only in the Envelope of a `--release` run that ended without a certificate for something other than an
Issue: one entry per conformance gap or Reason code, `{reasonCode, configKeys, fix}`. `configKeys` are the keys of the
config, in the dotted form of `docs`; empty when no key can help, and `fix` then says so. It explains the status and decides
nothing.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from pathlib import PurePosixPath
from typing import Any

from ..config import (EXCLUDE_GLOB, GENERATED_ROOT, OUT_OF_SCOPE_APP, OUTSIDE_SOURCE_ROOTS, SOURCE_ADAPTER_SUFFIXES)
from ..kernel import CONFORMANCE_GAPS_FIELD, REASON_CODES_FIELD

RELEASE_BLOCKERS_FIELD = "releaseBlockers"
_UNSUPPORTED = "UNSUPPORTED_SOURCE_FILE"
_NO_KEY = "No config key changes this: "
_SCOPE_FIXES: dict[str, tuple[tuple[str, ...], str]] = {
    OUTSIDE_SOURCE_ROOTS: (("sourceRoots", "scopes[].sourceRoots"), "list the directories that hold the File UI left out"),
    OUT_OF_SCOPE_APP: (("scopes[].inScope",), "remove `inScope: false`"),
    EXCLUDE_GLOB: (("excludeGlobs", "scopes[].excludeGlobs"), "remove the globs that leave File UI out"),
    GENERATED_ROOT: (("generatedRoots",), "remove the directories that hold File UI"),
}
_OTHER_SCOPE = _NO_KEY + "File UI is left out by the checkout itself (submodule, sparse checkout, an import nothing resolves)"
_GAP_FIXES: dict[str, tuple[tuple[str, ...], str]] = {
    "EXCEPTIONS_ACTIVE": (("paths.exceptions",), "fix the places and remove the entries of the file this key names"),
    "BASELINE_NOT_EMPTY": (("paths.baseline",), "fix the Issues and record the Baseline this key names again until it is empty"),
    "TOKEN_BRIDGE_UNAPPROVED": (("paths.tokenBridge",), "complete the approval in the file this key names"),
    "TOKEN_BRIDGE_ACTIVE": (("paths.tokenBridge",), "use Framework tokens and remove the mapping of the file this key names"),
    "EXTERNAL_CONFIG": ((), _NO_KEY + "run without `--config`, with `design.config.json` at the project root"),
}
_FILE_FIXES = {
    "CLASS_EXPRESSION_UNANALYZED": "write the classes and markup named in `partialFiles` so that they can be read, or review them by hand",
}


def _blocker(code: str, keys: Iterable[str], fix: str) -> dict[str, Any]:
    return {"reasonCode": code, "configKeys": list(keys), "fix": fix}


def _gap(gap: Mapping[str, Any]) -> list[dict[str, Any]]:
    code, detail = gap["code"], str(gap.get("detail") or "")
    if code == "SCOPE_EXCLUDED":
        return [_blocker(code, *_SCOPE_FIXES.get(part, ((), _OTHER_SCOPE))) for part in detail.split(",")]
    if code == "CHECKS_DISABLED":
        return [_blocker(code, [f"checks.{c}.enabled", f"scopes[].checks.{c}.enabled"], "remove `enabled: false`")
                for c in detail.split(",")]
    return [_blocker(code, *_GAP_FIXES[code])] if code in _GAP_FIXES else [_blocker(code, (), "See `conformanceGaps`")]


def _unsupported(envelope: Mapping[str, Any]) -> dict[str, Any]:
    suffixes = {PurePosixPath(u["file"]).suffix.lower() for u in envelope.get("unsupportedFiles") or ()}
    missing = sorted(a for a, read in SOURCE_ADAPTER_SUFFIXES.items() if suffixes & set(read))
    if missing:
        return _blocker(_UNSUPPORTED, ("adapters", "scopes[].adapters"), "add " + ", ".join(f'"{a}"' for a in missing))
    return _blocker(_UNSUPPORTED, (), _NO_KEY + "no Source adapter reads the files of `unsupportedFiles`; review them by hand")


def release_blockers(envelope: Mapping[str, Any]) -> list[dict[str, Any]]:
    gaps = envelope.get(CONFORMANCE_GAPS_FIELD) or []
    out = [entry for gap in gaps for entry in _gap(gap)]
    explained = {gap["code"] for gap in gaps}
    for code in envelope.get(REASON_CODES_FIELD) or ():
        if code not in explained:
            out.append(_unsupported(envelope) if code == _UNSUPPORTED
                       else _blocker(code, (), _NO_KEY + _FILE_FIXES.get(code, "see the files and Checks that cite this code")))
    return out


def add_release_blockers(envelope: dict[str, Any]) -> None:
    """Set `releaseBlockers` on the Envelope of a refused `--release` run; an error Envelope says it in `error` itself."""
    if envelope.get("release") and not envelope.get("certifiesFullRepo") and not envelope.get("error"):
        blockers = release_blockers(envelope)
        if blockers:
            envelope[RELEASE_BLOCKERS_FIELD] = blockers
