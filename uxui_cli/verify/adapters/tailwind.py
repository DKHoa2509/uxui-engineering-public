"""Tailwind class resolver of the Source adapters (Stories 6.4, 6.7; FR-22, FR-23; AD-10, AD-11): one class -> what it
sets.

A pure function of the class text and, since Story 6.7, of a theme (`tailwind_theme.TailwindTheme`: defaults of the
major overlaid with the repo's config, read by `verify.tailwind_config`; never by running it). It splits the variants
(`hover:`, `md:`, `[&>*]:`; the v4 prefix `tw:` first), the important mark (`!` first or last), the v3 prefix (`tw-`),
a leading `-`, and for a color utility the opacity modifier (`/50` -> `alpha` 0.5, `/[0.37]` -> 0.37; split even when
the color name is not resolved). Then:

- arbitrary value `prefix-[value]` (`_` is a space) of a color or length family (`tailwind_utilities`): one
  declaration; a family that sets both (`text`, `border`, `stroke` ...) is decided by the type hint
  (`[length:…]`, `[color:…]`) or by the value (a color literal or color function is a color, a number with a unit or
  `calc()` is a length, `var()` is a color as Tailwind reads it); any other value (`url()`) sets no design value;
- arbitrary property `[color:#f00]`: that declaration; any other `[…]` class, and a `!` class of no known family that
  is not a known non-design utility (`NON_DESIGN_UTILITIES`), is unresolved (never read as a class of the repo's own);
- `transparent`, `current`, `inherit`: their keyword (not raw); a keyword of the family (`text-left`, `w-full`, `p-0`):
  no declaration;
- without a theme (the adapter alone): a default-palette color (`bg-red-500`) is its Tailwind value (raw, FND-001),
  any other value of a color or length family (`bg-primary`, `p-4`) is unresolved;
- with a theme: the value of the theme (`bg-primary` -> `var(--primary)`, `p-4` -> `1rem` from the defaults: raw),
  else unresolved (`TAILWIND_CLASS_UNRESOLVED`: the Check needing it does not run on the file; never guessed);
  `theme_kinds` says which theme sections (`color`, `length`) the class was looked up in;
- `theme(…)`, `--theme(…)`, `--spacing(…)` in a bracket or a theme value: the value of the theme (`tailwind_functions`),
  else unresolved; v4 `bg-(--brand)` is `bg-[var(--brand)]`; v3 `bg-opacity-50` sets nothing of its own;
- a bare prefix Tailwind has no class for (`top`, `text`), when the theme gives it none: a class of the repo's own;
- a class of no known family (`flex`, `grid-cols-[1fr_2fr]`, `content-['']`, a custom class): nothing.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, replace

import tinycss2
import tinycss2.color3

from ..facts import CssValueToken
from ..source_limits import component_values
from .css_tokens import value_tokens
from .tailwind_defaults import V4
from .tailwind_functions import expand
from .tailwind_palette import TAILWIND_KEYWORD_COLORS, TAILWIND_PALETTE, TAILWIND_SINGLE_COLORS
from .tailwind_theme import COLOR_KIND, LENGTH_KIND, TailwindTheme, theme_color, theme_length
from .tailwind_utilities import (BARE_UTILITIES, COLOR_HINTS, COLOR_UTILITIES, KEYWORD_PREFIXES, KEYWORD_VALUES,
                                 LENGTH_HINTS,
                                 LENGTH_KEYWORDS, LENGTH_UTILITIES, NEGATABLE, NON_DESIGN_PREFIXES,
                                 NON_DESIGN_UTILITIES, OTHER_HINTS, V3_OPACITY, V3_OPACITY_UTILITIES, V3_STYLE_ONLY)

# Diagnostic message of a class the resolver cannot give (JSX `className`, CSS `@apply`).
UNRESOLVED_MESSAGE = "Tailwind class value not resolved; the Check needing it did not decide it"
IMPORTANT = "!"
VARIANT_SEPARATOR = ":"
OPACITY_SEPARATOR = "/"
NEGATIVE = "-"
# A percentage written as a modifier or gradient stop position (`/50`, `from-10%`).
PERCENT_SCALE = 100
_FRACTION = re.compile(r"^\d+/\d+$")
_STOP_POSITION = re.compile(r"^\d+(\.\d+)?%$")
_NUMBER = re.compile(r"^\d+(\.\d+)?$")
_HINT = re.compile(r"^([a-z-]+):(.+)$", re.S)
_ARBITRARY_PROPERTY = re.compile(r"^\[(-{0,2}[a-zA-Z][a-zA-Z0-9-]*):(.+)\]$", re.S)
_COLOR_FUNCTIONS = frozenset({"rgb", "rgba", "hsl", "hsla", "hwb", "lab", "lch", "oklab", "oklch", "color",
                              "color-mix"})
_LENGTH_FUNCTIONS = frozenset({"calc", "min", "max", "clamp"})
_COLOR, _LENGTH, _VAR, _OTHER = "color", "length", "var", "other"
CUSTOM_PROPERTY_PREFIX = "--"
# v4 `bg-(--brand)`, `text-(length:--size)`: the custom property named, as `[var(--brand)]`.
_PARENTHESES = re.compile(r"^\((?:([a-z-]+):)?(--[A-Za-z0-9_-]+)\)$")


@dataclass(frozen=True)
class ResolvedClass:
    """`declarations` None: the class sets no color or length the resolver knows (`unresolved` says whether it
    should have: a color or length utility whose value is not resolved)."""

    raw: str
    variants: tuple[str, ...] = ()
    declarations: tuple[tuple[str, str], ...] | None = None
    alpha: float | None = None
    unresolved: bool = False
    theme_kinds: frozenset[str] = frozenset()  # Story 6.7: theme sections the value was looked up in


def _split_top(text: str, sep: str) -> list[str]:
    """`text` split on `sep` outside `[]` and `()`."""
    parts, depth, cur = [], 0, []
    for ch in text:
        if ch in "[(":
            depth += 1
        elif ch in "])" and depth:
            depth -= 1
        if ch == sep and depth == 0:
            parts.append("".join(cur))
            cur = []
        else:
            cur.append(ch)
    parts.append("".join(cur))
    return parts


def _arbitrary(text: str) -> str:
    """Inner text of `[…]` with `_` read as a space (`\\_` keeps an underscore)."""
    return text[1:-1].replace("\\_", "\0").replace("_", " ").replace("\0", "_").strip()


def is_important(raw: str) -> bool:
    """Whether the class is marked `!important`: `!x` (v3) or `x!` (v4), after its variants."""
    utility = _split_top(raw, VARIANT_SEPARATOR)[-1]
    return utility.startswith(IMPORTANT) or utility.endswith(IMPORTANT)


def _alpha(modifier: str) -> float | None:
    text = _arbitrary(modifier) if modifier.startswith("[") and modifier.endswith("]") else modifier
    try:
        value = float(text[:-1]) / PERCENT_SCALE if text.endswith("%") else float(text)
    except ValueError:
        return None
    if not modifier.startswith("["):
        value /= PERCENT_SCALE  # `/50` is a percentage
    return value if 0 <= value <= 1 else None


def _value_kind(value: str) -> str:
    if value.startswith(CUSTOM_PROPERTY_PREFIX):
        return _VAR  # `bg-[--brand]`: Tailwind reads it as `var(--brand)`
    tokens: tuple[CssValueToken, ...] = value_tokens(component_values(value))
    if not tokens:
        return _OTHER
    first = tokens[0]
    name = (first.name or "").lower()
    if first.type == "hash" or (first.type == "function" and name in _COLOR_FUNCTIONS):
        return _COLOR
    if first.type == "ident" and len(tokens) == 1 and tinycss2.color3.parse_color(value) not in (None, "currentColor"):
        return _COLOR  # a CSS named color (`[red]`)
    if first.type == "function" and name == "var":
        return _VAR
    if first.type in ("dimension", "number", "percentage") or (first.type == "function" and name in _LENGTH_FUNCTIONS):
        return _LENGTH
    return _OTHER


def _family(utility: str) -> tuple[str, str] | None:
    """(prefix, value) of the longest known prefix: `border-x-red-500` -> (`border-x`, `red-500`); bare -> value ''."""
    best: str | None = None
    for prefix in (*COLOR_UTILITIES, *LENGTH_UTILITIES):
        if (utility == prefix or utility.startswith(prefix + "-")) and (best is None or len(prefix) > len(best)):
            best = prefix
    return None if best is None else (best, utility[len(best) + 1:])


def _palette(value: str) -> str | None:
    if value in TAILWIND_SINGLE_COLORS:
        return TAILWIND_SINGLE_COLORS[value]
    name, _, shade = value.rpartition("-")
    return TAILWIND_PALETTE.get(name, {}).get(shade)


def is_non_design(utility: str) -> bool:
    """Whether `utility` (without its variants) is a known Tailwind class that sets no color or length."""
    return utility in NON_DESIGN_UTILITIES or utility.startswith(NON_DESIGN_PREFIXES)


def _unprefixed(utility: str, prefix: str) -> str | None:
    """`utility` without the v3 prefix (`tw-mt-2`, `-tw-mt-2`, `tw-[color:red]`); None when it does not carry it."""
    negative = utility.startswith(NEGATIVE) and not utility.startswith(NEGATIVE + "[")
    body = utility[1:] if negative else utility
    if body.startswith(prefix):
        return (NEGATIVE if negative else "") + body[len(prefix):]
    return utility if _ARBITRARY_PROPERTY.match(utility) else None


def resolve_class(raw: str, theme: TailwindTheme | None = None) -> ResolvedClass:
    """What one class sets (see the module text)."""
    *variants, utility = _split_top(raw, VARIANT_SEPARATOR)
    if theme is not None and theme.prefix and theme.major >= V4:
        if not variants or variants[0] != theme.prefix:
            return ResolvedClass(raw, tuple(variants))  # not a utility of this config: a class of the repo's own
        variants = variants[1:]
    important = is_important(raw)
    utility = utility.removeprefix(IMPORTANT).removesuffix(IMPORTANT)
    done = ResolvedClass(raw, tuple(variants))
    unresolved = ResolvedClass(raw, tuple(variants), unresolved=True)
    if theme is not None and theme.prefix and theme.major < V4:
        bare = _unprefixed(utility, theme.prefix)
        if bare is None:
            return done
        utility = bare
    match = _ARBITRARY_PROPERTY.match(utility)
    if match:
        prop = match.group(1)
        prop = prop if prop.startswith(CUSTOM_PROPERTY_PREFIX) else prop.lower()
        shown, kinds = expand(_arbitrary("[" + match.group(2) + "]"), theme)
        if shown is None:
            return ResolvedClass(raw, tuple(variants), unresolved=True, theme_kinds=kinds)
        return ResolvedClass(raw, tuple(variants), ((prop, shown),), theme_kinds=kinds)
    if utility.startswith("[") and utility.endswith("]"):
        return unresolved  # a bracket class that is no `[property:value]`
    negative = utility.startswith(NEGATIVE)
    found = _family(utility.removeprefix(NEGATIVE))
    if found is None or any(utility.startswith(k) for k in KEYWORD_PREFIXES):
        return unresolved if important and found is None and not is_non_design(utility) else done
    prefix, value = found
    if negative and prefix not in NEGATABLE:
        return done
    color_prop, length_prop = COLOR_UTILITIES.get(prefix), LENGTH_UTILITIES.get(prefix)
    alpha: float | None = None
    if color_prop is not None:
        pieces = _split_top(value, OPACITY_SEPARATOR)
        if len(pieces) == 2 and not _FRACTION.match(value):
            value, alpha = pieces[0], _alpha(pieces[1])
    if value.startswith("[") and value.endswith("]"):
        shown, kinds = expand(_arbitrary(value), theme)
        if shown is None:
            return ResolvedClass(raw, done.variants, None, alpha, unresolved=True, theme_kinds=kinds)
        found_value = _arbitrary_value(done, shown, color_prop, length_prop, alpha, negative)
        return replace(found_value, theme_kinds=kinds) if kinds else found_value
    named = _PARENTHESES.match(value)
    if named and (theme is None or theme.major >= V4):
        hint = f"{named.group(1)}:" if named.group(1) else ""
        return _arbitrary_value(done, f"{hint}var({named.group(2)})", color_prop, length_prop, alpha, negative)
    if value in KEYWORD_VALUES.get(prefix, frozenset()) or _STOP_POSITION.match(value):
        return done
    if length_prop is not None and (value in LENGTH_KEYWORDS or _FRACTION.match(value)):
        return done
    if theme is not None and theme.major < V4 and prefix in V3_OPACITY_UTILITIES and value.startswith(V3_OPACITY):
        return done
    if not value and prefix in V3_STYLE_ONLY and (theme is None or theme.major < V4):
        return done  # v3 bare `outline` sets the outline style
    if not value and prefix not in BARE_UTILITIES:
        # `top`, `text`, `gap`: no Tailwind class unless the theme has a `DEFAULT`; a class of the repo's own.
        own = _theme_value(done, theme, prefix, value, color_prop, length_prop, alpha, negative) if theme else done
        return done if own.unresolved else own
    if color_prop is not None and value in TAILWIND_KEYWORD_COLORS:
        return ResolvedClass(raw, done.variants, ((color_prop, TAILWIND_KEYWORD_COLORS[value]),), alpha)
    if theme is None:
        hit = _palette(value) if color_prop is not None else None
        if hit is not None:
            return ResolvedClass(raw, done.variants, ((color_prop or "", hit),), alpha)
        return ResolvedClass(raw, done.variants, None, alpha, unresolved=True)
    return _theme_value(done, theme, prefix, value, color_prop, length_prop, alpha, negative)


def _theme_value(done: ResolvedClass, theme: TailwindTheme, prefix: str, value: str, color_prop: str | None,
                 length_prop: str | None, alpha: float | None, negative: bool) -> ResolvedClass:
    """Story 6.7: the theme's value of a named utility (color first for a family that sets both), else unresolved."""
    kinds: set[str] = set()
    if color_prop is not None:
        kinds.add(COLOR_KIND)
        color = theme_color(theme, prefix, value, alpha)
        if color is not None:
            color, used = expand(color, theme)  # a theme value may name another one: `theme('colors.red.500')`
            return ResolvedClass(done.raw, done.variants, ((color_prop, color),) if color is not None else None, alpha,
                                 unresolved=color is None, theme_kinds=used | kinds)
    if length_prop is not None:
        kinds.add(LENGTH_KIND)
        length = theme_length(theme, prefix, value)
        if length is not None:
            length, used = expand(length, theme)
            shown = f"calc({length} * -1)" if negative else length
            return ResolvedClass(done.raw, done.variants, ((length_prop, shown or ""),) if length is not None else None,
                                 unresolved=length is None, theme_kinds=used | {LENGTH_KIND})
    return ResolvedClass(done.raw, done.variants, None, alpha, unresolved=True, theme_kinds=frozenset(kinds))


def _arbitrary_value(done: ResolvedClass, value: str, color_prop: str | None, length_prop: str | None,
                     alpha: float | None, negative: bool) -> ResolvedClass:
    hint = _HINT.match(value)
    if hint and not value.startswith(CUSTOM_PROPERTY_PREFIX):
        kind_name, value = hint.group(1), hint.group(2).strip()
        kind = (_COLOR if kind_name in COLOR_HINTS else _LENGTH if kind_name in LENGTH_HINTS
                else _OTHER if kind_name in OTHER_HINTS else _value_kind(value))
    else:
        kind = _value_kind(value)
    if kind == _VAR:  # a custom property: a color where the family sets one, else a length
        kind = _COLOR if color_prop is not None else _LENGTH
        value = f"var({value})" if value.startswith(CUSTOM_PROPERTY_PREFIX) else value
    if kind == _COLOR and color_prop is not None:
        return ResolvedClass(done.raw, done.variants, ((color_prop, value),), alpha)
    if kind == _LENGTH and length_prop is not None:
        shown = f"calc({value} * -1)" if negative else value
        return ResolvedClass(done.raw, done.variants, ((length_prop, shown),))
    if kind == _OTHER or (_NUMBER.match(value) and length_prop is None):
        return done
    return ResolvedClass(done.raw, done.variants, None, alpha, unresolved=True)
