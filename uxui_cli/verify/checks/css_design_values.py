"""Check `css-design-values` (FND-001): raw colour and length literals, token use, unsupported at-rules in CSS.

Moved from alpha.1 `tools/lint_consumer.py` (Story 3.1) with its rules and messages unchanged; the negative regression
suite (`tools/mutation_tests.py` `V-04`) asserts on them. Story 6.1 (AD-10): it consumes the `declaration`,
`custom_property` and `at_rule` facts and the parse-error diagnostics of a file, never the CSS text; each Issue
carries its fact's `snippet` and the line and column of the offending value token, as in alpha.1.
Story 6.4 (AD-11): it also consumes `class_token` facts: each resolved declaration of a class (`bg-[#123456]` ->
`background-color: #123456`, `bg-red-500` -> the Tailwind palette value) is checked like a CSS declaration, at the
class's position, with the class as `snippet`; a class without declarations gives nothing here (an unresolved one
makes this Check `NOT_RUN` for the file, `TAILWIND_CLASS_UNRESOLVED`, decided by the engine).
Story 6.6 (CT-10): a width value of a media query (`@media`, `@import ... (width < 48rem)`) converted to px
(`media_query.py`: `rem`/`em` at the 16px initial font size) that equals no breakpoint token
(`CheckContext.breakpoints`) is an Issue at the value's position, with the at-rule as `snippet`; `@apply` classes
come as `class_token` facts like `className` ones.
Story 6.9 (FR-25; audit CT-20): a length equal to a structural value of the file's App scope (`CheckContext.structural`,
default `0`, `1px`, `-1px`, `100%`, `100vh`, `100dvh`, `100svh`) is no raw-length Issue; a default value the repo dropped from
`checks.raw-length-value.structuralValues` is one (`0` and `100%`, never Issues before, only then). Each Issue on one
value token carries its canonical `literal` (`css_literals.literal_text`), which a register `value` is compared with.
Audit 2026-12-22: a color name inside a function that takes colors (`drop-shadow()`, a gradient) is raw whatever the
property (item 25); an at-rule written wrongly is named, only an `@import` is told to be a local link (item 29). One whose
name nobody knows is no Issue: the CSS adapter counts it, the file is partly checked.
"""
from __future__ import annotations

import heapq
import re
import string
from collections.abc import Callable, Iterable, Iterator, Sequence
from dataclasses import replace
from pathlib import Path
from typing import Any

import tinycss2
import tinycss2.color3

from ..adapters import CSS_ADAPTER, HTML_ADAPTER, JSX_ADAPTER, css_facts, known_at_rule, value_tokens
from ..css_literals import LengthKey, font_floor, length_key, literal_text
from ..facts import (AT_RULE, CLASS_TOKEN, CUSTOM_PROPERTY, DECLARATION, PARSE_ERROR, AtRuleFact, ClassTokenFact,
                     CssValueToken, DeclarationFact, Diagnostic, Fact)
from ..fingerprint import CHECK_ID_FIELD, SNIPPET_FIELD
from ..media_query import MEDIA_AT_RULES, matches_breakpoint, media_widths
from ..source_limits import component_values
from .declaration import DEFAULT_STRUCTURAL_KEYS, CheckContext, CheckDecl
from ..token_color import color_walk, token_color_function

# Properties whose length values are design decisions (a token or a reviewed exception is required).
DESIGN_LENGTH = re.compile(
    r"^(padding|margin|gap|row-gap|column-gap|border-radius|border.*width|border(?:-top|-bottom|-left|-right|-block|-inline)?"
    r"|font-size|line-height|letter-spacing|box-shadow|text-shadow|outline(?:-width|-offset)?|min-height|height|width"
    r"|max-width|min-width|inset(?:-block|-inline)?|top|bottom|left|right)$"
    r"|^(padding|margin|border-radius|border-(?:top|bottom|left|right|block|inline))[-\w]*$"
)
# Other properties checked for raw lengths (alpha.1 list + backdrop-filter blur).
EXTRA_LENGTH_PROPERTIES = (
    "font", "grid-template-columns", "grid-template-rows", "flex-basis", "translate", "transform", "text-indent",
    "backdrop-filter", "-webkit-backdrop-filter",
)
COLOR_FN = {"rgb", "rgba", "hsl", "hsla", "hwb", "lab", "lch", "oklab", "oklch", "color", "color-mix", "device-cmyk"}
SYSTEM = {
    "buttontext", "buttonface", "canvas", "canvastext", "highlight", "highlighttext", "linktext", "graytext",
    "currentcolor", "transparent", "field", "fieldtext", "mark", "marktext", "selecteditem", "selecteditemtext",
    "accentcolor", "accentcolortext",
}
# alpha.1 fallback when tinycss2 does not expose its CSS Color 3 keyword table.
_FALLBACK_NAMED = {"red", "black", "white", "blue", "green", "yellow", "gray", "grey", "rebeccapurple"}
_COLOR_KEYWORDS: dict[str, Any] | None = getattr(tinycss2.color3, "_COLOR_KEYWORDS", None)
NAMED_COLOR = set(_COLOR_KEYWORDS.keys()) if _COLOR_KEYWORDS is not None else _FALLBACK_NAMED
# Property name fragments where a named color is a raw color literal.
COLOR_PROPERTY_PARTS = ("color", "background", "border", "shadow", "outline", "fill", "stroke")
DESIGN_RULE_ID = "FND-001"
CSS_CHECK_ID = "css-design-values"
_REMOTE_URL = re.compile(r"(?i)\s*(?:javascript:|https?:|//)")
# CSS functions whose string argument is a URL: tinycss2 gives `url("…")` as a function, only `url(…)` as a `url` token.
_URL_FUNCTIONS = frozenset({"url", "src", "image", "image-set", "-webkit-image-set"})
_PARSE_PROPERTY = "parse"
UNSUPPORTED_IMPORT_MESSAGE = "Unsupported at-rule in CSS adapter; @import must be a local HTML link"
UNSUPPORTED_AT_RULE_MESSAGE = "Unsupported at-rule @{} in CSS adapter; its content was not checked"
_IMPORT_AT = "import"
MEDIA_BREAKPOINT_MESSAGE = "Media query width is not a breakpoint token (primitive.breakpoint.*)"
# tinycss2 compares names ASCII-case-insensitively (`lower_name`, `lower_value`); so does this Check.
_ASCII_LOWER = str.maketrans(string.ascii_uppercase, string.ascii_lowercase)

_INITIAL_VALUE = "initial-value"
AddIssue = Callable[..., None]  # (line, column, property, value, message, literal=None)
LITERAL_FIELD = "literal"  # Story 6.9: canonical text of the value token an Issue names


def _lower(text: str) -> str:
    return text.translate(_ASCII_LOWER)


def token_walk(values: Iterable[CssValueToken]) -> Iterator[CssValueToken]:
    """Every value token, a function or block before its children (alpha.1 walk order)."""
    for t in values:
        yield t
        yield from token_walk(t.children)


def css_design_value_issues(facts: Sequence[Fact], diagnostics: Sequence[Diagnostic],
                            ctx: CheckContext) -> list[dict[str, Any]]:
    """Issues of one CSS file's facts, in source order (facts and parse errors merged by position)."""
    issues: list[dict[str, Any]] = []
    # Story 6.3 (AD-11): only a CSS parse error is an Issue; a recovered JS/TS syntax error or an unanalyzed
    # expression makes the file partly checked (a file code of the engine), never an Issue.
    parse_errors = [d for d in diagnostics if d.kind == PARSE_ERROR]
    for item in heapq.merge(facts, parse_errors, key=lambda f: (f.line, f.column)):

        def add(line: int, column: int, prop: str, value: str, why: str, literal: str | None = None,
                item: Fact | Diagnostic = item) -> None:
            issues.append({"file": item.file, "line": line, "column": column, "property": prop, "value": value,
                           "ruleId": DESIGN_RULE_ID, "message": why,
                           CHECK_ID_FIELD: CSS_CHECK_ID, SNIPPET_FIELD: item.snippet,
                           **({LITERAL_FIELD: literal} if literal is not None else {})})

        if isinstance(item, Diagnostic):
            add(item.line, item.column, _PARSE_PROPERTY, "", item.message)
        elif isinstance(item, AtRuleFact):
            if not item.supported:
                if known_at_rule(item.name):
                    add(item.line, item.column, "@" + item.name, item.prelude, UNSUPPORTED_IMPORT_MESSAGE
                        if item.name == _IMPORT_AT else UNSUPPORTED_AT_RULE_MESSAGE.format(item.name))
            elif item.name in MEDIA_AT_RULES:
                _media_issues(item, ctx.breakpoints, add)
        elif isinstance(item, DeclarationFact):
            # Story 7.1a (AD-14): a custom property of a `tokenSources` file of a Token bridge in use is a token
            # definition: only its references to `--ds-*` tokens are checked.
            _declaration_issues(item, ctx, add, ctx.token_definitions and item.kind == CUSTOM_PROPERTY)
        elif isinstance(item, ClassTokenFact):
            for prop, value in item.declarations or ():
                _declaration_issues(_class_declaration(item, prop, value), ctx, add)
    return issues


def _media_issues(fact: AtRuleFact, breakpoints: frozenset[float], add: AddIssue) -> None:
    """Story 6.6 (CT-10): each width value of a media query, in px, that is no Framework breakpoint token (the
    values the adapter could not read are counted there, `unanalyzed-expression`)."""
    for width in media_widths(fact.prelude_tokens):
        if width.px is not None and not matches_breakpoint(width.px, breakpoints):
            add(width.line, width.column, "@" + fact.name, width.raw, MEDIA_BREAKPOINT_MESSAGE)


def _class_declaration(fact: ClassTokenFact, prop: str, value: str) -> DeclarationFact:
    """One resolved declaration of a class as a declaration fact whose value tokens sit at the class's position."""
    tokens = tuple(_placed(t, fact.line, fact.column) for t in value_tokens(component_values(value)))
    return DeclarationFact(DECLARATION, fact.file, fact.line, fact.column, fact.snippet, prop, value, False, tokens)


def _placed(token: CssValueToken, line: int, column: int) -> CssValueToken:
    return replace(token, line=line, column=column, children=tuple(_placed(c, line, column) for c in token.children))


def _declaration_issues(fact: DeclarationFact, ctx: CheckContext, add: AddIssue, definition: bool = False) -> None:
    known = ctx.known
    prop, val = fact.property, fact.value
    walked = list(color_walk(fact.value_tokens))
    tokens = [t for t, _ in walked]
    if prop.startswith("--ds-"):
        add(fact.line, fact.column, prop, val, "Override of reserved design token outside generated source")
    elif definition:
        for t in tokens:
            _framework_var_issues(t, lambda why, t=t: add(t.line, t.column, prop, val, why), known)
        return
    if prop == _INITIAL_VALUE and ctx.contrast is not None and ctx.contrast.has_color(val):
        return  # `@property` takes no `var()`: a token value is right there
    # Local custom properties may otherwise conceal raw literals.
    design_len = bool(DESIGN_LENGTH.fullmatch(prop)) or prop.startswith("--") or prop in EXTRA_LENGTH_PROPERTIES
    named_prop = prop.startswith("--") or any(s in prop for s in COLOR_PROPERTY_PARTS)
    floor = font_floor(prop, fact.value_tokens)
    for t, colors in walked:
        _token_issues(t, prop, val, design_len and t is not floor, ctx, add, named_prop or colors)
    if any(_REMOTE_URL.match(url) for t in tokens for url in _urls(t)):
        add(fact.line, fact.column, prop, val, "Remote/active CSS URL outside offline adapter")


def _urls(t: CssValueToken) -> list[str]:
    """The URLs a value token names itself (a function inside it is its own token)."""
    if t.type == "url":
        return [str(t.value)]
    if t.type == "function" and _lower(t.name or "") in _URL_FUNCTIONS:
        return [str(c.value) for c in t.children if c.type == "string"]
    return []


def _raw_length(t: CssValueToken, structural: frozenset[LengthKey]) -> bool:
    """Story 6.9: a length outside the structural values; alpha.1 named non-zero lengths only, so `0` and `100%` are
    raw only when the repo dropped them from the default structural values."""
    key = length_key(t)
    if key is None or key in structural:
        return False
    if key in DEFAULT_STRUCTURAL_KEYS:
        return True
    return t.type == "dimension" and t.value != 0


def _var_name(t: CssValueToken) -> str | None:
    return str(t.children[0].value) if t.children and t.children[0].type == "ident" else None


def _framework_var_issues(t: CssValueToken, here: Callable[[str], None], known: frozenset[str]) -> None:
    """A `var()` naming a Framework primitive or a `--ds-*` token that does not exist (alpha.1)."""
    n = _var_name(t) if t.type == "function" and t.name is not None and _lower(t.name) == "var" else None
    if n is None:
        return
    if n.startswith("--ds-primitive-"):
        here("Direct primitive use")
    elif n.startswith("--ds-") and n not in known:
        here("Unknown token " + n)


def _token_issues(t: CssValueToken, prop: str, val: str, design_len: bool, ctx: CheckContext, add: AddIssue,
                  named: bool) -> None:
    """`named`: a color name is a color here (a color property, or inside a function that takes colors)."""
    known = ctx.known

    def here(why: str) -> None:
        add(t.line, t.column, prop, val, why, literal_text(t))

    name = _lower(t.name) if t.name is not None else None
    if t.type == "hash":
        here("Raw color literal")
    if t.type == "function" and name in COLOR_FN and not token_color_function(t):
        here("Raw color function; use approved token or exception")
    if t.type == "function" and name == "var":
        _framework_var_issues(t, here, known)
        # Story 7.1a (AD-14): a repo token is valid only when the Token bridge maps it for the file's App scope
        # (`known` holds the Framework tokens and those); any other one, a repo primitive included, is unknown.
        n = _var_name(t)
        if n is not None and not n.startswith("--ds-") and n not in known:
            here("Unknown token " + n)
    if t.type == "ident" and named and _lower(str(t.value)) in NAMED_COLOR and _lower(str(t.value)) not in SYSTEM:
        here("Raw named color")
    if design_len and _raw_length(t, ctx.structural):
        here("Raw design length; token or reviewed structural exception required")


CHECK = CheckDecl(
    CSS_CHECK_ID,
    (DESIGN_RULE_ID,),
    frozenset({DECLARATION, CUSTOM_PROPERTY, AT_RULE, CLASS_TOKEN}),
    css_design_value_issues,
    # Story 6.7: HTML `class` tokens are resolved like `className`, so the HTML adapter feeds this Check too.
    adapters=frozenset({CSS_ADAPTER, JSX_ADAPTER, HTML_ADAPTER}),
)


def css_issues(text: str, known: set[str], file: str,
               breakpoints: frozenset[float] = frozenset()) -> list[dict[str, Any]]:
    """alpha.1 entry (`tools/mutation_tests.py` `V-04`): the CSS Source adapter, then this Check, on one text
    (Story 6.6: media query widths compared with `breakpoints`, px)."""
    source = css_facts(text, file)
    return CHECK.run(source.of_kinds(CHECK.fact_kinds), source.diagnostics,
                     CheckContext(Path(), Path(file), known=frozenset(known), breakpoints=breakpoints))
