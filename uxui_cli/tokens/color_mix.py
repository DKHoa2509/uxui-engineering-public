"""The arithmetic of `color-mix()` in sRGB (CSS Color 5 section 2), shared by the token values (Audit 2026-12-22 item 27)
and the per-use contrast Checks (`verify/contrast_value.py`)."""
from __future__ import annotations

PERCENT = 100.0


def mix_weights(p: float | None, q: float | None) -> tuple[float, float, float] | None:
    """(weight of the first, weight of the second, alpha) of two percentages (None: not written), None for percentages
    CSS refuses."""
    if any(x is not None and not 0 <= x <= PERCENT for x in (p, q)):
        return None
    if p is None:
        p = PERCENT / 2 if q is None else PERCENT - q
    if q is None:
        q = PERCENT - p
    total = p + q
    if total <= 0:
        return None
    return p / total, q / total, min(total / PERCENT, 1.0)
