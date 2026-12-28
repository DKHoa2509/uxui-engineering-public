"""WCAG relative luminance, contrast ratio and the declared contrast-pair policy check (Story 1.2b).

Moved from alpha.1 `tools/verify.py`; error text is unchanged, errors are `InvalidError`.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from ..kernel import load_source_json, require
from .control_box import check_control_box
from .sources import Flat, combinations

# WCAG 2.x relative luminance (sRGB): linearisation threshold, divisor, gamma curve, channel weights.
SRGB_LINEAR_THRESHOLD = 0.04045
SRGB_LINEAR_DIVISOR = 12.92
SRGB_GAMMA_OFFSET = 0.055
SRGB_GAMMA_SCALE = 1.055
SRGB_GAMMA = 2.4
LUMINANCE_WEIGHTS = (0.2126, 0.7152, 0.0722)
# WCAG contrast ratio flare term.
CONTRAST_FLARE = 0.05
# Allowed pair minimums: 3:1 (non-text / large text), 4.5:1 (AA text), 7:1 (AAA text).
ALLOWED_MINIMUMS = (3, 4.5, 7)
# Package baseline for the hit-target token (WCAG 2.5.8 minimum target size, CSS px).
HIT_TARGET_MIN_PX = 24
RATIO_DIGITS = 4
# Text roles from strongest to weakest: primary > secondary >= muted on every surface text sits on.
TEXT_ROLES = tuple(f"semantic.color.text.{name}" for name in ("primary", "secondary", "muted"))
TEXT_SURFACES = tuple(f"semantic.color.bg.{name}" for name in ("page", "surface", "elevated"))
# The one text role guaranteed on glass, and the AA floor it keeps over any content behind the glass: each channel of
# the blend lies between the blends over black and over white, so those two bound the ratio.
GLASS_ROLE = "semantic.color.surface.glass"
GLASS_TEXT_ROLE = TEXT_ROLES[0]
GLASS_TEXT_MIN = 4.5
GLASS_BACKDROPS = {"black": 0.0, "white": 1.0}
# A hovered row must look different from every surface it lies on, in every mode: in the dark theme hover once was the
# color of the elevated surface, so a menu showed nothing. Smallest step the reviewed palettes keep (light: 1.05).
HOVER_ROLE = "semantic.color.bg.hover"
HOVER_SURFACES = (*TEXT_SURFACES, "semantic.color.bg.subtle")
HOVER_STEP_MIN = 1.05
# ADR 0004: the head of a table, a quote or a tab strip (`bg.subtle`) must be seen on a surface and on an elevated layer.
# Dark grounds need the larger step: light ones are close to white, where 1.045:1 (gray 50 on white) is what palettes keep.
SUBTLE_ROLE = "semantic.color.bg.subtle"
SUBTLE_SURFACES = ("semantic.color.bg.surface", "semantic.color.bg.elevated")
SUBTLE_STEP_MIN_LIGHT, SUBTLE_STEP_MIN_DARK = 1.04, 1.09


def _channel(x: float) -> float:
    if x <= SRGB_LINEAR_THRESHOLD:
        return x / SRGB_LINEAR_DIVISOR
    return ((x + SRGB_GAMMA_OFFSET) / SRGB_GAMMA_SCALE) ** SRGB_GAMMA


def lum(c: dict[str, Any]) -> float:
    require(c.get("alpha", 1) == 1, "Contrast requires opaque sRGB; composite separately")
    return sum(w * _channel(x) for x, w in zip(c["components"], LUMINANCE_WEIGHTS))


def ratio(f: dict[str, Any], b: dict[str, Any]) -> float:
    a, z = sorted([lum(f), lum(b)])
    return (z + CONTRAST_FLARE) / (a + CONTRAST_FLARE)


def _key(p: dict[str, Any]) -> tuple[str, str]:
    return p["foreground"], p["background"]


def _check_text_order(mode: str, res: dict[str, Any]) -> None:
    for surface in TEXT_SURFACES:
        primary, secondary, muted = (ratio(res[role], res[surface]) for role in TEXT_ROLES)
        require(primary > secondary >= muted,
                f"Text role order FAIL {mode}: on {surface} primary {primary:.4f}, secondary {secondary:.4f}, muted {muted:.4f}")


def _check_glass_text(mode: str, res: dict[str, Any]) -> None:
    glass = res[GLASS_ROLE]
    alpha = glass.get("alpha", 1)
    for name, channel in GLASS_BACKDROPS.items():
        blend = {"components": [x * alpha + channel * (1 - alpha) for x in glass["components"]]}
        r = ratio(res[GLASS_TEXT_ROLE], blend)
        require(r >= GLASS_TEXT_MIN, f"Glass text contrast FAIL {mode}: {GLASS_TEXT_ROLE} over {name} = {r:.4f} < {GLASS_TEXT_MIN}")


def _check_hover_visible(mode: str, res: dict[str, Any]) -> None:
    for surface in HOVER_SURFACES:
        r = ratio(res[HOVER_ROLE], res[surface])
        require(r >= HOVER_STEP_MIN, f"Hover surface FAIL {mode}: {HOVER_ROLE} on {surface} = {r:.4f} < {HOVER_STEP_MIN}")


def _check_subtle_visible(mode: str, res: dict[str, Any]) -> None:
    for surface in SUBTLE_SURFACES:
        dark = lum(res[surface]) < lum(res[TEXT_ROLES[0]])
        minimum, r = SUBTLE_STEP_MIN_DARK if dark else SUBTLE_STEP_MIN_LIGHT, ratio(res[SUBTLE_ROLE], res[surface])
        require(r >= minimum, f"Subtle surface FAIL {mode}: {SUBTLE_ROLE} on {surface} = {r:.4f} < {minimum}")


def contrast(token_dir: Path, base: Flat, ov: dict[str, dict[str, Flat]]) -> list[dict[str, Any]]:
    """Check every declared contrast pair in every mode combination; return one row per (pair, mode).

    Each mode must also keep the text role order, readable primary text on glass, a visible hover and
    subtle ground and controls that fit their size (no row: not declared pairs)."""
    td = Path(token_dir)
    c = load_source_json(td / "coverage-contract.json")
    pairs = load_source_json(td / "contrast-pairs.json")
    required = c["requiredPairs"]
    pairs_by = {_key(p): p for p in pairs}
    require(len(pairs_by) == len(pairs), "Duplicate contrast pair")
    require(
        all(_key(p) in pairs_by and pairs_by[_key(p)]["minimum"] >= p["minimum"] for p in required),
        "Missing or weakened required contrast pair",
    )
    require(set(c["requiredTokens"]) <= set(base), "Required token removed")
    for axis, modes in c["requiredModes"].items():
        require(set(modes) <= set(ov[axis]), "Missing required " + axis + " mode")
    out: list[dict[str, Any]] = []
    for mode, flat, res in combinations(base, ov):
        for p in pairs:
            require(p["minimum"] in ALLOWED_MINIMUMS and p.get("purpose"), "Invalid contrast policy")
            for k in _key(p):
                require(k in flat and flat[k]["$type"] == "color", "Unknown color role " + k)
            r = ratio(res[p["foreground"]], res[p["background"]])
            require(r >= p["minimum"], f'Contrast FAIL {mode}: {_key(p)} = {r:.4f} < {p["minimum"]}')
            out.append({**p, "mode": mode, "ratio": round(r, RATIO_DIGITS), "status": "PASS"})
        _check_text_order(mode, res)
        _check_glass_text(mode, res)
        _check_hover_visible(mode, res)
        _check_subtle_visible(mode, res)
        check_control_box(mode, res)
        hit = res["semantic.size.hit-target"]
        require(hit["unit"] == "px" and hit["value"] >= HIT_TARGET_MIN_PX, "Hit target token below package baseline 24px")
        require(res["semantic.size.control-height"]["value"] >= hit["value"], "Control below declared hit target")
    return out
