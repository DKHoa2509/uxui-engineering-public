"""Control box gate (ADR 0003): a line of text, the padding and the border of a control fit its height token.

Without it a small button follows every token and is still taller than `size.control-small`: `min-height` only sets the
least height. Measured per mode, with a fine pointer and with the floors of `(pointer: coarse)` applied.
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from ..kernel import require
from .css import COARSE_POINTER_FLOORS

# Control size -> the vertical padding a control of that size uses (`tokens/README.md`).
CONTROL_PADDING = {
    "semantic.size.control-small": "semantic.space.control-small-padding-y",
    "semantic.size.control-height": "semantic.space.control-padding-y",
    "semantic.size.control-large": "semantic.space.control-padding-y",
}
CONTROL_FONT = "semantic.font.control"
CONTROL_LINE_HEIGHT = "semantic.font.line-height.body"  # controls inherit it from `body` with `font: inherit`
CONTROL_BORDER = "semantic.border.control-width"
ROOT_FONT_PX = 16  # initial font size of `rem`
EDGES = 2  # top and bottom
# Sums of `rem` fractions are not exact; far below one device pixel.
FIT_TOLERANCE_PX = 1e-6


def _px(res: Mapping[str, Any], path: str) -> float:
    size = res[path]
    return float(size["value"]) * (ROOT_FONT_PX if size["unit"] == "rem" else 1)


def _coarse(res: Mapping[str, Any]) -> dict[str, Any]:
    """`res` as `coarse_pointer_css` leaves it with a finger: each token under its floor takes the floor."""
    raised = {path: res[floor] for path, floor in COARSE_POINTER_FLOORS.items() if _px(res, path) < _px(res, floor)}
    return {**res, **raised}


@dataclass(frozen=True)
class ControlBox:
    """The height one line of text gives a control of one size, in CSS px."""

    pointer: str
    size: str
    font: float
    line_height: float
    padding: float
    border: float
    limit: float

    @property
    def height(self) -> float:
        return self.font * self.line_height + EDGES * (self.padding + self.border)


def control_boxes(res: Mapping[str, Any]) -> list[ControlBox]:
    """The box of every control size in one resolved mode, with a fine and with a coarse pointer."""
    needed = {CONTROL_FONT, CONTROL_LINE_HEIGHT, CONTROL_BORDER, *CONTROL_PADDING, *CONTROL_PADDING.values()}
    missing = sorted(needed - set(res))
    require(not missing, f"Control box: missing token {', '.join(missing)}")
    return [ControlBox(pointer, size, _px(values, CONTROL_FONT), float(values[CONTROL_LINE_HEIGHT]),
                       _px(values, space), _px(values, CONTROL_BORDER), _px(values, size))
            for pointer, values in (("fine", res), ("coarse", _coarse(res)))
            for size, space in CONTROL_PADDING.items()]


def check_control_box(mode: str, res: Mapping[str, Any]) -> None:
    """Raise `InvalidError` when a control of one mode is taller than its size token, naming the parts of the sum."""
    for b in control_boxes(res):
        require(b.height <= b.limit + FIT_TOLERANCE_PX,
                f"Control box FAIL {mode} ({b.pointer} pointer): font {b.font:g}px x line height {b.line_height:g} + "
                f"{EDGES} x {b.padding:g}px padding + {EDGES} x {b.border:g}px border = {b.height:g}px > "
                f"{b.size} {b.limit:g}px")
