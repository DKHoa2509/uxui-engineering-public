"""Story 5.8 (FR-24; E2E-03): the `doctor` findings the parity tests set aside.

`doctor` adds `ADAPTER_UNUSABLE` and `HOST_NOT_AVAILABLE` findings (and their `repairPreview` lines); whether a Host CLI
is on PATH depends on the machine. `doctor_view` (post side only) asserts the shape of every such finding, drops it and
its preview line, and sets `status` back to what the remaining findings give (alpha.1 rule: `HEALTHY` without any), so
every other value is still compared. `doctor_exit` is the alpha.1 exit code of a `doctor` result.
Story 7.1a (AD-14) adds `tokenBridgeDigest` (64 hex digits, or null without a Token bridge): asserted, then dropped.
Story 7.3a (FR-57) adds `tokenRolesUnmapped` (App scope -> list of role paths): asserted, then dropped.
"""
from __future__ import annotations

from typing import Any

CONFIG_FINDING_FIELDS = {"ADAPTER_UNUSABLE": {"appScope", "adapter", "uncheckedUiFileCount"},
                         "HOST_NOT_AVAILABLE": {"host"}}
DOCTOR_STATUSES = ("HEALTHY", "ISSUES_FOUND")
# alpha.1 `doctor` exit codes: PASS when healthy, FAIL otherwise.
HEALTHY_EXIT, ISSUES_EXIT = 0, 1
TOKEN_BRIDGE_DIGEST = "tokenBridgeDigest"
DIGEST_HEX_LEN = 64  # SHA-256, lower-case hex
TOKEN_ROLES_UNMAPPED = "tokenRolesUnmapped"


def _is_doctor(value: dict[str, Any]) -> bool:
    return value.get("status") in DOCTOR_STATUSES and isinstance(value.get("findings"), list) and "repairPreview" in value


def _strip(env: dict[str, Any]) -> dict[str, Any]:
    kept, dropped = [], []
    for finding in env["findings"]:
        fields = CONFIG_FINDING_FIELDS.get(finding.get("code"))
        if fields is None:
            kept.append(finding)
            continue
        assert fields <= set(finding) and finding.get("severity") and finding.get("message"), finding
        dropped.append(f"Fix {finding['code']}: {finding['message']}")
    preview = [line for line in env["repairPreview"] if line not in dropped]
    assert len(preview) == len(env["repairPreview"]) - len(dropped), env["repairPreview"]
    digest = env.get(TOKEN_BRIDGE_DIGEST)
    assert digest is None or (isinstance(digest, str) and len(digest) == DIGEST_HEX_LEN), digest
    unmapped = env.get(TOKEN_ROLES_UNMAPPED, {})
    assert isinstance(unmapped, dict) and all(isinstance(r, list) for r in unmapped.values()), unmapped
    rest = {k: v for k, v in env.items() if k not in (TOKEN_BRIDGE_DIGEST, TOKEN_ROLES_UNMAPPED)}
    return {**rest, "status": DOCTOR_STATUSES[bool(kept)], "findings": kept, "repairPreview": preview}


def doctor_view(value: Any) -> Any:
    """Post side: every `doctor` result in `value` without the Story 5.8 findings (see the module text)."""
    if isinstance(value, list):
        return [doctor_view(v) for v in value]
    if not isinstance(value, dict):
        return value
    out = {k: doctor_view(v) for k, v in value.items()}
    return _strip(out) if _is_doctor(out) else out


def doctor_exit(env: dict[str, Any]) -> int:
    return HEALTHY_EXIT if env.get("status") == DOCTOR_STATUSES[0] else ISSUES_EXIT
