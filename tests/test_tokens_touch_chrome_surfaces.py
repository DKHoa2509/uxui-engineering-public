"""Feedback on alpha.10, points 2, 12, 16, 17 (ADR 0002): touch sizes, app chrome, error text, a visible hover."""
from __future__ import annotations

import re
import shutil
from pathlib import Path

import pytest

from uxui_cli.kernel import InvalidError, load_source_json
from uxui_cli.tokens import combinations, contrast, contrast_pairs, get_base, missing_roles, overlays, ratio

ROOT = Path(__file__).resolve().parents[1]
TOKEN_DIR = ROOT / "tokens"
BASE = get_base(TOKEN_DIR)[1]
OVERLAYS = overlays(TOKEN_DIR, BASE)
MODES = list(combinations(BASE, OVERLAYS))
TOUCH_PX, INPUT_TEXT_PX = 44, 16
ROOT_FONT_PX = 16  # initial font size of `rem`
SIZES = ("semantic.size.control-height", "semantic.size.control-small", "semantic.size.control-large",
         "semantic.size.hit-target")


def _coarse(density: str) -> str:
    css = (TOKEN_DIR / "tokens.css").read_text(encoding="utf-8")
    media = css.split("@media (pointer: coarse) {", 1)[1].split("\n}\n", 1)[0]
    found = re.search(rf'\[data-density="{density}"\] {{ (.*?) }}', media)
    return found.group(1) if found else ""


@pytest.mark.parametrize("density", ["comfortable", "compact", "touch"])
def test_every_density_reaches_44px_and_16px_with_a_finger(density: str) -> None:
    resolved = next(res for mode, _, res in MODES if mode == f"default/light/{density}")
    raised = _coarse(density)
    for path in SIZES:
        name = "--ds-" + path.replace(".", "-")
        assert (resolved[path]["value"] >= TOUCH_PX) != (f"{name}: var(--ds-primitive-size-44);" in raised), path
    font = "--ds-semantic-font-control: var(--ds-primitive-font-size-16);"
    size = resolved["semantic.font.control"]
    px = size["value"] * (ROOT_FONT_PX if size["unit"] == "rem" else 1)
    assert (px >= INPUT_TEXT_PX) != (font in raised)


def test_the_coarse_block_follows_every_scoped_block() -> None:
    css = (TOKEN_DIR / "tokens.css").read_text(encoding="utf-8")
    assert css.rindex('[data-brand="') < css.index("@media (pointer: coarse)")


def test_error_text_is_not_the_text_of_a_danger_fill_in_dark() -> None:
    dark = next(res for mode, _, res in MODES if mode == "default/dark/comfortable")
    assert dark["component.input.error"] == dark["semantic.color.text.danger"] != dark["semantic.color.status.danger.fg"]
    red, green, blue = dark["semantic.color.text.danger"]["components"]
    assert red - max(green, blue) > 0.25  # still red, not almost white


def test_chrome_differs_from_the_content_in_every_mode() -> None:
    for mode, _, res in MODES:
        for surface in ("page", "surface"):
            assert ratio(res["semantic.color.chrome.bg"], res[f"semantic.color.bg.{surface}"]) >= 1.05, (mode, surface)


def test_a_hover_nobody_sees_stops_the_build(tmp_path: Path) -> None:
    tokens = tmp_path / "tokens"
    shutil.copytree(TOKEN_DIR, tokens)
    dark = tokens / "themes/dark.json"
    text = dark.read_text(encoding="utf-8")
    dark.write_text(text.replace("neutral.750", "neutral.800"), encoding="utf-8")
    base = get_base(tokens)[1]
    with pytest.raises(InvalidError, match="Hover surface FAIL default/dark/"):
        contrast(tokens, base, overlays(tokens, base))


def test_optional_roles_are_never_missing() -> None:
    pairs = contrast_pairs(load_source_json(TOKEN_DIR / "contrast-pairs.json"))
    missing = missing_roles({}, pairs)
    assert missing and not [r for r in missing if ".chrome." in r or r.endswith("text.danger")]
