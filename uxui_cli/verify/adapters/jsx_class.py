"""Classes of the JSX/TSX Source adapter (Stories 6.3, 6.4; FR-22; AD-10, AD-11): `className` values and class-merge
calls -> `class_token` facts, each resolved by the Tailwind resolver (`tailwind.resolve_class`).

- `className`/`class`: the static parts of a string, template or `+` of strings (Story 6.3), a substitution standing alone
  in a template; a class-merge call is read as that call.
- Class-merge calls (`cn`, `cva`, `clsx`, `twMerge` and the names `adapterOptions.jsx.classMergeFunctions` adds,
  matched on the callee as written, `tw.merge` included): a string or a template without substitution, the string
  branches of `cond && '…'`, `a || '…'`, `c ? '…' : '…'`, the static keys of an object (`{ 'text-[11px]': big }`, the
  values are conditions), array items and nested class-merge calls are read; a variants config (`cva`, `tv`) is read
  by its values (`jsx_variants.py`); a name of the file by what it holds (`jsx_values.py`). Any other argument
  (`getVariant()`, `...rest`, a computed key) is one `unanalyzed-expression`; keywords and numbers are skipped. A call
  inside a JSX attribute shares that element's `elementId`; elsewhere (a `.ts` file) the facts have none.
- Each class whose value the resolver cannot give (`bg-primary`, `p-4`) also gets an `unresolved-class` diagnostic.
"""
from __future__ import annotations

from collections.abc import Collection
from typing import Any

from ..source_limits import check_code_depth
from .class_tokens import ClassSink
from .jsx_callee import dotted_name
from .jsx_css import PLACEHOLDER
from .jsx_operands import operands
from .jsx_parse import Position, SourceText, char_positions
from .jsx_values import LocalValues, ModuleClass
from .jsx_tables import WRAPPERS

_SKIPPED = frozenset({"true", "false", "null", "undefined", "number", "comment"})
_STRINGS = ("string", "template_string")
_CONDITION_OPERATORS = frozenset({"&&"})
_VALUE_OPERATORS = frozenset({"||", "??"})
# Constants followed one into the next (`const b = a`), calls and templates around them included.
MAX_CONSTANT_CHAIN = 40


class ClassReader(ClassSink):
    """The classes of `className` values and class-merge calls (base of the JSX reader)."""

    def __init__(self, src: SourceText, file: str, merge_functions: Collection[str], root: Any) -> None:
        super().__init__(src, file)
        self.values = LocalValues(root, src, merge_functions)
        self.merge_functions = frozenset(merge_functions)
        self._name_parts = max((name.count(".") + 1 for name in self.merge_functions), default=0)
        self.attribute_owner: dict[int, int] = {}  # start byte of a JSX attribute -> `elementId` of its element
        self._attributes: list[tuple[int, int | None]] = []  # (end byte, `elementId`) of those around the walk
        self._nested = 0  # class-merge calls, templates and `cva` config objects being read, one inside the other
        self.read_objects: set[int] = set()  # node ids of objects whose class keys were read with what holds them
        self.rereads = False  # the value of a class key is read: a class written elsewhere is no gap
        self.read_calls: set[int] = set()  # start bytes of class-merge calls read before the walk reaches them

    # --- tokens -----------------------------------------------------------------------------------------------

    def class_chars_tokens(self, node: Any, element_id: int | None) -> bool:
        """Class tokens of the static parts of a string/template/`+` expression; True when a part is dynamic."""
        chars: list[tuple[str, Position | None]] = []
        dynamic = self._class_chars(node, chars, element_id)
        word: list[tuple[str, Position | None]] = []
        for ch, at in [*chars, (" ", None)]:
            if not ch.isspace():
                word.append((ch, at))
                continue
            raw = "".join(c for c, _ in word)
            first = word[0][1] if word else None
            if raw and PLACEHOLDER not in raw and first is not None:
                self.token(raw, first, element_id)
            word = []
        return dynamic

    def class_prop_tokens(self, node: Any, element_id: int | None) -> bool:
        """Static class tokens of a `className`/`class` prop (strings, templates, `+`, `?:`, `&&`, `||`, `??`,
        and `[...].filter(Boolean).join(' ')` / `[...].join(' ')`); True when any branch/part is dynamic."""
        dynamic = False
        for part in self.parts(node, self._class_parts):
            if part.type in _SKIPPED:
                continue
            if part.type in _STRINGS or (part.type == "binary_expression" and self._operator(part) == "+"):
                dynamic = self.class_chars_tokens(part, element_id) or dynamic
            elif self.merge_value(part):
                self._inner_call(part, element_id)
            else:
                dynamic = not (self.local_value(part, element_id, False) or (
                    self.rereads and self.written_elsewhere(part))) or dynamic
        return dynamic

    def written_elsewhere(self, node: Any) -> bool:
        """A class that is only read again (`jsx_class_keys.py`)."""
        return False

    def _inner_call(self, node: Any, element_id: int | None) -> None:
        """A class-merge call met inside a value before the walk reaches it; `cva(…)(…)`: its config."""
        call = node if self.merge_name(node) is not None else node.child_by_field_name("function")
        read = self._read
        known = read.known if read is not None else True
        if read is None:
            self.read_calls.add(call.start_byte)
        self.merge_call(call, element_id)
        if read is not None:
            read.known = known  # what is not static in a call is said at the call

    def local_value(self, node: Any, element_id: int | None, argument: bool) -> bool:
        """Reads the classes a name of this file stands for (`jsx_values.py`), as an `argument` of a class-merge call or as
        a class value; False when not all of them are known."""
        held = None if self.gave_enough else self.values.held(node)
        if isinstance(held, ModuleClass):
            self.module_class(node, held)
            return True
        if held is None or self._nested >= MAX_CONSTANT_CHAIN:
            return False
        self._nested += 1
        try:
            read = self._argument_value if argument else self._plain_value
            known = [one.node is not None and not self.gave_enough and self.give(
                self.reading(one.node, argument, read), one.choice, node, element_id) for one in held]
            return all(known)
        finally:
            self._nested -= 1

    def _plain_value(self, node: Any) -> bool:
        return self.class_prop_tokens(node, None)

    def _argument_value(self, node: Any) -> bool:
        self._merge_arg(node, None)
        return False  # `unanalyzed` says it

    def _value_parts(self, node: Any) -> list[Any] | None:
        """The values a node can take: both branches of `?:`, both sides of `||`/`??`, the right side of `&&` (the
        left one is the condition), the content of parentheses; None for any other node."""
        kind = node.type
        if kind in WRAPPERS:
            return [c for c in node.named_children if c.type != "comment"][:1] or None
        if kind == "ternary_expression":
            return [node.child_by_field_name("consequence"), node.child_by_field_name("alternative")]
        operator = self._operator(node) if kind == "binary_expression" else None
        if operator in _CONDITION_OPERATORS:
            return [node.child_by_field_name("right")]
        if operator in _VALUE_OPERATORS:
            return [node.child_by_field_name("left"), node.child_by_field_name("right")]
        return None

    def _class_parts(self, node: Any) -> list[Any] | None:
        parts = self._value_parts(node)
        array = self._array_join_source(node) if parts is None else None
        return list(array.named_children) if array is not None else parts

    def _merge_parts(self, node: Any) -> list[Any] | None:
        return list(node.named_children) if node.type == "array" else self._value_parts(node)

    def _sum_parts(self, node: Any) -> list[Any] | None:
        if node.type == "parenthesized_expression" and node.named_child_count == 1:
            return [node.named_children[0]]
        if node.type == "binary_expression" and self._operator(node) == "+":
            return [node.child_by_field_name("left"), node.child_by_field_name("right")]
        return None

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
        tfn, targs = (target.child_by_field_name(f) for f in ("function", "arguments"))
        if target.type == "call_expression" and tfn is not None and tfn.type == "member_expression" and targs is not None:
            tprop, obj = tfn.child_by_field_name("property"), tfn.child_by_field_name("object")
            tlist = [self.src.text(a).strip() for a in targs.named_children if a.type != "comment"]
            if tprop is not None and self.src.text(tprop) == "filter" and tlist == ["Boolean"]:
                return obj if obj is not None and obj.type == "array" else None
        return None

    def _class_chars(self, node: Any, out: list[tuple[str, Position | None]], element_id: int | None) -> bool:
        """Append the characters of a class expression (a dynamic part as one `PLACEHOLDER`); True when dynamic."""
        dynamic = False
        for part in operands(node, self._sum_parts):
            if part.type in _STRINGS:
                text, at = self._class_template(part, element_id) if part.type == "template_string" else (
                    self.src.inner(part))
                out.extend(zip(text, char_positions(text, at)))
                dynamic = dynamic or PLACEHOLDER in text
            else:
                out.append((PLACEHOLDER, None))
                dynamic = True
        return dynamic

    def _class_template(self, node: Any, element_id: int | None) -> tuple[str, Position]:
        """`template_text` of a class template: a substitution that stands alone between spaces is read as a class value."""
        first, last = node.start_byte + 1, node.end_byte - 1
        self._nested += 1
        check_code_depth(self._nested)
        read = set()
        for sub in node.named_children:
            inner = [c for c in sub.named_children if c.type != "comment"] if sub.type == "template_substitution" else []
            before = self.src.bytes[max(first, sub.start_byte - 1):sub.start_byte]
            after = self.src.bytes[sub.end_byte:min(last, sub.end_byte + 1)]
            if len(inner) == 1 and not before.strip() and not after.strip() and not self.class_prop_tokens(inner[0],
                                                                                                          element_id):
                read.add(sub.id)
        self._nested -= 1
        return self.template_text(node, read)

    def template_text(self, node: Any, read: Collection[int] = ()) -> tuple[str, Position]:
        """Inner text of a template with each substitution's code points replaced by `PLACEHOLDER` (newlines kept), by
        spaces for those in `read` (their node ids)."""
        data = bytearray(self.src.bytes[node.start_byte + 1:node.end_byte - 1])
        # Last first: a placeholder takes more bytes than most characters it replaces, so earlier offsets stay valid.
        for sub in reversed(node.named_children):
            if sub.type == "template_substitution":
                start, end = sub.start_byte - node.start_byte - 1, sub.end_byte - node.start_byte - 1
                piece = data[start:end].decode("utf-8", "replace")
                data[start:end] = "".join(c if c == "\n" else " " if sub.id in read else PLACEHOLDER for c in piece).encode("utf-8")
        return data.decode("utf-8", "replace"), self.src.inner(node)[1]

    # --- class-merge calls ------------------------------------------------------------------------------------

    def merge_name(self, node: Any) -> str | None:
        """The class-merge function a call node calls, None when it is not one."""
        if node is None or node.type != "call_expression":
            return None
        name = dotted_name(node.child_by_field_name("function"), self.src, self._name_parts)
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

    def enter_attribute(self, attr: Any) -> None:
        """The walk reached a JSX attribute: what it visits up to the attribute's end is inside it."""
        self._attributes.append((attr.end_byte, self.attribute_owner.get(attr.start_byte)))

    def element_of(self, node: Any) -> int | None:
        """`elementId` of the JSX element whose attribute holds `node`, the node the walk is at; None outside any."""
        while self._attributes and self._attributes[-1][0] <= node.start_byte:
            self._attributes.pop()
        return self._attributes[-1][1] if self._attributes else None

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
        self._nested += 1
        check_code_depth(self._nested)
        args = [a for a in arguments.named_children if a.type != "comment"]
        for index, arg in enumerate(args):
            self.merge_arg(name, index, arg, element_id)
        self._nested -= 1

    def merge_arg(self, name: str, index: int, node: Any, element_id: int | None) -> None:
        """Class tokens of argument `index` of a call of `name` (a variants config: `VariantReader`)."""
        self._merge_arg(node, element_id)

    def _merge_arg(self, node: Any, element_id: int | None) -> None:
        for part in self.parts(node, self._merge_parts):
            if part.type in _SKIPPED:
                continue
            if part.type in _STRINGS or (part.type == "binary_expression" and self._operator(part) == "+"):
                if self.class_chars_tokens(part, element_id):
                    self.unanalyzed(part)
            elif part.type == "object":
                self._object_keys(part, element_id)
            elif self.merge_name(part) is not None:
                (self.merge_call if self._read is None else self._inner_call)(part, element_id)
            elif not self.local_value(part.named_children[0] if part.type == "spread_element" and part.named_children
                                      else part, element_id, True):
                self.unanalyzed(part)  # identifier, other call, member, spread ...

    def _object_keys(self, obj: Any, element_id: int | None) -> None:
        for entry in obj.named_children:
            if entry.type == "comment":
                continue
            key = entry.child_by_field_name("key") if entry.type == "pair" else None
            if key is not None and key.type in _STRINGS:
                if self.class_chars_tokens(key, element_id):
                    self.unanalyzed(key)
            elif key is not None and key.type == "property_identifier":
                self.token(self.src.text(key), self.src.start(key), element_id)
            else:
                self.unanalyzed(entry)  # spread, shorthand, method or computed key

    def _operator(self, node: Any) -> str | None:
        operator = node.child_by_field_name("operator")
        return self.src.text(operator) if operator is not None else None
