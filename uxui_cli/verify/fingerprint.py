"""The one Issue fingerprint function of `verify` (Story 3.7, AD-12; FR-12, FR-52).

`fingerprint` = SHA-256 (lowercase hex) of the Rule ID, the Check ID, the path relative to the project root in POSIX
form normalized to NFC, the `snippet` of the fact the Source adapter gave the Issue, and the occurrence number of that
`snippet` in the file (1 for the first Issue of the same Rule, Check, file and `snippet`, in source order). No line
number goes in, so moving a violation down a file keeps its fingerprint; a Windows path (`\\`, NFD) and the same POSIX
path (NFC) give the same value. Baseline (Story 7.5a) and SARIF `partialFingerprints` use this value; their key carries
the formula version (`uxuiFingerprint/v1`).
"""
from __future__ import annotations

import functools
import hashlib
import json
import unicodedata
from collections.abc import Iterable
from pathlib import PurePosixPath
from typing import Any

# Version of the formula below; a change to the inputs or their encoding is a new version, never an edit of v1.
FINGERPRINT_VERSION = "v1"
# Key of the value in SARIF `partialFingerprints` (and of the Baseline formula): name plus formula version.
FINGERPRINT_KEY = f"uxuiFingerprint/{FINGERPRINT_VERSION}"
FINGERPRINT_FIELD = "fingerprint"
SNIPPET_FIELD = "snippet"
CHECK_ID_FIELD = "checkId"
# First occurrence of a `snippet` in a file is number 1.
FIRST_OCCURRENCE = 1
# Paths `posix_nfc_path` remembers: a run normalizes the same few thousand paths for ~150k Baseline entries.
PATH_MEMO_SIZE = 1 << 17


@functools.lru_cache(maxsize=PATH_MEMO_SIZE)
def posix_nfc_path(path: str) -> str:
    """Project-relative path in POSIX form (`\\` -> `/`, no `./`), Unicode NFC; `""` for a run-level Issue (no file)."""
    if not path:
        return ""
    return unicodedata.normalize("NFC", PurePosixPath(path.replace("\\", "/")).as_posix())


def issue_fingerprint(rule_id: str, check_id: str, path: str, snippet: str, occurrence: int) -> str:
    """AD-12 fingerprint of one Issue. The inputs are encoded as one compact JSON array (UTF-8), so no field
    boundary is ambiguous whatever characters a `snippet` holds."""
    if occurrence < FIRST_OCCURRENCE:
        raise ValueError("occurrence starts at 1")
    data = json.dumps([rule_id, check_id, posix_nfc_path(path), snippet, occurrence],
                      ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def fingerprint_issues(issues: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    """The Issues with `fingerprint` added, occurrences counted per (Rule, Check, file, `snippet`) in the given
    (source) order. Every Issue must carry the `snippet` and `checkId` its Source adapter and Check gave it; a
    run-level Issue (strict tier) has no `file` and counts with the path `""`."""
    seen: dict[tuple[str, str, str, str], int] = {}
    out: list[dict[str, Any]] = []
    for issue in issues:
        key = (issue["ruleId"], issue[CHECK_ID_FIELD], posix_nfc_path(issue.get("file") or ""), issue[SNIPPET_FIELD])
        seen[key] = seen.get(key, 0) + 1
        out.append({**issue, FINGERPRINT_FIELD: issue_fingerprint(*key, seen[key])})
    return out
