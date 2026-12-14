"""Read the token source directory: base layers, mode catalog, overlays, mode combinations (Story 1.2b).

Every function takes the token directory as a parameter; none locates the Framework root itself.
"""
from __future__ import annotations

from collections.abc import Iterator
from itertools import product
from pathlib import Path
from typing import Any

from ..kernel import load_source_json, require, source_inside
from .model import META, NAME, check_layers, css_name, flatten, resolve

BASE = ("primitive.json", "semantic.json", "component.json")
# Mode axes, their required default mode, and the folder holding each axis' overlay files.
AXIS_DEFAULTS = (("brand", "default"), ("theme", "light"), ("density", "comfortable"))
AXIS_FOLDERS = {"brand": "brands", "theme": "themes", "density": "density"}
# Token paths an overlay on each axis may change.
OVERLAY_SCOPES = {
    "brand": ("primitive.color.brand.",),
    "theme": ("semantic.color.", "semantic.shadow."),
    "density": ("semantic.size.", "semantic.space.", "semantic.font."),
}

Flat = dict[str, dict[str, Any]]


def get_base(token_dir: Path) -> tuple[dict[str, Any], Flat]:
    td = Path(token_dir)
    flat: Flat = {}
    docs: dict[str, Any] = {}
    for f in BASE:
        doc = load_source_json(td / f)
        layer = f.split(".")[0]
        require(set(doc) - META == {layer}, "Unexpected root layer " + f)
        x = flatten(doc)
        require(not (set(flat) & set(x)), "Duplicate token across layers")
        flat.update(x)
        docs[layer] = doc[layer]
    check_layers(flat)
    require(len({css_name(k) for k in flat}) == len(flat), "CSS name collision")
    return docs, flat


def catalog(token_dir: Path) -> dict[str, dict[str, str | None]]:
    td = Path(token_dir)
    c = load_source_json(td / "modes.json")
    require(set(c) == {"brand", "theme", "density"}, "Invalid mode axes")
    for axis, default in AXIS_DEFAULTS:
        require(c[axis].get(default) is None and default in c[axis], "Missing default " + axis)
        require(len(c[axis]) > 0, "Empty axis " + axis)
        for name, f in c[axis].items():
            require(NAME.fullmatch(name), "Bad mode name " + name)
            if f is not None:
                require(
                    isinstance(f, str) and f.startswith(AXIS_FOLDERS[axis] + "/") and f.endswith(".json"),
                    "Bad overlay path",
                )
                source_inside(td, f)
    for axis, folder in AXIS_FOLDERS.items():
        declared = {f for f in c[axis].values() if f is not None}
        actual = {x.relative_to(td).as_posix() for x in (td / folder).glob("*.json")}
        require(actual == declared, "Undeclared or missing " + axis + " overlay")
    return c


def overlays(token_dir: Path, base: Flat) -> dict[str, dict[str, Flat]]:
    td = Path(token_dir)
    c = catalog(td)
    out: dict[str, dict[str, Flat]] = {axis: {} for axis in c}
    for axis, modes in c.items():
        for name, f in modes.items():
            x = flatten(load_source_json(source_inside(td, f))) if f is not None else {}
            for k, v in x.items():
                require(k in base and v["$type"] == base[k]["$type"], "Invalid overlay target " + k)
                require(k.startswith(OVERLAY_SCOPES[axis]), "Unexpected overlay scope " + k)
            check_layers({**base, **x})
            out[axis][name] = x
    return out


def combinations(base: Flat, ov: dict[str, dict[str, Flat]]) -> Iterator[tuple[str, Flat, dict[str, Any]]]:
    for brand, theme, density in product(ov["brand"], ov["theme"], ov["density"]):
        flat = {**base, **ov["brand"][brand], **ov["theme"][theme], **ov["density"][density]}
        yield f"{brand}/{theme}/{density}", flat, resolve(flat)
