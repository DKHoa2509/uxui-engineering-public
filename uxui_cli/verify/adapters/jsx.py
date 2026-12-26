"""Source adapter JSX/TSX (`tree-sitter-typescript`, AD-11): the facts of one `.tsx`/`.jsx`/`.js`/`.mjs`/`.cjs` (grammar
`tsx`) or `.ts`/`.mts`/`.cts` (grammar `typescript`) file (Story 6.3).

A pure function of the file text: it never reads the disk and never runs the code it parses (AD-2).

- `element`: one per JSX opening or self-closing tag (not fragments): `tag` as written, `attributes` (name, value)
  in order: a string's text, an expression's source with its braces, `None` for a valueless prop; a spread is
  (`...`, its source), unless it is a local constant the adapter can follow (`jsx_bindings.py`): then its props.
  `parentId` and, for a button or link, `content` (`jsx_content.py`).
- `class_token`: each class of the static parts of a `className`/`class` value (string, template, `+` of strings)
  and of each class-merge call (`cn()`, `cva()` ...; Story 6.4, `jsx_class.py`), sharing the element's `elementId`,
  resolved by the Tailwind resolver (`tailwind.py`); and of `createElement`/`.attrs()` props, `el.className = …` and
  `classList.add(…)` (`jsx_props.py`, no `elementId`).
- `declaration` / `custom_property`: each literal entry of a `style` object (a bare number is pixels, as React reads
  it) or `style` string, each literal `fill`/`stroke`/`color` prop, each declaration of a CSS-in-JS template
  (`styled.*`, `styled(…)`, `css`, `keyframes`, `createGlobalStyle`, with or without type arguments:
  `jsx_type_arguments.py`) and of an object given to `css(…)` /
  `styled.*(…)`.
- Diagnostics: `unanalyzed-expression` for each class or style expression it cannot read statically (a dynamic class
  value, wherever a class key is written (`jsx_class_keys.py`), a spread prop, `style={box}`, a non-literal
  style entry or spread, a template with substitutions or
  after `<…>` that is not proved to be type arguments, a non-literal `fill`/`stroke`/`color`, a non-static argument
  of a class-merge call; Story 6.5: a `role`, `tabIndex` or `input` `type` expression that keeps the element Check
  `click-non-interactive` from deciding an element, `a11y_elements.click_access`; HTML in a string, `jsx_markup.py`); `unresolved-class` for each Tailwind class not resolved; `recovered-parse-error`
  for each syntax error `tree-sitter` recovered from. Nothing inside an error node gives a fact. Neither is an Issue:
  the engine gives the file `CLASS_EXPRESSION_UNANALYZED` / `PARSE_ERROR_RECOVERED` (partly checked, AD-11).

Literal values of other props (`sx`, `bg`, `p`, `css`, `stopColor`) and `<style>` in JSX belong to `raw-literal-sweep`
(Story 6.9b), not to this adapter.
"""
from __future__ import annotations

from collections.abc import Collection
from typing import Any

from ...config import (CLASS_PROP_NAMES, CLASS_PROP_SUFFIX, CSS_IN_JS_ROOTS, DEFAULT_CLASS_MERGE_FUNCTIONS,
                       DESIGN_VALUE_PROPS, READ_CLASS_PROPS)
from ..a11y_elements import SPREAD_PROP, Verdict, click_access
from ..facts import (CLASS_TOKEN, CUSTOM_PROPERTY, DECLARATION, ELEMENT, FIRST_ELEMENT_ID, RECOVERED_PARSE_ERROR,
                     UNANALYZED_EXPRESSION, ElementFact, SourceFacts)
from ..snippet import snippet_text
from .jsx_callee import callee, is_text_method
from .jsx_class_keys import KEY_NODES
from .jsx_content import ELEMENT as JSX_ELEMENT
from .jsx_css import PLACEHOLDER, css_property, declaration, declaration_list_facts, number_value, template_facts
from .jsx_parse import (Position, SourceText, grammar_for, has_real_syntax_error, is_ts_export_type_star_error,
                        parse_tree, walk)
from .jsx_elements import OPENING_TAG, STYLE_PROP, ElementReader
from .jsx_markup import markup_places, may_hold_markup
from .jsx_props import ASSIGNMENTS
from .jsx_type_arguments import OPENING_NODES, TEMPLATE, typed_templates

# `rel` of the link whose color a browser wants written out.
MASK_ICON = "mask-icon"
# Fact kinds this adapter emits.
JSX_FACT_KINDS = frozenset({DECLARATION, CUSTOM_PROPERTY, CLASS_TOKEN, ELEMENT})
# The emotion call whose object arguments are styles.
CSS_CALL = "css"
RECOVERED_MESSAGE = "Syntax the grammar could not parse; the rest of the file was read (partly checked)"
_TAGS = (OPENING_TAG, "jsx_self_closing_element")


class _Reader(ElementReader):
    """Facts and diagnostics of one file, in the order the tree is walked."""

    def __init__(self, src: SourceText, file: str, merge_functions: Collection[str], root: Any) -> None:
        super().__init__(src, file, merge_functions, root)
        self._next_element_id = FIRST_ELEMENT_ID

    # --- JSX elements -----------------------------------------------------------------------------------------

    def element(self, node: Any) -> None:
        name = node.child_by_field_name("name")
        if name is None:
            return  # a fragment `<>` has no tag and no prop
        element_id = self._next_element_id
        self._next_element_id += 1
        at = self.src.start(node)
        attributes: list[tuple[str, str | None]] = []
        nodes: dict[str, Any] = {}
        for attr in node.children_by_field_name("attribute"):
            if attr.type == "jsx_attribute":
                self.attribute_owner[attr.start_byte] = element_id
                attributes.append(self._attribute(attr, element_id))
                nodes[attributes[-1][0]] = attr
            else:  # `{...props}`
                known = self.spread(attr)
                if known is None:
                    attributes.append(self.raw_attribute(attr))
                    self.unanalyzed(attr)
                else:  # a local constant without a class or style key: read as props written here
                    attributes.extend((name, text) for name, text, _ in known)
                    nodes.update((name, attr) for name, _, _ in known)
        # Story 6.5: a prop value the element Checks need but cannot read statically is counted like a class expression
        # (`finish_clicks`, once the whole file was read).
        verdict, undecided = click_access(self.src.text(name), attributes, jsx=True)
        if verdict is Verdict.UNKNOWN:
            self._open_clicks[element_id] = [nodes[prop] for prop in undecided]
        # Facts are sorted by position at the end: the element (at `<`) comes before the facts of its props.
        self.facts.append(ElementFact(ELEMENT, self.file, at.line, at.column, snippet_text(self.src.text(node)),
                                      self.src.text(name), tuple(attributes), element_id, self.parent_of(node, element_id),
                                      self.content_of(node, self.src.text(name))))

    def _attribute(self, attr: Any, element_id: int) -> tuple[str, str | None]:
        parts = attr.named_children
        name = self.src.text(parts[0])
        value = parts[1] if len(parts) > 1 else None
        if value is None:
            return name, None
        text = self.src.inner(value)[0] if value.type == "string" else self.src.text(value)
        if name in READ_CLASS_PROPS:
            if self.class_value(_expression(value), element_id):
                self.unanalyzed(value)
        elif name in CLASS_PROP_NAMES or name.endswith(CLASS_PROP_SUFFIX):
            self.written_class(_expression(value))
        elif name == STYLE_PROP:
            self._style_value(value)
        elif name in DESIGN_VALUE_PROPS:
            literal = self._literal(name, _expression(value))
            if literal is None:
                self.unanalyzed(value)
            elif not self._mask_icon(name, attr):  # its color must be raw: the sweep compares it with the tokens
                self.facts.append(declaration(self.file, name, literal[0], self.src.start(attr), literal[1]))
        return name, text

    def _mask_icon(self, name: str, attr: Any) -> bool:
        """`<link rel="mask-icon" color="#…">`."""
        tag = attr.parent
        if name != "color" or self.src.text(tag.child_by_field_name("name")) != "link":
            return False
        return any(self.raw_attribute(a) == ("rel", MASK_ICON) for a in tag.children_by_field_name("attribute"))

    # --- style values -----------------------------------------------------------------------------------------

    def _style_value(self, value: Any) -> None:
        if value.type == "string":
            text, at = self.src.inner(value)
            facts, errors = declaration_list_facts(text, self.file, at)
            self.facts.extend(facts)
            if errors:
                self.unanalyzed(value)
            return
        expr = _expression(value)
        if expr is not None and expr.type == "object":
            self.style_object(expr)
        else:
            self.unanalyzed(value)

    def style_object(self, obj: Any) -> None:
        for entry in obj.named_children:
            if entry.type == "comment":
                continue
            key = entry.child_by_field_name("key") if entry.type == "pair" else None
            name = self._key(key) if key is not None else None
            literal = self._literal(name, entry.child_by_field_name("value")) if name is not None else None
            if literal is None:
                self.unanalyzed(entry)  # spread, shorthand, method, computed key or non-literal value
            else:
                self.facts.append(declaration(self.file, css_property(name or ""), literal[0], self.src.start(key),
                                              literal[1]))

    def _key(self, key: Any) -> str | None:
        if key.type in ("property_identifier", "identifier", "number"):
            return self.src.text(key)
        if key.type == "string":
            return self.src.inner(key)[0]
        return None

    def _literal(self, key: str | None, node: Any) -> tuple[str, Position] | None:
        """(CSS value, position of its text) of a literal string, template without substitution or number, or of the one
        `const` of the file that holds such a string."""
        node = self.values.text(node) or node
        if node is None:
            return None
        if node.type == "string":
            return self.src.inner(node)
        if node.type == "template_string" and not any(c.type == "template_substitution" for c in node.named_children):
            return self.src.inner(node)
        if node.type == "number":
            return number_value(key or "", self.src.text(node)), self.src.start(node)
        operator = node.child_by_field_name("operator")
        argument = node.child_by_field_name("argument")
        if (node.type == "unary_expression" and operator is not None and self.src.text(operator) == "-"
                and argument is not None and argument.type == "number"):
            return "-" + number_value(key or "", self.src.text(argument)), self.src.start(node)
        return None

    # --- CSS-in-JS --------------------------------------------------------------------------------------------

    def call(self, node: Any) -> None:
        function, arguments = node.child_by_field_name("function"), node.child_by_field_name("arguments")
        if function is None or arguments is None:
            return
        self.props_call(function, arguments)
        self.component_call(function, arguments)
        found = callee(function, self.src)
        if is_text_method(function, found):
            return  # `css.includes(s)`: a text or a list called `css`
        if arguments.type == "template_string":
            if self.style_tag(function):
                self._template(arguments)
        elif (function.type == "identifier" and found.root == CSS_CALL) or (
                function.type == "member_expression" and found.root in CSS_IN_JS_ROOTS and not found.attrs):
            for arg in arguments.named_children:
                if arg.type == "object":
                    self.style_object(arg)
                elif arg.type != "comment":
                    self.unanalyzed(arg)

    def style_tag(self, tag: Any) -> bool:
        found = callee(tag, self.src)
        return found.root in CSS_IN_JS_ROOTS or found.attrs

    def typed_templates(self, opening: list[Any], templates: list[Any], grammar: str) -> None:
        """The CSS-in-JS templates whose tag has type arguments, which the grammar does not read as such."""
        for typed in typed_templates(opening, templates, self.src, grammar, self.style_tag):
            if typed.proved:
                self._template(typed.template)
            else:
                self.unanalyzed(typed.template)

    def _template(self, template: Any) -> None:
        text, at = self.template_text(template)
        facts, errors = template_facts(text, self.file, at)
        self.facts.extend(facts)
        if PLACEHOLDER in text or errors:
            self.unanalyzed(template)


def _expression(value: Any) -> Any:
    """The expression of a prop value: a `{…}` container's inner expression, or the value itself."""
    if value is not None and value.type == "jsx_expression":
        inner = [c for c in value.named_children if c.type != "comment"]
        return inner[0] if inner else None
    return value


def jsx_facts(text: str, file: str,
              class_merge_functions: Collection[str] = DEFAULT_CLASS_MERGE_FUNCTIONS) -> SourceFacts:
    """Facts of one JS/TS file (`file`: its project-relative path, whose suffix picks the grammar;
    `class_merge_functions`: the calls whose classes are read, `config.class_merge_functions`); raises
    `AdapterDependencyMissing` when the parser cannot be loaded."""
    src = SourceText(text)
    grammar = grammar_for(file)
    tree = parse_tree(src.bytes, grammar)
    reader = _Reader(src, file, class_merge_functions, tree.root_node)
    opening: list[Any] = []
    templates: list[Any] = []
    merge_end = 0  # end byte of the last class-merge call read
    for node in walk(tree.root_node):
        if node.is_missing or (node.type == "ERROR" and not is_ts_export_type_star_error(node, src, file)):
            reader.note(RECOVERED_PARSE_ERROR, node, RECOVERED_MESSAGE)
        elif node.type == JSX_ELEMENT:
            reader.enter_element(node)
        elif node.type in _TAGS:
            reader.element(node)
        elif node.type == "call_expression":
            reader.call(node)
            # A call inside another class-merge call is read with that one (the walk goes in source order).
            if node.start_byte >= merge_end and reader.merge_name(node) is not None:
                merge_end = node.end_byte
                if node.start_byte not in reader.read_calls:
                    reader.merge_call(node, reader.element_of(node))
        elif node.type in ASSIGNMENTS:
            reader.class_assignment(node)
        elif node.type in KEY_NODES:
            if node.start_byte >= merge_end:  # a variants config is read with its call
                reader.class_key_node(node)
        elif node.type == "jsx_attribute":
            reader.enter_attribute(node)
        elif node.type in OPENING_NODES:
            opening.append(node)
        elif node.type == TEMPLATE:
            templates.append(node)
        if node.type == "ERROR":  # its content gives no fact, but may be the tag of the template after it
            opening.extend(n for n in walk(node, into_errors=True) if n.type in OPENING_NODES)
    reader.typed_templates(opening, templates, grammar)
    reader.diagnostics.extend(markup_places(tree.root_node, src, file) if may_hold_markup(text) else ())  # HTML in strings
    if has_real_syntax_error(tree.root_node, src, file) and not any(
            d.kind == RECOVERED_PARSE_ERROR for d in reader.diagnostics):
        reader.note(RECOVERED_PARSE_ERROR, tree.root_node, RECOVERED_MESSAGE)
    reader.finish_clicks()
    facts = sorted(reader.facts, key=lambda f: (f.line, f.column))
    diagnostics = sorted(reader.diagnostics, key=lambda d: (d.line, d.column))
    return SourceFacts(file, tuple(facts), tuple(diagnostics))
