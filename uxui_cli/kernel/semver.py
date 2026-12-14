"""SemVer 2.0 parsing, channel classification and precedence."""
from __future__ import annotations

import re

from .errors import InvalidError

SEMVER_RE = re.compile(
    r"^(?P<major>0|[1-9]\d*)\.(?P<minor>0|[1-9]\d*)\.(?P<patch>0|[1-9]\d*)"
    r"(?:-(?P<pre>[0-9A-Za-z.-]+))?(?:\+(?P<build>[0-9A-Za-z.-]+))?$"
)


def parse_semver(ver: str) -> tuple[int, int, int, str]:
    m = SEMVER_RE.fullmatch(ver.strip())
    if not m:
        raise InvalidError(f"Invalid SemVer string: {ver}", reason_code="INVALID_SEMVER")
    return int(m["major"]), int(m["minor"]), int(m["patch"]), m["pre"] or ""


def semver_channel(ver: str) -> str:
    _, _, _, pre = parse_semver(ver)
    if not pre:
        return "stable"
    if pre.startswith(("dev", "local")):
        return "dev"
    return "preview"


def compare_semver(a: str, b: str) -> int:
    """Return -1 if a < b, 0 if equal, 1 if a > b (SemVer 2.0 precedence)."""
    amaj, amin, apat, apre = parse_semver(a)
    bmaj, bmin, bpat, bpre = parse_semver(b)
    if (amaj, amin, apat) != (bmaj, bmin, bpat):
        return -1 if (amaj, amin, apat) < (bmaj, bmin, bpat) else 1
    if apre == bpre:
        return 0
    if not apre:
        return 1
    if not bpre:
        return -1
    a_parts = apre.split(".")
    b_parts = bpre.split(".")
    for x, y in zip(a_parts, b_parts):
        if x == y:
            continue
        xi, yi = x.isdigit(), y.isdigit()
        if xi and yi:
            return -1 if int(x) < int(y) else 1
        if xi != yi:
            return -1 if xi else 1
        return -1 if x < y else 1
    return -1 if len(a_parts) < len(b_parts) else 1


# SemVer pre-release label -> PEP 440 pre-release segment (alpha.1 -> a1, beta.2 -> b2, rc.3 -> rc3).
_PEP440_PRE = {"alpha": "a", "beta": "b", "rc": "rc"}


def pep440_version(ver: str) -> str:
    """PEP 440 normal form of a Framework SemVer (`4.0.0-alpha.1` -> `4.0.0a1`), as wheel metadata carries it."""
    major, minor, patch, pre = parse_semver(ver)
    base = f"{major}.{minor}.{patch}"
    if not pre:
        return base
    label, _, num = pre.partition(".")
    if label not in _PEP440_PRE or not num.isdigit():
        raise InvalidError(f"No PEP 440 form for pre-release {pre!r} of {ver}", reason_code="INVALID_SEMVER")
    return f"{base}{_PEP440_PRE[label]}{int(num)}"
