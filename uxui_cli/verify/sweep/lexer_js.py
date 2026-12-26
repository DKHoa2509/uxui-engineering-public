"""The JS/TS lexer of `raw-literal-sweep` (Story 6.9b; AD-2, AD-11): token level, `tree-sitter` grammars by suffix,
never runs code.

Each string or template value (a `+` chain of literals is merged first; the branches of `?:` and the operands of `||`,
`??`, `&&` are values of their own, an operand of a comparison is none) is a hit at the first AD-11 condition it
meets: (d) a template tagged `styled`/`css`/`keyframes`/`createGlobalStyle`/`styled.*`/`styled(…)`/`*.attrs(…)` or the
content of a JSX `<style>`; (c) the value of an object key or JSX/markup attribute named as a colour- or
length-carrying CSS property (camelCase or kebab) or a known style prop (`sx`, `bg`, `p` …), at any depth, or any value
inside the arguments of a theme/style factory (`createTheme` …); (b) a class string with arbitrary values
(`bg-[#123456]`, `[color:#f00]`); (a) a whole value that is one colour, one length, CSS-only value, a declaration
list or a stylesheet. A bare number at a length-carrying object key is px, except at a style system spacing key
outside a React `style` object, and except structural values; at a geometry key (`width`, `top` ...) it is one only in
a style object (`js_style_objects.py`), as is a dynamic value there. `href`/`id`/`for`/`htmlFor`/`to` values are never
colours. A dynamic value at (c) or (d) is `unanalyzed` (file `CLASS_EXPRESSION_UNANALYZED`) unless the JSX/TSX Source
adapter already counts that place (`style`, `fill`/`stroke`/`color`, class props, CSS-in-JS calls and templates).
"""
from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from typing import Any

from ...config import (CLASS_PROP_NAMES, CLASS_PROP_SUFFIX, CSS_LENGTH_PROPERTIES, CSS_PROPERTY_NAMES,
                       DESIGN_VALUE_PROPS, STYLE_ELEMENT, STYLE_PROP_NAMES)
from ..adapters import (PLACEHOLDER, LocalValues, Position, SourceText, css_property, grammar_for, has_real_syntax_error, parse_tree,
                        typed_templates)
from ..css_literals import LengthKey, length_key, literal_text
from .dynamic_values import SPACING_KEYS, UNITLESS_PROPERTIES, attribute_counts, key_counts
from .hits import MATCH_C, MATCH_D, SweepHit, block_hits, stylesheet_hits
from .js_values import (DYNAMIC, Parents, Ranges, attr_name, captures, file_ranges, is_choice, is_dynamic, key_name,
                        static_value, style_template_tag)
from .js_style_objects import StyleObjects, geometry_key
from .js_platform import PlatformPlaces
from .literals import LENGTH, parse_value
from .string_hits import string_hits

PIXEL = "px"
# Props whose dynamic value the JSX/TSX Source adapter already counts (Story 6.3).
_ADAPTER_PROPS = frozenset({"style", *DESIGN_VALUE_PROPS, *CLASS_PROP_NAMES})
_NUMBER_TYPES = frozenset({"number", "unary_expression"})


@dataclass
class JsSweep:
    hits: list[SweepHit] = field(default_factory=list)
    unanalyzed: list[Position] = field(default_factory=list)
    recovered: bool = False
    has_jsx: bool = False


def _style_name(name: str) -> bool:
    return name in STYLE_PROP_NAMES or css_property(name) in CSS_PROPERTY_NAMES


class _Lexer:
    def __init__(self, src: SourceText, structural: frozenset[LengthKey], parents: Parents, ranges: Ranges,
                 styles: StyleObjects, values: LocalValues) -> None:
        self.values, self.platform = values, PlatformPlaces(src)
        self._constants: list[SweepHit] = []  # hits of constants, at the constant, by what uses them
        self.src, self.parents, self.styles = src, parents, styles
        self.structural = structural
        self.out = JsSweep()
        self.ranges = ranges
        self._contexts: dict[int, tuple[str | None, str | None]] = {}  # choice node id -> its context

    # --- string values ----------------------------------------------------------------------------------------

    def context(self, value: Any) -> tuple[str | None, str | None]:
        """(object key or attribute name holding the value, `attr`/`key`), climbing through wrappers."""
        path: list[int] = []
        found: tuple[str | None, str | None] | None = None
        while found is None:
            node = self.parents.outer(value)
            value = self.parents.of(node)
            if value is not None and (value.type == "ternary_expression" or is_choice(value, self.src)):
                found = self._contexts.get(value.id)  # each choice of a long chain is climbed once
                path.append(value.id)
            else:
                found = self._holder(node, value)
        self._contexts.update(dict.fromkeys(path, found))
        return found

    def _holder(self, node: Any, parent: Any) -> tuple[str | None, str | None]:
        if parent is None:
            return None, None
        if parent.type == "pair" and parent.child_by_field_name("value") == node:
            return key_name(parent, self.src), "key"
        if parent.type == "jsx_expression":
            parent = parent.parent
        if parent is not None and parent.type == "jsx_attribute":
            return attr_name(parent, self.src), "attr"
        return None, None

    def string_value(self, node: Any) -> None:
        value = static_value(node, self.src)
        name, kind = self.context(node)
        in_c = (name is not None and _style_name(name)) or Ranges.inside(self.ranges.factory, node)
        if value == DYNAMIC:
            if name is not None and not self._counts(name, kind, node):
                return
            # An operand of `||`, `??`, `&&` is counted once, with the whole expression.
            if in_c and not is_choice(self.parents.of(self.parents.outer(node)), self.src) and not self._adapter_counts(node, name if kind == "attr" else None):
                self.unanalyzed(node)
            return
        if not isinstance(value, tuple):
            return
        platform = name is not None and self.platform.wants(node, name, kind)
        if platform is not None:
            found = string_hits(value[0], value[1], name, in_c, self.structural)
            self.out.hits.extend(replace(h, platform=platform) for h in found)

    def _counts(self, name: str, kind: str | None, node: Any) -> bool:
        """Whether a value this file does not show may hide a raw one at `name` (`dynamic_values.py`)."""
        if Ranges.inside(self.ranges.factory, node):
            return True
        if kind == "attr":
            return attribute_counts(name, node, self.src)
        return key_counts(name, node, self.src, self.styles.around(node))

    def _constant(self, value: Any, name: str) -> bool:
        """`bg={BRAND}` with `const BRAND = 'tomato'` in this file: read as if it were written here."""
        text = self.values.text(value)
        if text is None:
            return False
        inner, start = self.src.inner(text)
        self._constants.extend(string_hits(inner, start, name, True, self.structural))
        return True

    def finish(self) -> None:
        """The hits of constants no other condition found."""
        known = {(h.line, h.column) for h in self.out.hits}
        self.out.hits.extend({(h.line, h.column): h for h in self._constants if (h.line, h.column) not in known}.values())
        self.out.hits.sort(key=lambda h: (h.line, h.column))

    def _adapter_counts(self, node: Any, attr: str | None) -> bool:
        """The JSX/TSX adapter already counts a dynamic value here: a JSX attribute it reads, or a place inside
        `style`/`css()`/`styled.*()` (object keys outside those are the sweep's own)."""
        return (attr in _ADAPTER_PROPS or (attr or "").endswith(CLASS_PROP_SUFFIX)
                or Ranges.inside(self.ranges.adapter, node))

    # --- numbers, dynamic values at (c), templates (d), <style> ------------------------------------------------

    def pair(self, pair: Any) -> None:
        name = key_name(pair, self.src)
        value = pair.child_by_field_name("value")
        if name is None or value is None or (geometry_key(name) and not self.styles.holds(pair)):
            return
        in_c = _style_name(name) or Ranges.inside(self.ranges.factory, pair)
        node = self.parents.outer(value)
        if node.type in _NUMBER_TYPES and css_property(name) in CSS_LENGTH_PROPERTIES:
            if css_property(name) not in UNITLESS_PROPERTIES:
                self._number(node, name, Ranges.inside(self.ranges.style_attr, pair))
        elif in_c and value.type not in ("string", "template_string", "binary_expression") and is_dynamic(value, self.src):
            if not self._adapter_counts(value, None) and not self._constant(value, name) and self._counts(name, "key", value):
                self.unanalyzed(value)

    def _number(self, node: Any, key: str, react_style: bool) -> None:
        text = self.src.text(node).replace(" ", "")
        if not re.fullmatch(r"-?\d+(\.\d+)?", text) or (key in SPACING_KEYS and not react_style):
            return
        tokens = parse_value(text + PIXEL)
        if len(tokens) != 1 or length_key(tokens[0]) in self.structural:
            return
        at = self.src.start(node)
        self.out.hits.append(SweepHit(at.line, at.column, literal_text(tokens[0]), LENGTH, css_property(key), MATCH_C,
                                      f"{key}: {text}"))

    def attr(self, attr: Any) -> None:
        name = attr_name(attr, self.src)
        value = attr.named_children[1] if len(attr.named_children) > 1 else None
        if value is None or value.type != "jsx_expression" or not _style_name(name):
            return
        inner = [c for c in value.named_children if c.type != "comment"]
        if inner and inner[0].type not in ("string", "template_string", "binary_expression", "object") \
                and is_dynamic(inner[0], self.src) and not self._adapter_counts(value, name) \
                and not self._constant(inner[0], name) and self._counts(name, "attr", inner[0]):
            self.unanalyzed(value)

    def template(self, call: Any) -> None:
        args = call.child_by_field_name("arguments")
        function = call.child_by_field_name("function")
        if args is not None and args.type == "template_string" and style_template_tag(function, self.src):
            self.css_template(args)

    def css_template(self, template: Any) -> None:
        text, start = _placeholder_text(template, self.src)
        self._css(text, block_hits(text, start, self.structural, MATCH_D))

    def _css(self, text: str, found: tuple[list[SweepHit], int]) -> None:
        """Hits of CSS text; what does not parse is `recovered`, unless a dynamic part (counted elsewhere) is why."""
        self.out.hits.extend(found[0])
        self.out.recovered = self.out.recovered or (bool(found[1]) and PLACEHOLDER not in text)

    def style_element(self, el: Any) -> None:
        if not _is_style_element(el, self.src):
            return
        for child in el.named_children[1:]:
            target = child
            if child.type == "jsx_expression":
                inner = [c for c in child.named_children if c.type != "comment"]
                target = inner[0] if inner else None
            if target is None or target.type not in ("jsx_text", "string", "template_string"):
                continue
            if target.type == "jsx_text":
                text, start = self.src.text(target), self.src.start(target)
            else:
                text, start = _placeholder_text(target, self.src) if target.type == "template_string" \
                    else self.src.inner(target)
                if target.type == "template_string" and is_dynamic(target, self.src):
                    self.unanalyzed(target)
            self._css(text, stylesheet_hits(text, start, self.structural, MATCH_D))

    def unanalyzed(self, node: Any) -> None:
        self.out.unanalyzed.append(self.src.start(node))


def _placeholder_text(template: Any, src: SourceText) -> tuple[str, Position]:
    data = bytearray(src.bytes[template.start_byte + 1:template.end_byte - 1])
    for sub in reversed(template.named_children):
        if sub.type == "template_substitution":
            a, b = sub.start_byte - template.start_byte - 1, sub.end_byte - template.start_byte - 1
            piece = data[a:b].decode("utf-8", "replace")
            data[a:b] = "".join(c if c == "\n" else PLACEHOLDER for c in piece).encode("utf-8")
    return data.decode("utf-8", "replace"), src.inner(template)[1]


def _skip_string(node: Any, parent: Any, src: SourceText) -> bool:
    """Strings handled elsewhere or not values: part of a `+` chain or a comparison, a key, an import source, a tagged template, the
    content of a substitution or of a JSX `<style>`."""
    if parent is None:
        return True
    if parent.type == "binary_expression":
        return not is_choice(parent, src)
    if parent.type == "pair" and parent.child_by_field_name("key") == node:
        return True
    if parent.type in ("import_statement", "export_statement", "template_substitution", "call_expression"):
        return parent.type != "call_expression" or parent.child_by_field_name("arguments") == node
    return parent.type == "jsx_expression" and _is_style_element(parent.parent, src)


def _is_style_element(el: Any, src: SourceText) -> bool:
    if el is None or el.type != "jsx_element" or not el.named_children:
        return False
    name = el.named_children[0].child_by_field_name("name")
    return name is not None and src.text(name) == STYLE_ELEMENT


def _has_jsx(found: dict[str, list[Any]]) -> bool:
    return bool(found.get("el") or found.get("self"))


def text_holds_jsx(text: str, file: str) -> bool:
    """`JsSweep.has_jsx` alone: from the tree, whether or not the values of the file can be read."""
    grammar = grammar_for(file)
    return _has_jsx(captures(parse_tree(text.encode("utf-8"), grammar).root_node, grammar))


def js_sweep(text: str, file: str, structural: frozenset[LengthKey]) -> JsSweep:
    """Hits and unanalyzed places of one JS/TS file (grammar by suffix); raises `AdapterDependencyMissing` when the
    parser cannot be loaded."""
    src = SourceText(text)
    grammar = grammar_for(file)
    tree = parse_tree(src.bytes, grammar)
    found = captures(tree.root_node, grammar)
    parents = Parents(found)
    ranges = file_ranges(found, src)
    styles = StyleObjects(found, src, (*ranges.factory, *ranges.style_attr, *ranges.adapter))
    lexer = _Lexer(src, structural, parents, ranges, styles, LocalValues(tree.root_node, src, ()))
    lexer.out.recovered = has_real_syntax_error(tree.root_node, src, file)
    lexer.out.has_jsx = _has_jsx(found)
    handlers: tuple[tuple[str, Callable[[Any], None]], ...] = (
        ("pair", lexer.pair), ("call", lexer.template), ("attr", lexer.attr), ("el", lexer.style_element))
    for key, handle in handlers:
        for node in found.get(key, []):
            handle(node)
    css_templates: set[int] = set()
    for typed in typed_templates([*found.get("bin", []), *found.get("inst", [])], found.get("tpl", []), src, grammar,
                                 lambda tag: style_template_tag(tag, src)):
        if typed.proved:  # else counted by the JSX/TSX adapter
            lexer.css_template(typed.template)
            css_templates.add(typed.template.id)
    for key in ("str", "tpl", "bin"):
        for node in found.get(key, []):
            parent = parents.of(node)
            if key == "bin" and (parent is not None and parent.type == "binary_expression") \
                    and (is_choice(node, src) or not is_choice(parent, src)):
                continue
            if key != "bin" and (node.id in css_templates or _skip_string(node, parent, src)):
                continue
            if key == "bin" and static_value(node, src) is None:
                continue
            lexer.string_value(node)
    lexer.finish()
    return lexer.out
