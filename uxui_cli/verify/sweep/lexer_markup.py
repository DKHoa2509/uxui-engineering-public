"""The markup lexer of `raw-literal-sweep` (Story 6.9b; AD-11): `.html`, `.htm`, `.vue`, `.svelte`, `.astro`,
`.mdx`, read with the standard `html.parser` (never rendered, never run). Pure.

`<style>` content is CSS text (condition (d); `lang="scss"`/`less`/`stylus` read as their preprocessor); `<script>`
content (JS/TS types only) and an `.astro` front matter go to the JS/TS lexer; a `style` attribute is a declaration
list (c); an attribute named as a CSS property or style prop (`fill`, `bgcolor`, `stop-color`, Svelte `style:color`)
is (c); a bound attribute (`:x`, `v-bind:x`) is a JS expression; any other value is a class string (b) or a whole
value (a). A value holding a template expression (`{…}`, `{{…}}`) at (c) is `unanalyzed`. A `>` inside an unquoted
`{…}` of a Svelte, Astro or MDX tag does not end the tag (`markup_expressions`). CSS that does not parse, in `<style>`
or a static `style` attribute, is `recovered`, as in a `.css` file. Text that `html.parser` leaves unread on some Python
versions (a `<style>` that never closes, what follows a malformed character reference) is read too (`_Markup`).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field, replace
from html.parser import HTMLParser

from ...config import CSS_PROPERTY_NAMES, STYLE_ELEMENT, STYLE_PROP_NAMES
from ..adapters import Position, css_property
from ..css_literals import LengthKey
from .hits import MATCH_C, MATCH_D, SweepHit, block_hits, index_position, stylesheet_hits
from .lexer_css import css_sweep
from .lexer_js import js_sweep
from .markup_expressions import EXPRESSION_SUFFIXES, mask_expressions
from .platform_values import loading_attribute, platform_color
from .string_hits import string_hits

_SCRIPT = "script"
_STYLE_ATTR = "style"
_SVELTE_STYLE = "style:"
_BOUND = (":", "v-bind:")
_JS_TYPES = frozenset({"", "module", "text/javascript", "application/javascript", "text/typescript", "text/babel",
                       "text/jsx"})
_TS_LANGS = frozenset({"ts", "typescript"})
_STYLE_LANG_SUFFIX = {"scss": ".scss", "sass": ".sass", "less": ".less", "stylus": ".styl", "styl": ".styl"}
_TEMPLATE_EXPR = re.compile(r"\{")
_FRONT_MATTER = re.compile(r"\A---\r?\n(.*?)\r?\n---", re.S)
# Linear time on a start tag (security review): a name starts only after a character that cannot be in a name (so a
# long run of name characters with no `=` is tried once, not from each of its characters), possessive quantifiers.
_ATTRIBUTE = re.compile(r"""(?<![^\s"'<>/=])([^\s"'<>/=]++)\s*+=\s*+("([^"]*+)"|'([^']*+)'|([^\s"'=<>`]++))""")
_LOWER_STYLE_NAMES = frozenset(n.lower() for n in STYLE_PROP_NAMES)


@dataclass
class MarkupSweep:
    hits: list[SweepHit] = field(default_factory=list)
    unanalyzed: list[Position] = field(default_factory=list)
    recovered: bool = False


def _shift(h: SweepHit, start: Position) -> SweepHit:
    line = start.line + h.line - 1
    column = start.column + h.column - 1 if h.line == 1 else h.column
    return replace(h, line=line, column=column)


class _Markup(HTMLParser):
    """`feed` the text once, then `finish`; `close` is not used."""

    def __init__(self, structural: frozenset[LengthKey], out: MarkupSweep) -> None:
        # True: with False, `html.parser` stops at a malformed reference (`&#x`) and leaves the rest of the file unread.
        super().__init__(convert_charrefs=True)
        self.structural = structural
        self.out = out
        self.block: tuple[str, dict[str, str]] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        line, offset = self.getpos()
        raw = self.get_starttag_text() or ""
        written = {k: v or "" for k, v in attrs}
        for m in _ATTRIBUTE.finditer(raw):
            group = 3 if m.group(3) is not None else 4 if m.group(4) is not None else 5
            at = index_position(raw, m.start(group), Position(line, offset + 1))
            name, before = m.group(1).lower(), len(self.out.hits)
            if loading_attribute(tag, name):
                continue
            self._attribute(name, m.group(group), at)
            if platform_color(tag, name, written):
                self.out.hits[before:] = [replace(h, platform=True) for h in self.out.hits[before:]]
        if tag in (STYLE_ELEMENT, _SCRIPT):
            self.block = (tag, {k: (v or "") for k, v in attrs})

    def handle_endtag(self, tag: str) -> None:
        self.block = None

    def handle_data(self, data: str) -> None:
        if self.block is None:
            return
        tag, attrs = self.block
        line, offset = self.getpos()
        start = Position(line, offset + 1)
        if tag == STYLE_ELEMENT:
            suffix = _STYLE_LANG_SUFFIX.get(attrs.get("lang", "").lower())
            if suffix is None:
                hits, errors = stylesheet_hits(data, start, self.structural, MATCH_D)
                self.out.hits.extend(hits)
                self.out.recovered = self.out.recovered or bool(errors)
            else:
                found = css_sweep(data, suffix, self.structural)
                self.out.hits.extend(_shift(replace(h, match_rule=MATCH_D), start) for h in found.hits)
                self.out.unanalyzed.extend(Position(start.line + p.line - 1, p.column) for p in found.unanalyzed)
                self.out.recovered = self.out.recovered or found.recovered
        elif attrs.get("type", "").lower() in _JS_TYPES and "src" not in attrs:
            self._script(data, start, ".ts" if attrs.get("lang", "").lower() in _TS_LANGS else ".tsx")

    def finish(self) -> None:
        """Read what a `<style>` or `<script>` that never closes holds; after a tag that never closes nothing is left.

        In Python 3.11.9, the last 3.11 with an installer for Windows and macOS, `close` drops that content, and it
        searches the rest of the file again from every open tag: minutes for a file of 80 KB."""
        if self.cdata_elem is not None:
            self.handle_data(self.rawdata)

    def _script(self, code: str, start: Position, suffix: str) -> None:
        found = js_sweep(code, "script" + suffix, self.structural)
        self.out.hits.extend(_shift(h, start) for h in found.hits)
        self.out.unanalyzed.extend(Position(start.line + p.line - 1, start.column + p.column - 1 if p.line == 1
                                            else p.column) for p in found.unanalyzed)
        self.out.recovered = self.out.recovered or found.recovered

    def _attribute(self, name: str, value: str, at: Position) -> None:
        if name.startswith(_BOUND):
            self._script(f"({value})", Position(at.line, at.column - 1), ".ts")
            return
        prop = name[len(_SVELTE_STYLE):] if name.startswith(_SVELTE_STYLE) else name
        in_c = prop in _LOWER_STYLE_NAMES or css_property(prop) in CSS_PROPERTY_NAMES or prop in CSS_PROPERTY_NAMES
        if in_c and _TEMPLATE_EXPR.search(value):
            self.out.unanalyzed.append(at)
            return
        if name == _STYLE_ATTR:
            hits, errors = block_hits(value, at, self.structural, MATCH_C)
            self.out.hits.extend(hits)
            # A template expression is no CSS; without one, what does not parse is a syntax error of the page.
            self.out.recovered = self.out.recovered or (bool(errors) and _TEMPLATE_EXPR.search(value) is None)
            return
        self.out.hits.extend(string_hits(value, at, name, in_c, self.structural))


def markup_sweep(text: str, suffix: str, structural: frozenset[LengthKey]) -> MarkupSweep:
    out = MarkupSweep()
    body = text
    front = _FRONT_MATTER.match(text) if suffix == ".astro" else None
    parser = _Markup(structural, out)
    if front is not None:
        parser._script(front.group(1), Position(2, 1), ".ts")
        body = "\n" * text.count("\n", 0, front.end()) + text[front.end():]
    if suffix in EXPRESSION_SUFFIXES:
        body, unclosed = mask_expressions(body)
        if unclosed is not None:
            out.unanalyzed.append(index_position(body, unclosed, Position(1, 1)))
    parser.feed(body)
    parser.finish()
    out.hits.sort(key=lambda h: (h.line, h.column))
    return out
