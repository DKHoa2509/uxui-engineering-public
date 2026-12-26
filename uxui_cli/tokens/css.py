"""Token outputs: CSS values, scoped CSS blocks, runtime CSS and the resolved bundle (Story 1.2b).

Story 8.5: `resolved_bundle` builds the bundle structure in memory; `tokens.bundle.json` stays a source-tree output.
"""
from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from ..kernel import DTCG_MARKER_KEY, InvalidError, comment_marker_line, dtcg_marker, dump_json
from .model import GENERIC_FONT_FAMILIES, REF, css_name, resolve
from .sources import Flat, catalog, combinations, get_base, overlays

# Palette values are 8-bit; tolerance for deciding a component float is an exact 8-bit value.
EIGHT_BIT_TOLERANCE = 1e-6
CHANNEL_MAX = 255
# The one generator of these outputs (AD-15); its marker is stamped into each output (Story 1.3).
GENERATOR = "tools/build_tokens.py"
TOKENS_CSS_HEADER = "/* Generated. Complete scope contract: explicit brand/theme/density on scope boundaries. */\n"
COLOR_SCHEME_CSS = ':root, [data-theme="light"] { color-scheme: light; }\n[data-theme="dark"] { color-scheme: dark; }\n'
_MARKER_LINE = comment_marker_line(GENERATOR, ".css") + "\n"
# A6-V3: the opaque glass fallback is `!important`, so no app selector, however specific or late, brings translucency
# back for a user who asked for none, or where the browser cannot blur. The forced-colors control border is `!important`
# for the same reason: a class that resets the border would leave a button without any visible boundary.
# ADR 0003: browsers draw `<small>` at 1/1.2 of its parent, so 11.67px in 14px text and 10px in 12px text. The floor only
# raises (.8333em is what the browser gives) and has no specificity: any unlayered rule of the app wins. It is in no `@layer`, so
# it wins over an app rule in one: a class on the `<small>` takes it out of the floor.
# alpha.13: forced colors take away the background that shows what is selected; an outline inside the box moves nothing and is
# not covered by a parent that clips. `!important`, because apps set `outline: none` on such items; double while focused, so
# the focus still shows. Highlight as a background would leave text of the item unreadable in Chromium and Firefox. A checkbox,
# a radio, a slider, a color and a file field keep the drawing of the browser: a border cut their own marks.
_SELECTED = ('[aria-pressed="true"], [aria-selected="true"], [aria-checked="true"], '
             '[aria-current]:not([aria-current="false"], [aria-current=""])')
RUNTIME_CSS = _MARKER_LINE + (
    "/* Runtime foundation; import alongside tokens.css. */\n"
    "@media (prefers-reduced-motion: reduce) {\n"
    "  *, *::before, *::after, *::backdrop { animation-duration: 0ms !important; animation-delay: 0ms !important; animation-iteration-count: 1 !important; transition-duration: 0ms !important; transition-delay: 0ms !important; scroll-behavior: auto !important; }\n"
    "}\n"
    "@media (prefers-reduced-transparency: reduce) {\n"
    "  [data-ds-glass] { background-color: var(--ds-semantic-color-bg-elevated) !important; backdrop-filter: none !important; -webkit-backdrop-filter: none !important; }\n"
    "}\n"
    "@supports not ((backdrop-filter: blur(1px)) or (-webkit-backdrop-filter: blur(1px))) {\n"
    "  [data-ds-glass] { background-color: var(--ds-semantic-color-bg-elevated) !important; }\n"
    "}\n"
    ":focus-visible {\n"
    "  outline: var(--ds-component-focus-width) solid var(--ds-semantic-color-focus-outer);\n"
    "  outline-offset: var(--ds-component-focus-offset);\n"
    "  box-shadow: 0 0 0 var(--ds-component-focus-offset) var(--ds-semantic-color-focus-inner);\n"
    "}\n"
    ":where(small:not([class])) { font-size: max(var(--ds-semantic-font-caption), .8333em); }\n"
    "@media (forced-colors: active) {\n"
    "  button, input:where(:not([type=\"checkbox\"], [type=\"radio\"], [type=\"range\"], [type=\"file\"], [type=\"color\"])), select, textarea, [data-ds-control] { border-style: solid !important; border-width: var(--ds-semantic-border-control-width) !important; border-color: ButtonText; }\n"
    "  [data-ds-glass] { background-color: Canvas !important; backdrop-filter: none !important; -webkit-backdrop-filter: none !important; border-style: solid; border-width: var(--ds-semantic-border-control-width); border-color: CanvasText; }\n"
    "  :focus-visible { outline-color: Highlight; box-shadow: none; }\n"
    f"  :where({_SELECTED}) {{ outline: 3px solid Highlight !important; outline-offset: -3px !important; }}\n"
    f"  :where({_SELECTED}):where(:focus-visible) {{ outline: 6px double Highlight !important; outline-offset: -6px !important; }}\n"
    "}\n"
)
BUNDLE_FORMAT = "local-resolved-bundle-not-dtcg-resolver-module"
# Generated resolved bundle: written into the source tree only, never shipped in the Runtime (Story 8.5, FR-31).
BUNDLE_FILE = "tokens.bundle.json"
# A11Y-003, RSP-004: with a finger, a control is at least 44x44 CSS px and its text 16px (iOS zooms into a smaller input),
# whatever the density. A token under its floor takes the primitive of the floor inside `(pointer: coarse)`.
COARSE_POINTER_MEDIA = "@media (pointer: coarse)"
COARSE_POINTER_FLOORS = {
    "semantic.size.control-height": "primitive.size.44", "semantic.size.control-small": "primitive.size.44",
    "semantic.size.control-large": "primitive.size.44", "semantic.size.hit-target": "primitive.size.44",
    "semantic.font.control": "primitive.font.size.16",
}
SHADOW_LENGTHS = ("offsetX", "offsetY", "blur", "spread")


def _color(v: dict[str, Any]) -> str:
    c = [round(x * CHANNEL_MAX) for x in v["components"]]
    a = v.get("alpha", 1)
    # Output exact sRGB component floats (0-255) for non-8-bit values; palette values are 8-bit.
    if all(abs(x * CHANNEL_MAX - y) < EIGHT_BIT_TOLERANCE for x, y in zip(v["components"], c)):
        return "#" + "".join(f"{x:02x}" for x in c) if a == 1 else f"rgba({c[0]}, {c[1]}, {c[2]}, {a:g})"
    return f"rgb({' '.join(f'{x * CHANNEL_MAX:.9g}' for x in v['components'])} / {a:g})"


def css_val(t: str, v: Any) -> str:
    if isinstance(v, str) and REF.fullmatch(v):
        return "var(" + css_name(REF.fullmatch(v).group(1)) + ")"
    if t == "color":
        return _color(v)
    if t in ("dimension", "duration"):
        return f"{v['value']:g}{v['unit']}"
    if t in ("number", "fontWeight"):
        return f"{v:g}"
    if t == "fontFamily":
        names = [v] if isinstance(v, str) else v
        return ", ".join(x if x in GENERIC_FONT_FAMILIES else json.dumps(x, ensure_ascii=False) for x in names)
    if t == "cubicBezier":
        return "cubic-bezier(" + ", ".join(f"{x:g}" for x in v) + ")"
    if t == "shadow" and isinstance(v, list):
        return ", ".join(css_val("shadow", x) for x in v)
    if t == "shadow":
        lengths = " ".join(css_val("dimension", v[k]) for k in SHADOW_LENGTHS)
        return ("inset " if v.get("inset") else "") + lengths + " " + css_val("color", v["color"])
    raise InvalidError("Unsupported CSS type " + t)


def block(selector: str, flat: Flat) -> str:
    body = "".join(f"  {css_name(k)}: {css_val(v['$type'], v['$value'])};\n" for k, v in sorted(flat.items()))
    return selector + " {\n" + body + "}\n"


def _modes(combos: list[tuple[str, Flat, dict[str, Any]]]) -> dict[str, Any]:
    return {
        key: {k: {"$type": flat[k]["$type"], "$value": v, "$description": flat[k]["$description"]} for k, v in res.items()}
        for key, flat, res in combos
    }


def resolved_bundle(token_dir: Path, *, version: str) -> dict[str, Any]:
    """Every declared mode tuple resolved, in memory: the structure `tokens.bundle.json` holds (Story 8.5)."""
    td = Path(token_dir)
    _, base = get_base(td)
    modes = _modes(list(combinations(base, overlays(td, base))))
    return {"version": version, "modes": modes, "axes": catalog(td), "format": BUNDLE_FORMAT}


def coarse_pointer_css(base: Flat, densities: Mapping[str, Flat]) -> str:
    """The `(pointer: coarse)` block: per scope, the control tokens under their floor (`COARSE_POINTER_FLOORS`).

    It follows every scoped block of the same specificity, so the source order makes it win."""
    rules = ""
    scopes = [(":root", base), *((f'[data-brand][data-theme][data-density="{name}"]', {**base, **flat})
                                 for name, flat in densities.items())]
    for selector, flat in scopes:
        resolved = resolve(flat)
        low = [(path, floor) for path, floor in COARSE_POINTER_FLOORS.items()
               if resolved[path]["value"] < resolved[floor]["value"]]
        if low:
            body = " ".join(f"{css_name(path)}: var({css_name(floor)});" for path, floor in low)
            rules += f"  {selector} {{ {body} }}\n"
    return f"{COARSE_POINTER_MEDIA} {{\n{rules}}}\n" if rules else ""


def build_outputs(token_dir: Path, *, version: str) -> dict[str, str]:
    """File name -> content for `tokens.json`, `tokens.css`, `runtime.css`, `tokens.bundle.json`."""
    td = Path(token_dir)
    doc, base = get_base(td)
    ov = overlays(td, base)
    css = _MARKER_LINE + TOKENS_CSS_HEADER + block(":root", base)
    combos = list(combinations(base, ov))
    for key, flat, _ in combos:
        b, t, d = key.split("/")
        css += block(f'[data-brand="{b}"][data-theme="{t}"][data-density="{d}"]', flat)
    css += coarse_pointer_css(base, ov["density"]) + COLOR_SCHEME_CSS
    bundle = {"version": version, "modes": _modes(combos), "axes": catalog(td), "format": BUNDLE_FORMAT}
    # DTCG output carries its marker in root `$extensions`; the bundle has no schema, so no marker.
    stamped = {"$extensions": {DTCG_MARKER_KEY: dtcg_marker(GENERATOR)}, **doc}
    from .presets import build_all_preset_outputs

    return {
        "tokens.json": dump_json(stamped),
        "tokens.css": css,
        "runtime.css": RUNTIME_CSS,
        BUNDLE_FILE: dump_json(bundle),
        **build_all_preset_outputs(td),
    }
