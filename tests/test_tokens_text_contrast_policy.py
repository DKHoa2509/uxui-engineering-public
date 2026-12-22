"""Text contrast beyond the opaque pairs: status text on row states, text role order, text on glass."""
from __future__ import annotations

import json
import shutil
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from uxui_cli.kernel import InvalidError, load_source_json
from uxui_cli.tokens import contrast, get_base, overlays, verify_presets

ROOT = Path(__file__).resolve().parents[1]
TOKEN_DIR = ROOT / "tokens"
STATUSES = ("success", "warning", "danger", "info")
ROW_BACKGROUNDS = ("page", "hover", "active")
TEXT_MINIMUM = 4.5


def _edited(tmp_path: Path, rel: str, edit: Callable[[dict[str, Any]], None]) -> Path:
    td = Path(shutil.copytree(TOKEN_DIR, tmp_path / "tokens"))
    doc = json.loads((td / rel).read_text(encoding="utf-8"))
    edit(doc)
    (td / rel).write_text(json.dumps(doc), encoding="utf-8")
    return td


def _check(td: Path) -> None:
    base = get_base(td)[1]
    contrast(td, base, overlays(td, base))
    verify_presets(td)


def test_status_text_is_checked_on_page_hover_and_active_backgrounds() -> None:
    wanted = {(f"semantic.color.status.{s}.fg", f"semantic.color.bg.{b}") for s in STATUSES for b in ROW_BACKGROUNDS}
    for rows in (load_source_json(TOKEN_DIR / "contrast-pairs.json"),
                 load_source_json(TOKEN_DIR / "coverage-contract.json")["requiredPairs"]):
        found = {(p["foreground"], p["background"]) for p in rows if p["minimum"] >= TEXT_MINIMUM}
        assert wanted <= found


def test_framework_tokens_and_presets_meet_the_text_policy() -> None:
    _check(TOKEN_DIR)


def test_status_text_too_weak_on_the_active_background_fails(tmp_path: Path) -> None:
    def base_red(doc: dict[str, Any]) -> None:
        del doc["primitive"]["color"]["danger"]

    with pytest.raises(InvalidError, match=r"Contrast FAIL .*status\.danger\.fg.*bg\.active"):
        _check(_edited(tmp_path, "presets/clarity/primitive.json", base_red))


def test_clarity_dark_without_its_secondary_text_override_fails(tmp_path: Path) -> None:
    def base_role(doc: dict[str, Any]) -> None:
        doc["semantic"]["color"]["text"]["secondary"]["$value"] = "{primitive.color.neutral.200}"

    with pytest.raises(InvalidError, match="Text role order"):
        _check(_edited(tmp_path, "presets/clarity/themes/dark.json", base_role))


def test_muted_text_stronger_than_secondary_text_fails(tmp_path: Path) -> None:
    def swap(doc: dict[str, Any]) -> None:
        doc["semantic"]["color"]["text"]["muted"]["$value"] = "{primitive.color.neutral.100}"

    with pytest.raises(InvalidError, match="Text role order"):
        _check(_edited(tmp_path, "themes/dark.json", swap))


@pytest.mark.parametrize("rel", ["semantic.json", "themes/dark.json"])
def test_glass_too_transparent_for_primary_text_fails(tmp_path: Path, rel: str) -> None:
    def thinner(doc: dict[str, Any]) -> None:
        doc["semantic"]["color"]["surface"]["glass"]["$value"] = "{primitive.color.probe-glass}"

    td = _edited(tmp_path, rel, thinner)
    path = td / "primitive.json"
    doc = json.loads(path.read_text(encoding="utf-8"))
    doc["primitive"]["color"]["probe-glass"] = {"$type": "color", "$description": "Glass too thin for text.", "$value": {
        "colorSpace": "srgb", "components": [0.5, 0.5, 0.5], "alpha": 0.2}}
    path.write_text(json.dumps(doc), encoding="utf-8")
    with pytest.raises(InvalidError, match="Glass text contrast"):
        _check(td)
