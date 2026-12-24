"""Build-time visual presets (`tokens/presets/<name>/`): curated, Framework-verified aesthetic overlays.

A visual preset tunes existing primitive, semantic and theme tokens (brand palette, neutral surfaces,
concentric radii, elevation shadows, motion easing, typography and opt-in glass blur) while preserving
the three runtime mode axes (`[data-brand][data-theme][data-density]`), every token layer rule and
every WCAG 2.2 AA contrast pair across all declared mode combinations.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from ..kernel import InvalidError, load_source_json, require, source_inside
from .css import _MARKER_LINE, COARSE_POINTER_FLOORS, block, coarse_pointer_css
from .model import NAME, check_layers, flatten
from .sources import OVERLAY_SCOPES, Flat, combinations, get_base, overlays
from .wcag import contrast

DEFAULT_PRESET = "default"
PRESETS_DIR = "presets"
MANIFEST_FILE = "manifest.json"
PRESET_CSS_FILE = "preset.css"
_ALLOWED_SINGLE_FILES = ("primitive.json", "semantic.json")


def _preset_dir(token_dir: Path, name: str) -> Path:
    require(NAME.fullmatch(name) and name != DEFAULT_PRESET, f"Invalid preset name: {name}")
    return source_inside(Path(token_dir) / PRESETS_DIR, name)


def preset_catalog(token_dir: Path) -> dict[str, dict[str, Any]]:
    """Return `preset_name -> manifest` (always includes `"default"` plus every preset under `tokens/presets/`)."""
    td = Path(token_dir)
    out: dict[str, dict[str, Any]] = {
        DEFAULT_PRESET: {
            "name": DEFAULT_PRESET,
            "description": "Default UXUI Engineering visual language.",
            "provenance": "UXUI Engineering canonical base tokens",
            "files": [],
        }
    }
    pdir = td / PRESETS_DIR
    if not pdir.is_dir():
        return out
    for entry in sorted(pdir.iterdir()):
        if not entry.is_dir():
            continue
        name = entry.name
        require(NAME.fullmatch(name) and name != DEFAULT_PRESET, f"Invalid preset directory name: {name}")
        manifest = load_source_json(source_inside(entry, MANIFEST_FILE))
        require(isinstance(manifest, dict), f"Preset manifest must be a JSON object: {name}")
        require(manifest.get("name") == name, f"Preset manifest name mismatch: {name}")
        require(isinstance(manifest.get("description"), str) and bool(manifest["description"].strip()),
                f"Preset manifest missing description: {name}")
        require(isinstance(manifest.get("provenance"), str) and bool(manifest["provenance"].strip()),
                f"Preset manifest missing provenance: {name}")
        files = manifest.get("files")
        require(isinstance(files, list) and all(isinstance(f, str) for f in files),
                f"Preset manifest files must be a list of relative paths: {name}")
        declared = set(files)
        require(len(declared) == len(files), f"Duplicate preset file entry: {name}")
        for rel in files:
            valid_top = rel in _ALLOWED_SINGLE_FILES
            valid_theme = rel.startswith("themes/") and rel.endswith(".json") and rel.count("/") == 1
            require(valid_top or valid_theme, f"Disallowed preset override file {rel} in {name}")
            source_inside(entry, rel)
        actual_json = {
            p.relative_to(entry).as_posix()
            for p in entry.rglob("*.json")
            if p.relative_to(entry).as_posix() != MANIFEST_FILE
        }
        require(actual_json == declared, f"Undeclared or missing preset files in {name}")
        out[name] = manifest
    return out


def preset_names(token_dir: Path) -> list[str]:
    """Sorted list of available preset names (including `"default"`)."""
    return sorted(preset_catalog(token_dir))


def preset_base_and_overlays(token_dir: Path, preset_name: str | None) -> tuple[Flat, dict[str, dict[str, Flat]]]:
    """Return `(base_flat, overlays_dict)` for `preset_name` (`None` or `"default"` = base tokens)."""
    td = Path(token_dir)
    _, base = get_base(td)
    ov = overlays(td, base)
    if not preset_name or preset_name == DEFAULT_PRESET:
        return base, ov
    cat = preset_catalog(td)
    if preset_name not in cat:
        raise InvalidError(f"Unknown visual preset: {preset_name}")
    manifest = cat[preset_name]
    pdir = _preset_dir(td, preset_name)
    preset_base: Flat = dict(base)
    preset_ov: dict[str, dict[str, Flat]] = {
        axis: {mode: dict(vals) for mode, vals in modes.items()}
        for axis, modes in ov.items()
    }
    for rel in manifest["files"]:
        flat = flatten(load_source_json(source_inside(pdir, rel)))
        if rel == "primitive.json":
            for k, v in flat.items():
                require(k.startswith("primitive.") and k in base and v["$type"] == base[k]["$type"],
                        f"Invalid preset primitive override {k} in {preset_name}")
            preset_base.update(flat)
        elif rel == "semantic.json":
            for k, v in flat.items():
                require(k.startswith("semantic.") and k in base and v["$type"] == base[k]["$type"],
                        f"Invalid preset semantic override {k} in {preset_name}")
            preset_base.update(flat)
        elif rel.startswith("themes/"):
            theme_name = Path(rel).stem
            require(theme_name in preset_ov["theme"], f"Unknown preset theme {theme_name} in {preset_name}")
            for k, v in flat.items():
                require(k in base and v["$type"] == base[k]["$type"], f"Invalid preset theme target {k} in {preset_name}")
                require(k.startswith(OVERLAY_SCOPES["theme"]), f"Unexpected preset theme scope {k} in {preset_name}")
            preset_ov["theme"][theme_name].update(flat)
    check_layers(preset_base)
    for axis_modes in preset_ov.values():
        for mode_flat in axis_modes.values():
            check_layers({**preset_base, **mode_flat})
    return preset_base, preset_ov


def _delta_flat(base_flat: Flat, preset_flat: Flat) -> Flat:
    """Only tokens whose generated CSS declaration differs from the base `tokens.css` block."""
    from .css import css_val
    return {
        k: v for k, v in preset_flat.items()
        if k not in base_flat or css_val(v["$type"], v["$value"]) != css_val(base_flat[k]["$type"], base_flat[k]["$value"])
    }


def build_preset_css(token_dir: Path, preset_name: str) -> str:
    """Compile `tokens/presets/<preset_name>/preset.css` as a scoped delta imported right after `tokens.css`."""
    td = Path(token_dir)
    _, default_base = get_base(td)
    default_ov = overlays(td, default_base)
    preset_base, preset_ov = preset_base_and_overlays(td, preset_name)
    header = (
        _MARKER_LINE
        + f"/* Visual preset: {preset_name}. Import immediately after tokens/tokens.css and before app styles + runtime.css. */\n"
    )
    css = header
    root_delta = _delta_flat(default_base, preset_base)
    coarse = bool(set(root_delta) & set(COARSE_POINTER_FLOORS))
    if root_delta:
        css += block(":root", root_delta)
    default_combos = {key: flat for key, flat, _ in combinations(default_base, default_ov)}
    for key, flat, _ in combinations(preset_base, preset_ov):
        delta = _delta_flat(default_combos[key], flat)
        if delta:
            b, t, d = key.split("/")
            css += block(f'[data-brand="{b}"][data-theme="{t}"][data-density="{d}"]', delta)
            coarse = coarse or bool(set(delta) & set(COARSE_POINTER_FLOORS))
    # A preset that sets a control size comes after the coarse block of `tokens.css`: raise it again here.
    return css + (coarse_pointer_css(preset_base, preset_ov["density"]) if coarse else "")


def build_all_preset_outputs(token_dir: Path) -> dict[str, str]:
    """Return relative paths under `tokens/` -> generated CSS for every named visual preset."""
    td = Path(token_dir)
    return {
        f"{PRESETS_DIR}/{name}/{PRESET_CSS_FILE}": build_preset_css(td, name)
        for name in preset_names(td)
        if name != DEFAULT_PRESET
    }


def verify_presets(token_dir: Path) -> dict[str, dict[str, Any]]:
    """Verify every named visual preset: layers, all mode combinations, WCAG contrast pairs and CSS drift."""
    td = Path(token_dir)
    summary: dict[str, dict[str, Any]] = {}
    for name in preset_names(td):
        if name == DEFAULT_PRESET:
            continue
        preset_base, preset_ov = preset_base_and_overlays(td, name)
        checked = contrast(td, preset_base, preset_ov)
        summary[name] = {
            "modes": len(list(combinations(preset_base, preset_ov))),
            "contrastChecks": len(checked),
            "lowestContrast": min(x["ratio"] for x in checked),
        }
    return summary
