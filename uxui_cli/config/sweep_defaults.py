"""Defaults of the Check `raw-literal-sweep` (Story 6.9b; FR-22, FR-23; AD-9, AD-10, AD-11): part of the one defaults
module of `config` (split from `defaults.py` by size). No config key reads, shortens or extends any list here; the
verify sweep and its tests read them only through the `config` barrel.
"""
from __future__ import annotations

from .defaults import UI_FILE_SUFFIXES

# --- What is swept (AD-10) -----------------------------------------------------------------------------------------
# Every File UI suffix, the JS and TS groups; standalone `.svg` is an asset and is not swept (owner decision 2026-12-12).
SWEEP_CODE_SUFFIXES: frozenset[str] = frozenset({".js", ".mjs", ".cjs", ".ts", ".mts", ".cts"})
SWEEP_SUFFIXES: frozenset[str] = frozenset(UI_FILE_SUFFIXES | SWEEP_CODE_SUFFIXES)
# Tailwind and PostCSS config files are swept whatever their suffix, even when no Framework config reader uses them.
SWEEP_CONFIG_NAME_PREFIXES: tuple[str, ...] = ("tailwind.config.", "postcss.config.")
# Suffix families of the lexer (AD-11 position rules).
CSS_FAMILY_SUFFIXES: frozenset[str] = frozenset({".css", ".scss", ".sass", ".less", ".pcss", ".postcss", ".styl",
                                                 ".stylus"})
MARKUP_SUFFIXES: frozenset[str] = frozenset({".html", ".htm", ".vue", ".svelte", ".astro", ".mdx"})

# --- Literals (AD-11) ----------------------------------------------------------------------------------------------
CSS_COLOR_FUNCTIONS: frozenset[str] = frozenset({"rgb", "rgba", "hsl", "hsla", "hwb", "lab", "lch", "oklab", "oklch",
                                                 "color", "color-mix"})
# Hex digits of a colour hash token (`#rgb`, `#rgba`, `#rrggbb`, `#rrggbbaa`).
HEX_COLOR_LENGTHS: frozenset[int] = frozenset({3, 4, 6, 8})
# Every CSS length unit (CSS Values 4): a dimension in one of them is a length literal.
CSS_LENGTH_UNITS: frozenset[str] = frozenset({
    "px", "rem", "em", "ex", "ch", "cap", "ic", "lh", "rlh", "rex", "rch", "ric", "rcap", "vw", "vh", "vi", "vb",
    "vmin", "vmax", "svw", "svh", "svi", "svb", "svmin", "svmax", "lvw", "lvh", "lvi", "lvb", "lvmin", "lvmax", "dvw",
    "dvh", "dvi", "dvb", "dvmin", "dvmax", "cqw", "cqh", "cqi", "cqb", "cqmin", "cqmax", "cm", "mm", "q", "in", "pt",
    "pc",
})
# Keywords that are never a colour literal (AD-11).
NOT_COLOR_KEYWORDS: frozenset[str] = frozenset({"transparent", "currentcolor", "inherit", "initial", "unset",
                                                "revert", "none"})
# CSS Color 4 named colours (lower case), minus `NOT_COLOR_KEYWORDS`.
CSS_NAMED_COLORS: frozenset[str] = frozenset("""
aliceblue antiquewhite aqua aquamarine azure beige bisque black blanchedalmond blue blueviolet brown burlywood
cadetblue chartreuse chocolate coral cornflowerblue cornsilk crimson cyan darkblue darkcyan darkgoldenrod darkgray
darkgreen darkgrey darkkhaki darkmagenta darkolivegreen darkorange darkorchid darkred darksalmon darkseagreen
darkslateblue darkslategray darkslategrey darkturquoise darkviolet deeppink deepskyblue dimgray dimgrey dodgerblue
firebrick floralwhite forestgreen fuchsia gainsboro ghostwhite gold goldenrod gray green greenyellow grey honeydew
hotpink indianred indigo ivory khaki lavender lavenderblush lawngreen lemonchiffon lightblue lightcoral lightcyan
lightgoldenrodyellow lightgray lightgreen lightgrey lightpink lightsalmon lightseagreen lightskyblue lightslategray
lightslategrey lightsteelblue lightyellow lime limegreen linen magenta maroon mediumaquamarine mediumblue mediumorchid
mediumpurple mediumseagreen mediumslateblue mediumspringgreen mediumturquoise mediumvioletred midnightblue mintcream
mistyrose moccasin navajowhite navy oldlace olive olivedrab orange orangered orchid palegoldenrod palegreen
paleturquoise palevioletred papayawhip peachpuff peru pink plum powderblue purple rebeccapurple red rosybrown
royalblue saddlebrown salmon sandybrown seagreen seashell sienna silver skyblue slateblue slategray slategrey snow
springgreen steelblue tan teal thistle tomato turquoise violet wheat white whitesmoke yellow yellowgreen
""".split()) - NOT_COLOR_KEYWORDS
# CSS keywords a value made only of lengths, colours, numbers and keywords may hold (AD-11 condition (a)).
CSS_VALUE_KEYWORDS: frozenset[str] = frozenset({
    "solid", "dashed", "dotted", "double", "groove", "ridge", "inset", "outset", "hidden", "none", "auto", "inherit",
    "initial", "unset", "revert", "transparent", "currentcolor", "thin", "medium", "thick", "normal", "bold",
    "bolder", "lighter", "italic", "oblique", "center", "top", "bottom", "left", "right", "repeat", "no-repeat",
    "cover", "contain", "important", "in", "srgb", "oklch", "oklab", "hsl", "display-p3", "to",
})

# --- Positions (AD-11 condition (c)) -------------------------------------------------------------------------------
_SIDES = ("top", "right", "bottom", "left", "block", "inline", "block-start", "block-end", "inline-start",
          "inline-end")
_CORNERS = ("top-left", "top-right", "bottom-left", "bottom-right", "start-start", "start-end", "end-start",
            "end-end")
# CSS properties (kebab-case) whose value can carry a colour. A key or attribute of another CSS property cannot hide a
# colour or a length, so neither its literal nor its dynamic value matters to the sweep (decision recorded in the
# story notes): the property lists are the colour- and length-carrying CSS properties.
CSS_COLOR_PROPERTIES: frozenset[str] = frozenset({
    "color", "background", "background-color", "background-image", "border", "border-color", "outline",
    "outline-color", "text-decoration", "text-decoration-color", "text-emphasis", "text-emphasis-color",
    "caret-color", "accent-color", "column-rule", "column-rule-color", "box-shadow", "text-shadow", "fill", "stroke",
    "stop-color", "flood-color", "lighting-color", "scrollbar-color", "-webkit-text-fill-color",
    "-webkit-tap-highlight-color", "-webkit-text-stroke", "-webkit-text-stroke-color",
    *(f"border-{s}" for s in _SIDES), *(f"border-{s}-color" for s in _SIDES),
})
# CSS properties (kebab-case) whose value can carry a length; a bare number at such an object key is px (AD-11).
CSS_LENGTH_PROPERTIES: frozenset[str] = frozenset({
    "width", "height", "min-width", "max-width", "min-height", "max-height", "inline-size", "block-size",
    "min-inline-size", "max-inline-size", "min-block-size", "max-block-size", "padding", "margin", "gap", "row-gap",
    "column-gap", "grid-gap", "top", "right", "bottom", "left", "inset", "inset-block", "inset-inline",
    "border-width", "border-radius", "border-spacing", "outline-width", "outline-offset", "font-size", "line-height",
    "letter-spacing", "word-spacing", "text-indent", "flex-basis", "grid-template-columns", "grid-template-rows",
    "grid-auto-columns", "grid-auto-rows", "translate", "transform", "box-shadow", "text-shadow", "font", "border",
    "outline", "column-width", "background-size", "background-position", "stroke-width", "perspective",
    "text-underline-offset", "text-decoration-thickness", "mask-size", "flex", "scroll-margin", "scroll-padding",
    *(f"{p}-{s}" for p in ("padding", "margin", "scroll-margin", "scroll-padding", "inset", "border") for s in _SIDES),
    *(f"border-{s}-width" for s in _SIDES), *(f"border-{c}-radius" for c in _CORNERS),
})
CSS_PROPERTY_NAMES: frozenset[str] = CSS_COLOR_PROPERTIES | CSS_LENGTH_PROPERTIES
# Object keys as common in data as in style (a window size, a rectangle, an image size): a bare number or a dynamic value
# there is style only when something else in the file says so (`verify.sweep.js_style_objects`).
GEOMETRY_KEYS: frozenset[str] = frozenset({"width", "height", "minWidth", "maxWidth", "minHeight", "maxHeight", "top",
                                           "right", "bottom", "left"})
# Keys data has as often as style, besides the geometry ones (`gap` of a chart, `color` of a product, `transform` of a map
# view): they mark no object as style, and a dynamic value there counts only in one something else marks (alpha.13).
AMBIGUOUS_STYLE_KEYS: frozenset[str] = GEOMETRY_KEYS | {"color", "gap", "translate", "transform", "flex", "font", "inset",
                                                        "perspective"}
# Keys only a style object has, beside the colour- and length-carrying ones above.
STYLE_ONLY_KEYS: frozenset[str] = frozenset({
    "display", "position", "overflow", "overflowX", "overflowY", "zIndex", "opacity", "visibility", "cursor",
    "objectFit", "alignItems", "alignSelf", "justifyContent", "flexDirection", "flexGrow", "flexShrink", "flexWrap",
    "fontWeight", "fontFamily", "textAlign", "whiteSpace", "textOverflow", "boxSizing", "pointerEvents", "transition",
    "aspectRatio", "borderStyle", "userSelect", "gridArea",
})
# Style prop names (JSX/markup attributes and object keys) whose value is style, whatever the CSS property list says:
# style objects, SVG paint props, and system props of MUI/Chakra/styled-system.
STYLE_PROP_NAMES: frozenset[str] = frozenset({
    "sx", "css", "style", "fill", "stroke", "color", "stopColor", "floodColor", "lightingColor", "backgroundColor",
    "bg", "bgcolor", "bgColor", "borderColor", "textColor",
    "m", "mt", "mr", "mb", "ml", "mx", "my", "p", "pt", "pr", "pb", "pl", "px", "py",
    "w", "h", "minW", "maxW", "minH", "maxH", "boxSize", "rounded",
})
# Of those, the ones that take a whole style object and the ones that take a color.
STYLE_OBJECT_PROPS: frozenset[str] = frozenset({"sx", "css", "style"})
COLOR_PROP_NAMES: frozenset[str] = frozenset({"fill", "stroke", "color", "stopColor", "floodColor", "lightingColor",
                                              "backgroundColor", "bg", "bgcolor", "bgColor", "borderColor", "textColor"})
# Attributes whose string value is never a colour (`href="#fff"` is a fragment link).
NOT_COLOR_ATTRIBUTES: frozenset[str] = frozenset({"href", "id", "for", "htmlFor", "to"})
# Theme or style factory calls whose object arguments are condition (c) at every depth.
STYLE_FACTORY_FUNCTIONS: frozenset[str] = frozenset({"createTheme", "extendTheme", "style", "styleVariants",
                                                     "globalStyle", "createGlobalTheme", "keyframes"})
# Template tags of condition (d): `styled`, `css`, `keyframes`, `createGlobalStyle`, `styled.*`, `styled(…)`; any
# `*.attrs(…)` tag counts too (the lexer checks the callee shape).
STYLE_TEMPLATE_TAGS: frozenset[str] = frozenset({"styled", "css", "keyframes", "createGlobalStyle", "injectGlobal"})
STYLE_ELEMENT = "style"
# Style system -> object keys and system props that map a bare number to the theme spacing scale (AD-11): such a
# number is no raw length (except inside a React `style` object, where it is px).
STYLE_SYSTEM_SPACING_KEYS: dict[str, frozenset[str]] = {
    "mui": frozenset({
        "m", "mt", "mr", "mb", "ml", "mx", "my", "p", "pt", "pr", "pb", "pl", "px", "py", "margin", "marginTop",
        "marginRight", "marginBottom", "marginLeft", "marginX", "marginY", "marginInline", "marginBlock", "padding",
        "paddingTop", "paddingRight", "paddingBottom", "paddingLeft", "paddingX", "paddingY", "paddingInline",
        "paddingBlock", "gap", "rowGap", "columnGap", "spacing",
    }),
    "chakra": frozenset({"m", "mt", "mr", "mb", "ml", "mx", "my", "p", "pt", "pr", "pb", "pl", "px", "py", "gap",
                         "rowGap", "columnGap", "spacing", "marginX", "marginY", "paddingX", "paddingY"}),
}
