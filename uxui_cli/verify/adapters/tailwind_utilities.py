"""Tailwind utility families the class resolver knows (Story 6.4; AD-11): which prefixes set a color or a length.

Framework data, not code: each family is a utility prefix and the CSS property its value sets. A class whose prefix
is not here (`grid-cols-[1fr_2fr]`, `content-['']`, `flex`) carries no color or length: the resolver gives it
no declaration and never `TAILWIND_CLASS_UNRESOLVED`. `KEYWORD_VALUES` are the values of a known
prefix that set no design value (`text-left`, `bg-cover`, `w-full`, `border-dashed`). Any other named value of a
color or length prefix comes from the Tailwind theme (`bg-primary`, `p-4`, `text-sm`; Story 6.7: the defaults of the
major overlaid with the repo's config); a name the theme lacks is not resolved, and the Check that needs it is
`NOT_RUN` for that file (`TAILWIND_CLASS_UNRESOLVED`), never guessed; default values (`bg-red-500`, `p-4`) are raw
(owner decision, FND-001). `NON_DESIGN_UTILITIES`/`NON_DESIGN_PREFIXES`: utilities of no color or length family a
`!` may mark (`!hidden`); any other `!` class of no known family is unresolved (Story 6.7).
"""
from __future__ import annotations

# Prefixes whose value is a color -> the CSS property set (named colors are raw in a property naming a color part).
COLOR_UTILITIES: dict[str, str] = {
    "bg": "background-color", "text": "color", "border": "border-color", "border-x": "border-inline-color",
    "border-y": "border-block-color", "border-t": "border-top-color", "border-r": "border-right-color",
    "border-b": "border-bottom-color", "border-l": "border-left-color", "border-s": "border-inline-start-color",
    "border-e": "border-inline-end-color", "divide": "border-color", "outline": "outline-color",
    "ring": "--tw-ring-color", "ring-offset": "--tw-ring-offset-color", "shadow": "--tw-shadow-color",
    "inset-shadow": "--tw-inset-shadow-color", "inset-ring": "--tw-inset-ring-color", "fill": "fill",
    "stroke": "stroke", "accent": "accent-color", "caret": "caret-color", "decoration": "text-decoration-color",
    "placeholder": "color", "from": "--tw-gradient-from", "via": "--tw-gradient-via", "to": "--tw-gradient-to",
}
# Prefixes whose value is a length -> the CSS property set (names `css-design-values` reads as design lengths).
LENGTH_UTILITIES: dict[str, str] = {
    "p": "padding", "px": "padding-inline", "py": "padding-block", "pt": "padding-top", "pr": "padding-right",
    "pb": "padding-bottom", "pl": "padding-left", "ps": "padding-inline-start", "pe": "padding-inline-end",
    "m": "margin", "mx": "margin-inline", "my": "margin-block", "mt": "margin-top", "mr": "margin-right",
    "mb": "margin-bottom", "ml": "margin-left", "ms": "margin-inline-start", "me": "margin-inline-end",
    "gap": "gap", "gap-x": "column-gap", "gap-y": "row-gap", "space-x": "margin-inline-start",
    "space-y": "margin-top", "w": "width", "h": "height", "min-w": "min-width", "min-h": "min-height",
    "max-w": "max-width", "max-h": "max-height", "size": "width", "inset": "inset", "inset-x": "inset-inline",
    "inset-y": "inset-block", "top": "top", "right": "right", "bottom": "bottom", "left": "left",
    "start": "inset-inline-start", "end": "inset-inline-end", "rounded": "border-radius",
    "rounded-t": "border-top-left-radius", "rounded-r": "border-top-right-radius",
    "rounded-b": "border-bottom-right-radius", "rounded-l": "border-bottom-left-radius",
    "rounded-tl": "border-top-left-radius", "rounded-tr": "border-top-right-radius",
    "rounded-br": "border-bottom-right-radius", "rounded-bl": "border-bottom-left-radius",
    "rounded-s": "border-start-start-radius", "rounded-e": "border-start-end-radius",
    "rounded-ss": "border-start-start-radius", "rounded-se": "border-start-end-radius",
    "rounded-es": "border-end-start-radius", "rounded-ee": "border-end-end-radius",
    "text": "font-size", "leading": "line-height", "tracking": "letter-spacing", "indent": "text-indent",
    "basis": "flex-basis", "border": "border-width", "border-x": "border-inline-width",
    "border-y": "border-block-width", "border-t": "border-top-width", "border-r": "border-right-width",
    "border-b": "border-bottom-width", "border-l": "border-left-width", "border-s": "border-inline-start-width",
    "border-e": "border-inline-end-width", "divide-x": "border-left-width", "divide-y": "border-top-width",
    "outline": "outline-width", "outline-offset": "outline-offset", "ring": "--tw-ring-width",
    "ring-offset": "--tw-ring-offset-width", "stroke": "stroke-width", "decoration": "text-decoration-thickness",
    "underline-offset": "text-underline-offset", "translate-x": "translate", "translate-y": "translate",
    "shadow": "box-shadow", "border-spacing": "border-spacing", "scroll-m": "scroll-margin",
    "scroll-p": "scroll-padding",
}
# Prefixes a leading `-` may negate (`-mt-[3px]`).
NEGATABLE = frozenset({"m", "mx", "my", "mt", "mr", "mb", "ml", "ms", "me", "inset", "inset-x", "inset-y", "top",
                       "right", "bottom", "left", "start", "end", "space-x", "space-y", "translate-x", "translate-y",
                       "indent", "tracking", "scroll-m"})
# Values of any length prefix that set no design length (`w-full`, `m-auto`, `p-0`, `h-screen`, `w-1/2`).
LENGTH_KEYWORDS = frozenset({"0", "auto", "full", "screen", "svw", "lvw", "dvw", "svh", "lvh", "dvh", "min", "max",
                             "fit", "none", "prose"})
# Values of a prefix that set neither a color nor a length (a prefix's own keyword utilities).
KEYWORD_VALUES: dict[str, frozenset[str]] = {
    "text": frozenset({"left", "center", "right", "justify", "start", "end", "wrap", "nowrap", "balance", "pretty",
                       "ellipsis", "clip"}),
    "bg": frozenset({"fixed", "local", "scroll", "none", "auto", "cover", "contain", "repeat", "no-repeat",
                     "repeat-x", "repeat-y", "repeat-round", "repeat-space", "center", "top", "bottom", "left",
                     "right", "left-top", "left-bottom", "right-top", "right-bottom", "top-left", "top-right",
                     "bottom-left", "bottom-right", "radial", "conic"}),
    "border": frozenset({"solid", "dashed", "dotted", "double", "hidden", "none", "collapse", "separate"}),
    "divide": frozenset({"solid", "dashed", "dotted", "double", "none"}),
    **{p: frozenset({"reverse"}) for p in ("space-x", "space-y", "divide-x", "divide-y")},
    "outline": frozenset({"none", "solid", "dashed", "dotted", "double", "hidden"}),
    "ring": frozenset({"inset"}),
    "shadow": frozenset({"none"}),
    "fill": frozenset({"none"}),
    "stroke": frozenset({"none"}),
    "decoration": frozenset({"solid", "double", "dotted", "dashed", "wavy", "auto", "from-font", "clone", "slice"}),
    "accent": frozenset({"auto"}),
    "caret": frozenset({"auto"}),
    "leading": frozenset({"none"}),
    "rounded": frozenset({"none", "full"}),
}
# Keyword utilities written with a longer prefix than any family (`bg-clip-text`, `bg-gradient-to-r`, `text-ellipsis`).
KEYWORD_PREFIXES: tuple[str, ...] = ("bg-clip-", "bg-origin-", "bg-gradient-to-", "bg-linear-to-", "bg-blend-",
                                     "bg-repeat-", "decoration-from-")
# Arbitrary-value type hints (`text-[length:1.5rem]`, `bg-[color:var(--x)]`) -> what the value is.
COLOR_HINTS = frozenset({"color"})
LENGTH_HINTS = frozenset({"length", "size", "line-width", "absolute-size", "relative-size", "percentage", "number"})
OTHER_HINTS = frozenset({"url", "image", "position", "family-name", "shadow", "any"})
# Story 6.7: utilities of no color or length family that a `!` may mark (`!hidden`, `!flex`); a `!` class of no family
# outside these is unresolved, never read as a class of the repo's own.
NON_DESIGN_UTILITIES = frozenset({
    "block", "inline", "inline-block", "flex", "inline-flex", "grid", "inline-grid", "hidden", "contents", "table",
    "flow-root", "list-item", "static", "fixed", "absolute", "relative", "sticky", "visible", "invisible", "collapse",
    "truncate", "italic", "not-italic", "underline", "overline", "line-through", "no-underline", "uppercase",
    "lowercase", "capitalize", "normal-case", "sr-only", "not-sr-only", "grow", "shrink", "isolate", "container",
    "transform", "transition", "antialiased", "subpixel-antialiased", "resize", "filter", "blur", "invert",
    "grayscale", "sepia",
})
NON_DESIGN_PREFIXES: tuple[str, ...] = (
    "items-", "justify-", "self-", "content-", "place-", "overflow-", "flex-", "grid-", "col-", "row-", "order-",
    "z-", "opacity-", "cursor-", "pointer-events-", "select-", "font-", "whitespace-", "break-", "object-",
    "transition-", "duration-", "ease-", "delay-", "animate-", "origin-", "scale-", "rotate-", "skew-", "aspect-",
    "columns-", "float-", "clear-", "mix-blend-", "list-", "align-", "shrink-", "grow-", "line-clamp-",
    "will-change-", "appearance-", "resize-", "snap-", "touch-", "table-", "box-", "overscroll-", "visibility-",
    "auto-cols-", "auto-rows-", "-z-", "-order-", "-rotate-", "-scale-", "-skew-",
)
# Prefixes Tailwind has a class for without a value (`border`, `rounded`); any other one alone (`top`) is not Tailwind's.
BARE_UTILITIES = frozenset({p for p in LENGTH_UTILITIES if p.startswith(("border", "rounded", "divide"))} - {
    "border-spacing"} | {"outline", "ring", "shadow", "inset-shadow", "inset-ring", "stroke", "fill"})
# Story 6.7: a bare prefix that sets the outline style in v3 (`outline`), a 1px width in v4.
V3_STYLE_ONLY = frozenset({"outline"})
# v3 `bg-opacity-50`: the alpha of a color another class sets, no color of its own (v4 has no such utility).
V3_OPACITY_UTILITIES = frozenset({"bg", "text", "border", "divide", "ring", "placeholder"})
V3_OPACITY = "opacity-"
