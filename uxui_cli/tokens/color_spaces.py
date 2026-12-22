"""Color space conversions to sRGB (CSS Color 4 sections 7-10 and 17; Audit 2026-12-22 item 27). Pure float maths.

Each function gives gamma-encoded sRGB channels, unclipped (a channel outside 0-1 is outside the sRGB gamut; the caller
decides). `lab()` / `lch()` are relative to the D50 white and adapted to D65 with the Bradford matrix.
"""
from __future__ import annotations

import math

Triple = tuple[float, float, float]
Matrix = tuple[Triple, Triple, Triple]

# OKLab -> LMS' and linear LMS -> linear sRGB matrices (Björn Ottosson, "A perceptual color space", CSS Color 4).
_OKLAB_TO_LMS: Matrix = ((1.0, 0.3963377774, 0.2158037573), (1.0, -0.1055613458, -0.0638541728),
                         (1.0, -0.0894841775, -1.2914855480))
_LMS_TO_SRGB: Matrix = ((4.0767416621, -3.3077115913, 0.2309699292), (-1.2684380046, 2.6097574011, -0.3413193965),
                        (-0.0041960863, -0.7034186147, 1.7076147010))
# CSS Color 4 section 17, sample code: XYZ (D65) -> linear sRGB, XYZ D50 -> D65 (Bradford), linear Display P3 -> XYZ.
_XYZ_TO_SRGB: Matrix = ((12831 / 3959, -329 / 214, -1974 / 3959), (-851781 / 878810, 1648619 / 878810, 36519 / 878810),
                        (705 / 12673, -2585 / 12673, 705 / 667))
_D50_TO_D65: Matrix = ((0.955473421488075, -0.02309845494876471, 0.06325924320057072),
                       (-0.0283697093338637, 1.0099953980813041, 0.021041441191917323),
                       (0.012314014864481998, -0.020507649298898964, 1.330365926242124))
_P3_TO_XYZ: Matrix = ((608311 / 1250200, 189793 / 714400, 198249 / 1000160),
                      (35783 / 156275, 247089 / 357200, 198249 / 2500400), (0.0, 32229 / 714400, 5220557 / 5000800))
_D50_WHITE: Triple = (0.3457 / 0.3585, 1.0, (1.0 - 0.3457 - 0.3585) / 0.3585)
# CIE Lab (CSS Color 4 section 9): the limits of its linear segment, the offset, slope and scales of L, a and b.
_LAB_EPSILON, _LAB_KAPPA = 216 / 24389, 24389 / 27
_LAB_OFFSET, _LAB_SLOPE, _LAB_A, _LAB_B = 16.0, 116.0, 500.0, 200.0
# sRGB transfer function (IEC 61966-2-1): linear segment limit, slope, gamma; the encoded value where it ends.
_SRGB_LINEAR_LIMIT, _SRGB_SLOPE, _SRGB_GAMMA, _SRGB_SCALE, _SRGB_OFFSET = 0.0031308, 12.92, 2.4, 1.055, 0.055
_SRGB_ENCODED_LIMIT = 0.04045


def _times(m: Matrix, v: Triple) -> Triple:
    a, b, c = (row[0] * v[0] + row[1] * v[1] + row[2] * v[2] for row in m)
    return a, b, c


def _encoded(x: float) -> float:
    sign = -1.0 if x < 0 else 1.0
    x = abs(x)
    return sign * (x * _SRGB_SLOPE if x <= _SRGB_LINEAR_LIMIT else _SRGB_SCALE * x ** (1 / _SRGB_GAMMA) - _SRGB_OFFSET)


def _linear(x: float) -> float:
    sign = -1.0 if x < 0 else 1.0
    x = abs(x)
    return sign * (x / _SRGB_SLOPE if x <= _SRGB_ENCODED_LIMIT else ((x + _SRGB_OFFSET) / _SRGB_SCALE) ** _SRGB_GAMMA)


def srgb_linear_to_srgb(v: Triple) -> Triple:
    r, g, b = (_encoded(x) for x in v)
    return r, g, b


def polar(chroma: float, hue: float) -> tuple[float, float]:
    """(a, b) of a chroma and a finite hue in degrees (`lch()`, `oklch()`)."""
    return chroma * math.cos(math.radians(hue)), chroma * math.sin(math.radians(hue))


def oklab_to_srgb(v: Triple) -> Triple:
    a, b, c = (x * x * x for x in _times(_OKLAB_TO_LMS, v))  # `**` raises when huge
    return srgb_linear_to_srgb(_times(_LMS_TO_SRGB, (a, b, c)))


def lab_to_srgb(v: Triple) -> Triple:
    light, a, b = v
    fy = (light + _LAB_OFFSET) / _LAB_SLOPE

    def axis(f: float) -> float:
        cube = f * f * f
        return cube if cube > _LAB_EPSILON else (_LAB_SLOPE * f - _LAB_OFFSET) / _LAB_KAPPA

    x, y, z = (axis(f) * white for f, white in zip((fy + a / _LAB_A, fy, fy - b / _LAB_B), _D50_WHITE))
    return srgb_linear_to_srgb(_times(_XYZ_TO_SRGB, _times(_D50_TO_D65, (x, y, z))))


def display_p3_to_srgb(v: Triple) -> Triple:
    if not all(abs(x) <= 1.0 for x in v):  # outside its own gamut: no sRGB color either, and `**` raises when huge
        return math.nan, math.nan, math.nan
    r, g, b = (_linear(x) for x in v)
    return srgb_linear_to_srgb(_times(_XYZ_TO_SRGB, _times(_P3_TO_XYZ, (r, g, b))))
