"""ADR 0003: controls fit their size, 16px titles, a selection edge, status icons, quiet danger, small text."""
from __future__ import annotations

import json
import re
import shutil
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from uxui_cli.kernel import InvalidError, load_source_json
from uxui_cli.tokens import (RUNTIME_CSS, check_control_box, combinations, contrast, contrast_pairs, control_boxes, get_base,
                             missing_roles, overlays, preset_base_and_overlays, preset_names, ratio, verify_presets)

ROOT = Path(__file__).resolve().parents[1]
TOKEN_DIR = ROOT / "tokens"
PRESETS = preset_names(TOKEN_DIR)
COLOR = "semantic.color."
STATUSES = ("success", "warning", "danger", "info")
SMALL, NORMAL, LARGE = "semantic.size.control-small", "semantic.size.control-height", "semantic.size.control-large"
SMALL_PADDING = "semantic.space.control-small-padding-y"
ROOT_FONT_PX = 16  # initial font size of `rem`
EDGE_MIN, TEXT_MIN = 3, 4.5
# (density, pointer) -> (height, limit) in px of control-small, control-height and control-large.
BOXES = {
    ("comfortable", "fine"): ((34, 36), (38, 44), (38, 52)),
    ("compact", "fine"): ((31, 32), (35, 36), (35, 44)),
    ("touch", "fine"): ((34, 44), (38, 48), (38, 56)),
    ("comfortable", "coarse"): ((34, 44), (38, 44), (38, 52)),
    ("compact", "coarse"): ((34, 44), (38, 44), (38, 44)),
    ("touch", "coarse"): ((34, 44), (38, 48), (38, 56)),
}


def _modes(preset: str) -> list[tuple[str, dict[str, Any]]]:
    base, layers = preset_base_and_overlays(TOKEN_DIR, preset)
    return [(mode, res) for mode, _, res in combinations(base, layers)]


def _px(size: dict[str, Any]) -> float:
    return size["value"] * (ROOT_FONT_PX if size["unit"] == "rem" else 1)


def _edited(tmp_path: Path, rel: str, edit: Callable[[dict[str, Any]], None]) -> Path:
    td = Path(shutil.copytree(TOKEN_DIR, tmp_path / "tokens"))
    doc = json.loads((td / rel).read_text(encoding="utf-8"))
    edit(doc)
    (td / rel).write_text(json.dumps(doc), encoding="utf-8")
    return td


def _check(td: Path) -> None:
    base = get_base(td)[1]
    contrast(td, base, overlays(td, base))


def _pairs(name: str) -> dict[tuple[str, str], dict[str, Any]]:
    rows = load_source_json(TOKEN_DIR / name)
    return {(p["foreground"], p["background"]): p for p in (rows if isinstance(rows, list) else rows["requiredPairs"])}


# --- Control box ---------------------------------------------------------------------------------------------


@pytest.mark.parametrize("preset", PRESETS)
@pytest.mark.parametrize(("density", "pointer"), list(BOXES))
def test_every_control_fits_its_size(preset: str, density: str, pointer: str) -> None:
    modes = [res for mode, res in _modes(preset) if mode.endswith(f"/{density}")]
    assert modes
    for res in modes:
        found = {b.size: (b.height, b.limit) for b in control_boxes(res) if b.pointer == pointer}
        assert found == dict(zip((SMALL, NORMAL, LARGE), BOXES[density, pointer]))


def test_a_small_control_with_the_normal_padding_stops_the_build(tmp_path: Path) -> None:
    def normal_padding(doc: dict[str, Any]) -> None:
        doc["semantic"]["space"]["control-small-padding-y"]["$value"] = "{primitive.space.control-padding-y}"

    with pytest.raises(InvalidError, match=r"Control box FAIL .* = 3[58]px > semantic\.size\.control-small 3[26]px"):
        _check(_edited(tmp_path, "semantic.json", normal_padding))


def test_the_message_names_the_parts_of_the_sum() -> None:
    compact = dict(_modes("default"))["default/light/compact"]
    with pytest.raises(InvalidError) as error:
        check_control_box("default/light/compact", {**compact, SMALL_PADDING: {"value": 6, "unit": "px"}})
    assert str(error.value) == (
        "Control box FAIL default/light/compact (fine pointer): font 14px x line height 1.5 + 2 x 6px padding + "
        "2 x 1px border = 35px > semantic.size.control-small 32px")


def test_a_control_that_only_fits_with_a_mouse_stops_the_build() -> None:
    """With a finger the text is 16px: a line height the 14px text of `compact` can afford is too much there."""
    compact = dict(_modes("default"))["default/light/compact"]
    # control-height: 14 x 2 + 12 + 2 = 42 fits 42 with a mouse; 16 x 2 + 12 + 2 = 46 does not fit 44 with a finger.
    roomy = {**compact, "semantic.font.line-height.body": 2, "semantic.space.control-padding-y": {"value": 6, "unit": "px"},
             SMALL_PADDING: {"value": 1, "unit": "px"}, NORMAL: {"value": 42, "unit": "px"}}
    with pytest.raises(InvalidError, match=r"\(coarse pointer\).* = 46px > semantic\.size\.control-height 44px"):
        check_control_box("default/light/compact", roomy)


def test_the_gate_also_reads_a_preset(tmp_path: Path) -> None:
    def tall_line(doc: dict[str, Any]) -> None:
        doc["primitive"].setdefault("font", {})["line-height"] = {
            "normal": {"$type": "number", "$description": "Too tall for a control.", "$value": 1.75}}

    td = _edited(tmp_path, "presets/clarity/primitive.json", tall_line)
    _check(td)
    with pytest.raises(InvalidError, match="Control box FAIL"):
        verify_presets(td)


def test_a_missing_token_is_named() -> None:
    res = dict(_modes("default"))["default/light/compact"]
    with pytest.raises(InvalidError, match=f"missing token {re.escape(SMALL_PADDING)}"):
        check_control_box("default/light/compact", {k: v for k, v in res.items() if k != SMALL_PADDING})


def test_inputs_of_the_enterprise_consumer_use_the_padding_the_gate_measures() -> None:
    css = (ROOT / "consumers/enterprise/src/app.css").read_text(encoding="utf-8")
    rule = next(line for line in css.splitlines() if line.startswith("input,textarea,select {"))
    assert re.findall(r"padding-block:\s*([^;]+);", rule) == ["var(--ds-semantic-space-control-padding-y)"]


# --- Text sizes ----------------------------------------------------------------------------------------------


@pytest.mark.parametrize("preset", PRESETS)
def test_title_is_16px_in_every_mode(preset: str) -> None:
    assert {_px(res["semantic.font.title"]) for _, res in _modes(preset)} == {16}


def test_small_text_has_a_floor_an_unlayered_app_rule_overrides() -> None:
    """`:where` has no specificity, and a `<small>` with a class is left to the app. The rule is in no cascade layer, so it wins
    over an app rule in one: ADR 0003 and the changelog say so."""
    rules = [line for line in RUNTIME_CSS.splitlines() if "small" in line]
    assert rules == [":where(small:not([class])) { font-size: max(var(--ds-semantic-font-caption), .8333em); }"]
    assert (TOKEN_DIR / "runtime.css").read_text(encoding="utf-8") == RUNTIME_CSS
    assert "@layer" not in RUNTIME_CSS
    adr = (ROOT / "docs/adr/0003-selection-edge-status-icon-control-box.md").read_text(encoding="utf-8")
    assert "cascade layer" in adr


# --- Colour roles --------------------------------------------------------------------------------------------


@pytest.mark.parametrize("preset", PRESETS)
def test_quiet_danger_is_readable_and_its_edge_visible(preset: str) -> None:
    """No declared pair holds the edge on hover and active (ADR 0003): both roles may already be in a Token bridge."""
    quiet = "component.button.danger-quiet."
    for mode, res in _modes(preset):
        for ground in ("hover", "active"):
            assert res[quiet + ground] == res[f"{COLOR}bg.{ground}"]
            assert ratio(res[quiet + "border"], res[quiet + ground]) >= EDGE_MIN, (mode, ground)
            assert ratio(res[quiet + "fg"], res[quiet + ground]) >= TEXT_MIN, (mode, ground)
    declared = _pairs("contrast-pairs.json")
    assert not [g for g in ("hover", "active") if (f"{COLOR}action.danger.border", f"{COLOR}bg.{g}") in declared]


def _new_pairs() -> set[tuple[str, str]]:
    plain = ("bg.page", "bg.surface", "bg.subtle", "bg.elevated", "bg.hover", "selection.bg", "chrome.bg")
    edges = {("selection.border", ground) for ground in (*plain, "chrome.selected-bg")}
    icons = {(f"status.{s}.icon", ground) for s in STATUSES for ground in (*plain, "bg.active", f"status.{s}.bg")}
    return {(COLOR + foreground, COLOR + background) for foreground, background in edges | icons}


def test_selection_edge_and_status_icons_are_declared_optional_pairs() -> None:
    wanted = _new_pairs()
    assert len(wanted) == 44
    for name in ("contrast-pairs.json", "coverage-contract.json"):
        rows = _pairs(name)
        found = {key: p for key, p in rows.items() if key[0].endswith((".icon", "selection.border"))}
        assert set(found) == wanted, name
        assert all(p["optional"] is True and p["minimum"] == EDGE_MIN for p in found.values()), name


@pytest.mark.parametrize("preset", PRESETS)
def test_selection_edge_and_status_icons_are_visible_in_every_mode(preset: str) -> None:
    for mode, res in _modes(preset):
        for foreground, background in _new_pairs():
            assert ratio(res[foreground], res[background]) >= EDGE_MIN, (mode, foreground, background)


def test_a_bridge_without_the_new_roles_misses_nothing() -> None:
    pairs = contrast_pairs(load_source_json(TOKEN_DIR / "contrast-pairs.json"))
    missing = missing_roles({}, pairs)
    assert missing and not [r for r in missing if r.endswith((".icon", "selection.border"))]


def test_the_contract_keeps_the_new_tokens() -> None:
    required = set(load_source_json(TOKEN_DIR / "coverage-contract.json")["requiredTokens"])
    assert {SMALL_PADDING, "semantic.font.title", f"{COLOR}selection.border",
            *(f"{COLOR}status.{s}.icon" for s in STATUSES),
            *(f"component.button.danger-quiet.{part}" for part in ("fg", "border", "hover", "active"))} <= required
