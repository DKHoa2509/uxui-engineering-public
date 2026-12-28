"""ADR 0004: a subtle ground that can be seen in every mode and preset, and picture sizes no pointer or density changes."""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from uxui_cli.kernel import InvalidError
from uxui_cli.tokens import build_outputs, combinations, preset_base_and_overlays, preset_names, ratio, verify_presets

ROOT = Path(__file__).resolve().parents[1]
TOKEN_DIR = ROOT / "tokens"
BG = "semantic.color.bg."
PICTURES = {"semantic.size.avatar": 36, "semantic.size.thumbnail": 64}


@pytest.mark.parametrize("preset", preset_names(TOKEN_DIR))
def test_the_subtle_ground_and_the_picture_sizes_in_every_mode(preset: str) -> None:
    base, layers = preset_base_and_overlays(TOKEN_DIR, preset)
    for mode, _, res in combinations(base, layers):
        least = 1.09 if "/dark/" in mode else 1.04
        assert all(ratio(res[f"{BG}subtle"], res[f"{BG}{on}"]) >= least for on in ("surface", "elevated")), mode
        assert {path: res[path]["value"] for path in PICTURES} == PICTURES, mode


def test_the_old_subtle_gray_of_clarity_fails_the_build(tmp_path: Path) -> None:
    td = Path(shutil.copytree(TOKEN_DIR, tmp_path / "tokens"))
    path = td / "presets/clarity/primitive.json"
    doc = json.loads(path.read_text(encoding="utf-8"))
    doc["primitive"]["color"]["neutral"]["850"]["$value"] = {"colorSpace": "srgb", "components": [0x1E / 255, 0x24 / 255, 0x30 / 255]}
    path.write_text(json.dumps(doc), encoding="utf-8")
    with pytest.raises(InvalidError, match=r"Subtle surface FAIL .*dark"):
        verify_presets(td)


def test_a_finger_does_not_change_a_picture() -> None:
    css = build_outputs(TOKEN_DIR, version="test")["tokens.css"]
    coarse = css.split("@media (pointer: coarse)")[1].split("\n}\n")[0]
    assert "--ds-semantic-size-control-small" in coarse
    assert "size-avatar" not in coarse and "size-thumbnail" not in coarse
