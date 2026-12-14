"""Static SVG safety check of Verify gói: safe element/attribute allow-list, no active or external content.

Moved from alpha.1 `tools/verify.py:svg` (Story 1.2c); error text is unchanged, errors are `InvalidError`.
"""
from __future__ import annotations

import re
from pathlib import Path

from defusedxml import ElementTree

from uxui_cli.kernel import require

SVG_NS = "http://www.w3.org/2000/svg"
# Upper bound on an SVG asset in the package; larger files are rejected before parsing.
SVG_MAX_BYTES = 2_000_000
SAFE_TAG = frozenset({
    "svg", "title", "desc", "g", "rect", "circle", "ellipse", "line", "path", "polyline", "polygon", "text",
    "tspan", "defs", "linearGradient", "radialGradient", "stop", "clipPath", "mask", "pattern",
})
SAFE_ATTR = frozenset({
    "viewBox", "role", "aria-label", "aria-labelledby", "aria-hidden", "id", "width", "height", "x", "y",
    "x1", "y1", "x2", "y2", "cx", "cy", "r", "rx", "ry", "fx", "fy", "d", "points", "fill", "fill-opacity",
    "stroke", "stroke-width", "stroke-linecap", "stroke-linejoin", "stroke-opacity", "stroke-dasharray",
    "opacity", "transform", "font-family", "font-size", "font-weight", "text-anchor", "dominant-baseline",
    "offset", "stop-color", "stop-opacity", "gradientUnits", "gradientTransform", "clip-path",
    "clipPathUnits", "mask", "maskUnits", "patternUnits", "patternTransform", "preserveAspectRatio",
})
_ACTIVE_VALUE_RE = re.compile(r"(?i)javascript:|data:|https?:|@import|expression\s*\(")
_URL_REF_RE = re.compile(r"url\((.*?)\)", re.I)
_LOCAL_REF_RE = re.compile(r"#[A-Za-z_][\w.-]*")


def check_svg(path: Path) -> bool:
    raw = Path(path).read_bytes()
    require(len(raw) < SVG_MAX_BYTES, "SVG size limit " + path.name)
    upper = raw.upper()
    require(
        b"<!DOCTYPE" not in upper and b"<!ENTITY" not in upper and b"<?XML-STYLESHEET" not in upper,
        "Active XML construct " + path.name,
    )
    root = ElementTree.fromstring(raw)
    require(root.tag == "{" + SVG_NS + "}svg", "Invalid SVG root")
    require("viewBox" in root.attrib, "SVG viewBox required")
    ids: set[str] = set()
    refs: list[str] = []
    for el in root.iter():
        require(
            el.tag.startswith("{" + SVG_NS + "}") and el.tag.split("}")[-1] in SAFE_TAG,
            "SVG disallowed element " + str(el.tag),
        )
        for k, v in el.attrib.items():
            require(k in SAFE_ATTR, "SVG disallowed attribute " + k)
            require(not _ACTIVE_VALUE_RE.search(v), "SVG active/external content")
            for match in _URL_REF_RE.finditer(v):
                ref = match[1].strip(" \"'")
                require(_LOCAL_REF_RE.fullmatch(ref), "SVG external ref")
                refs.append(ref[1:])
            if k == "id":
                require(v not in ids, "SVG duplicate ID")
                ids.add(v)
    require(set(refs) <= ids, "SVG missing local reference")
    return True
