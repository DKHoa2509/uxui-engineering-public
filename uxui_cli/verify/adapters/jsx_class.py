"""Classes of the JSX/TSX Source adapter (Stories 6.3, 6.4; FR-22; AD-10, AD-11): `className` values and class-merge
calls -> `class_token` facts, each resolved by the Tailwind resolver (`tailwind.resolve_class`).

- `className`/`class`: the static parts of a string, template or `+` of strings (Story 6.3); a value that is
  a class-merge call is read as that call.
- Class-merge calls (`cn`, `cva`, `clsx`, `twMerge` and the names `adapterOptions.jsx.classMergeFunctions` adds,
  matched on the callee as written, `tw.merge` included): a string or a template without substitution, the string
  branches of `cond && '…'`, `a || '…'`, `c ? '…' : '…'`, the static keys of an object (`{ 'text-[11px]': big }`, the
  values are conditions), array items and nested class-merge calls are read; for `cva` the second argument is its
  config, whose string values are classes at any depth (`variants.size.sm`). Any other argument (`base`,
  `getVariant()`, `...rest`, a computed key) is one `unanalyzed-expression`; `true`/`false`/`null`/`undefined` and
  numbers are skipped. A call inside a JSX attribute shares that element's `elementId`; elsewhere (a `.ts` file) the
  facts have none.
- Each class whose value the resolver cannot give (`bg-primary`, `p-4`) also gets an `unresolved-class` diagnostic.
"""
from __future__ import annotations

from collections.abc import Collection
from typing import Any

from ..facts import (CLASS_TOKEN, UNANALYZED_EXPRESSION, UNRESOLVED_CLASS, ClassTokenFact, Diagnostic, Fact)
from ..snippet import snippet_text
from .jsx_css import PLACEHOLDER
from .jsx_parse import Position, SourceText, char_positions
from .tailwind import UNRESOLVED_MESSAGE, resolve_class

# Longest snippet of a diagnostic (an error node or an expression can span the whole file).
DIAGNOSTIC_SNIPPET_MAX = 120
UNANALYZED_MESSAGE = "Class or style expression not analyzable statically (partly checked)"
# The class-merge function whose second argument is a variants config (`cva(base, { variants })`).
CVA_FUNCTION = "cva"
_SKIPPED = frozenset({"true", "false", "null", "undefined", "number", "comment"})
_STRINGS = ("string", "template_string")
_CONDITION_OPERATORS = frozenset({"&&"})
_VALUE_OPERATORS = frozenset({"||", "??"})
_ATTRIBUTE_HOSTS = frozenset({"jsx_opening_element", "jsx_self_closing_element"})


class ClassReader:
    """Facts and diagnostics of one file, in the order the tree is walked (base of the JSX reader)."""

    def __init__(self, src: SourceText, file: str, merge_functions: Collection[str]) -> None:
        self.src, self.file = src, file
        self.merge_functions = frozenset(merge_functions)
        self.facts: list[Fact] = []
        self.diagnostics: list[Diagnostic] = []
        self.element_ids: dict[tuple[int, int], int] = {}  # (start, end byte) of a tag -> its `elementId`

    def note(self, kind: str, node: Any, message: str) -> None:
        at = self.src.start(node)
        text = self.src.text(node) or node.type
        self.diagnostics.append(Diagnostic(kind, self.file, at.line, at.column,
                                           snippet_text(text[:DIAGNOSTIC_SNIPPET_MAX]), message))

    def unanalyzed(self, node: Any) -> None:
        self.note(UNANALYZED_EXPRESSION, node, UNANALYZED_MESSAGE)

    # --- tokens -----------------------------------------------------------------------------------------------

    def _token(self, raw: str, at: Position, element_id: int | None) -> None:
        resolved = resolve_class(raw)
        self.facts.append(ClassTokenFact(CLASS_TOKEN, self.file, at.line, at.column, raw, raw, resolved.declarations,
                                         resolved.alpha, element_id, resolved.variants))
        if resolved.unresolved:
            self.diagnostics.append(Diagnostic(UNRESOLVED_CLASS, self.file, at.line, at.column, raw,
                                               UNRESOLVED_MESSAGE))

    def class_chars_tokens(self, node: Any, element_id: int | None) -> bool:
        """Class tokens of the static parts of a string/template/`+` expression; True when a part is dynamic."""
        chars: list[tuple[str, Position | None]] = []
        dynamic = self._class_chars(node, chars)
        word: list[tuple[str, Position | None]] = []
        for ch, at in [*chars, (" ", None)]:
            if not ch.isspace():
                word.append((ch, at))
                continue
            raw = "".join(c for c, _ in word)
            first = word[0][1] if word else None
            if raw and PLACEHOLDER not in raw and first is not None:
                self._token(raw, first, element_id)
            word = []
        return dynamic

    def class_prop_tokens(self, node: Any, element_id: int | None) -> bool:
        """Static class tokens of a `className`/`class` prop (strings, templates, `+`, `?:`, `&&`, `||`, `??`,
        and `[...].filter(Boolean).join(' ')` / `[...].join(' ')`); True when any branch/part is dynamic."""
        if node is None:
            return False
        kind = node.type
        if kind in _SKIPPED:
            return False
        if kind in _STRINGS or (kind == "binary_expression" and self._operator(node) == "+"):
            return self.class_chars_tokens(node, element_id)
        if kind == "parenthesized_expression" and node.named_child_count == 1:
            return self.class_prop_tokens(node.named_children[0], element_id)
        if kind == "ternary_expression":
            c = self.class_prop_tokens(node.child_by_field_name("consequence"), element_id)
            a = self.class_prop_tokens(node.child_by_field_name("alternative"), element_id)
            return c or a
        if kind == "binary_expression" and self._operator(node) in _CONDITION_OPERATORS:
            return self.class_prop_tokens(node.child_by_field_name("right"), element_id)
        if kind == "binary_expression" and self._operator(node) in _VALUE_OPERATORS:
            left = self.class_prop_tokens(node.child_by_field_name("left"), element_id)
            right = self.class_prop_tokens(node.child_by_field_name("right"), element_id)
            return left or right
        arr = self._array_join_source(node)
        if arr is not None:
            bad = False
            for i in arr.named_children:
                if i.type != "comment":
                    bad = (i.type == "spread_element" or self.class_prop_tokens(i, element_id)) or bad
            return bad
        return True

    def _array_join_source(self, node: Any) -> Any | None:
        """Return the `array` node of `[...].join(' ')` or `[...].filter(Boolean).join(' ')`, else None."""
        if node.type != "call_expression":
            return None
        fn, args = node.child_by_field_name("function"), node.child_by_field_name("arguments")
        if fn is None or fn.type != "member_expression" or args is None:
            return None
        prop = fn.child_by_field_name("property")
        join_args = [a for a in args.named_children if a.type != "comment"]
        if prop is None or self.src.text(prop) != "join" or len(join_args) > 1 or (join_args and join_args[0].type != "string"):
            return None
        target = fn.child_by_field_name("object")
        if target is None or target.type == "array":
            return target
        if target.type == "call_expression":
            tfn, targs = target.child_by_field_name("function"), target.child_by_field_name("arguments")
            if tfn is not None and tfn.type == "member_expression" and targs is not None:
                tprop = tfn.child_by_field_name("property")
                tlist = [a for a in targs.named_children if a.type != "comment"]
                if tprop is not None and self.src.text(tprop) == "filter" and len(tlist) == 1 and self.src.text(tlist[0]).strip() == "Boolean":
                    obj = tfn.child_by_field_name("object")
                    return obj if obj is not None and obj.type == "array" else None
        return None

    def _class_chars(self, node: Any, out: list[tuple[str, Position | None]]) -> bool:
        """Append the characters of a class expression (a dynamic part as one `PLACEHOLDER`); True when dynamic."""
        if node is None:
            return False
        if node.type in _STRINGS:
            text, at = self.template_text(node) if node.type == "template_string" else self.src.inner(node)
            out.extend(zip(text, char_positions(text, at)))
            return PLACEHOLDER in text
        if node.type == "parenthesized_expression" and node.named_child_count == 1:
            return self._class_chars(node.named_children[0], out)
        operator = node.child_by_field_name("operator")
        if node.type == "binary_expression" and operator is not None and self.src.text(operator) == "+":
            left = self._class_chars(node.child_by_field_name("left"), out)
            return self._class_chars(node.child_by_field_name("right"), out) or left
        out.append((PLACEHOLDER, None))
        return True

    def template_text(self, node: Any) -> tuple[str, Position]:
        """Inner text of a template with each substitution's code points replaced by `PLACEHOLDER` (newlines kept)."""
        data = bytearray(self.src.bytes[node.start_byte + 1:node.end_byte - 1])
        # Last first: a placeholder takes more bytes than most characters it replaces, so earlier offsets stay valid.
        for sub in reversed(node.named_children):
            if sub.type == "template_substitution":
                start, end = sub.start_byte - node.start_byte - 1, sub.end_byte - node.start_byte - 1
                piece = data[start:end].decode("utf-8", "replace")
                data[start:end] = "".join(c if c == "\n" else PLACEHOLDER for c in piece).encode("utf-8")
        return data.decode("utf-8", "replace"), self.src.inner(node)[1]

    # --- class-merge calls ------------------------------------------------------------------------------------

    def merge_name(self, node: Any) -> str | None:
        """The class-merge function a call node calls, None when it is not one."""
        if node is None or node.type != "call_expression":
            return None
        function = node.child_by_field_name("function")
        name = "".join(self.src.text(function).split()) if function is not None else ""
        return name if name in self.merge_functions else None

    def merge_value(self, node: Any) -> bool:
        """A class value read through its class-merge call when the walk reaches it: `cn(…)`, or `cva(…)(…)` (every
        class of the config is read, whichever variant applies)."""
        if self.merge_name(node) is not None:
            return True
        if node is None or node.type != "call_expression":
            return False
        function = node.child_by_field_name("function")
        return self.merge_name(function) is not None

    def nested_in_merge(self, node: Any) -> bool:
        """`node` is inside the arguments of a class-merge call (read with that call)."""
        parent = node.parent
        while parent is not None:
            if self.merge_name(parent) is not None:
                return True
            parent = parent.parent
        return False

    def element_of(self, node: Any) -> int | None:
        """`elementId` of the JSX element whose attribute holds `node`, None outside any attribute."""
        parent = node.parent
        while parent is not None:
            if parent.type == "jsx_attribute":
                host = parent.parent
                if host is not None and host.type in _ATTRIBUTE_HOSTS:
                    return self.element_ids.get((host.start_byte, host.end_byte))
                return None
            parent = parent.parent
        return None

    def merge_call(self, node: Any, element_id: int | None) -> None:
        """Class tokens of one class-merge call (see the module text)."""
        name = self.merge_name(node)
        arguments = node.child_by_field_name("arguments")
        if name is None or arguments is None:
            return
        if arguments.type in _STRINGS:  # tagged template: tw`p-[3px]`
            if self.class_chars_tokens(arguments, element_id):
                self.unanalyzed(arguments)
            return
        args = [a for a in arguments.named_children if a.type != "comment"]
        for index, arg in enumerate(args):
            if name == CVA_FUNCTION and index == 1 and arg.type == "object":
                self._cva_config(arg, element_id)
            else:
                self._merge_arg(arg, element_id)

    def _merge_arg(self, node: Any, element_id: int | None) -> None:
        kind = node.type
        if kind in _SKIPPED:
            return
        if kind in _STRINGS or (kind == "binary_expression" and self._operator(node) == "+"):
            if self.class_chars_tokens(node, element_id):
                self.unanalyzed(node)
        elif kind == "parenthesized_expression" and node.named_child_count == 1:
            self._merge_arg(node.named_children[0], element_id)
        elif kind == "binary_expression" and self._operator(node) in _CONDITION_OPERATORS:
            right = node.child_by_field_name("right")
            if right is not None:
                self._merge_arg(right, element_id)  # the left side is the condition
        elif kind == "binary_expression" and self._operator(node) in _VALUE_OPERATORS:
            for side in (node.child_by_field_name("left"), node.child_by_field_name("right")):
                if side is not None:
                    self._merge_arg(side, element_id)
        elif kind == "ternary_expression":
            for field in ("consequence", "alternative"):
                branch = node.child_by_field_name(field)
                if branch is not None:
                    self._merge_arg(branch, element_id)
        elif kind == "array":
            for item in node.named_children:
                self._merge_arg(item, element_id)
        elif kind == "object":
            self._object_keys(node, element_id)
        elif self.merge_name(node) is not None:
            self.merge_call(node, element_id)
        else:
            self.unanalyzed(node)  # identifier, other call, member, spread ...

    def _object_keys(self, obj: Any, element_id: int | None) -> None:
        for entry in obj.named_children:
            if entry.type == "comment":
                continue
            key = entry.child_by_field_name("key") if entry.type == "pair" else None
            if key is not None and key.type in _STRINGS:
                if self.class_chars_tokens(key, element_id):
                    self.unanalyzed(key)
            elif key is not None and key.type == "property_identifier":
                self._token(self.src.text(key), self.src.start(key), element_id)
            else:
                self.unanalyzed(entry)  # spread, shorthand, method or computed key

    def _cva_config(self, obj: Any, element_id: int | None) -> None:
        for entry in obj.named_children:
            if entry.type == "comment":
                continue
            value = entry.child_by_field_name("value") if entry.type == "pair" else None
            if value is None:
                self.unanalyzed(entry)
            elif value.type == "object":
                self._cva_config(value, element_id)
            elif value.type == "array":
                for item in value.named_children:
                    if item.type == "object":
                        self._cva_config(item, element_id)
                    else:
                        self._merge_arg(item, element_id)
            else:
                self._merge_arg(value, element_id)

    def _operator(self, node: Any) -> str | None:
        operator = node.child_by_field_name("operator")
        return self.src.text(operator) if operator is not None else None
