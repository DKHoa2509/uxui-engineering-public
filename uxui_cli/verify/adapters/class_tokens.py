"""Where the class reader of one JS/TS file writes what it reads (plan alpha.13, 2a). Pure.

A class read from a constant belongs to the element that uses the constant: the constant is read once (`reading`), and
its `Token`s are given again to each element (`give`). Read once also when it could not be read: a name used twice in
every link of a chain would double the work per link. A value met again while it is being read is not known.

`choice` of a token: what it depends on, as (condition or index, branch or entry): two classes of different entries of one
table are never on the element together (`class_worlds.py`).
"""
from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator, Sequence
from dataclasses import dataclass, field
from typing import Any

from ..facts import CLASS_TOKEN, UNANALYZED_EXPRESSION, UNRESOLVED_CLASS, ClassTokenFact, Diagnostic, Fact
from ..snippet import snippet_text
from .jsx_operands import operands
from .jsx_parse import Position, SourceText
from .jsx_values import Choice, ModuleClass, choice_text
from .tailwind import UNRESOLVED_MESSAGE, resolve_class

# Longest snippet of a diagnostic (an error node or an expression can span the whole file).
DIAGNOSTIC_SNIPPET_MAX = 120
UNANALYZED_MESSAGE = "Class or style expression not analyzable statically (partly checked)"
MODULE_CLASS_MESSAGE = "Class of the CSS module {}, not among the files of this project (partly checked)"
# Tokens the uses of all constants of one file may add; past it a use is an unanalyzed expression again.
MAX_GIVEN_TOKENS = 100_000
# Choices inside one another a token keeps; those further in are left out.
MAX_CHOICE_DEPTH = 6
_TERNARY = "ternary_expression"
TERNARY_CHOICE = "? "  # begins the condition of `?:` in a choice; without it: the index of a table


@dataclass(frozen=True)
class Token:
    raw: str
    at: Position
    declarations: tuple[tuple[str, str], ...] | None
    alpha: float | None
    variants: tuple[str, ...]
    unresolved: bool
    choice: tuple[Choice, ...] = ()


@dataclass
class Read:
    """What one value holds: `known` False when a part of it could not be read."""

    tokens: dict[tuple[Position, str], Token] = field(default_factory=dict)
    modules: dict[str, None] = field(default_factory=dict)
    known: bool = True


def _joined(first: tuple[Choice, ...], then: Iterable[Choice]) -> tuple[Choice, ...]:
    out = list(first)
    for choice in then:
        if len(out) < MAX_CHOICE_DEPTH and all(c[0] != choice[0] for c in out):
            out.append(choice)
    return tuple(out)


def _common(a: tuple[Choice, ...], b: tuple[Choice, ...]) -> tuple[Choice, ...]:
    return tuple(c for c in a if c in b)


class ClassSink:
    """Facts and diagnostics of one file, in the order the tree is walked (base of the class readers)."""

    def __init__(self, src: SourceText, file: str) -> None:
        self.src, self.file = src, file
        self.facts: list[Fact] = []
        self.diagnostics: list[Diagnostic] = []
        self._read: Read | None = None  # the constant being read; None: an element or a call
        self._reads: dict[tuple[int, bool], Read | None] = {}  # value node id, read as an argument; None: being read
        self._choice: tuple[Choice, ...] = ()
        self._choices: dict[int, tuple[Choice, ...]] = {}  # node id -> the branches it stands in
        self._given = 0
        self._told: set[tuple[int, int, str]] = set()  # unresolved classes already named

    def note(self, kind: str, node: Any, message: str) -> None:
        at = self.src.start(node)
        text = self.src.text(node) or node.type
        self.diagnostics.append(Diagnostic(kind, self.file, at.line, at.column,
                                           snippet_text(text[:DIAGNOSTIC_SNIPPET_MAX]), message))

    def unanalyzed(self, node: Any) -> None:
        if self._read is not None:
            self._read.known = False  # said where the constant is used
        else:
            self.note(UNANALYZED_EXPRESSION, node, UNANALYZED_MESSAGE)

    def module_class(self, node: Any, module: ModuleClass) -> None:
        if self._read is not None:
            self._read.modules[module.spec] = None
        else:
            self.note(UNANALYZED_EXPRESSION, node, MODULE_CLASS_MESSAGE.format(module.spec))

    def token(self, raw: str, at: Position, element_id: int | None) -> None:
        r = resolve_class(raw)
        self._write(Token(raw, at, r.declarations, r.alpha, r.variants, r.unresolved, self._choice), element_id)

    def _write(self, token: Token, element_id: int | None) -> None:
        if self._read is not None:
            key = (token.at, token.raw)
            seen = self._read.tokens.get(key)
            if seen is not None:
                token = Token(**{**vars(token), "choice": _common(seen.choice, token.choice)})
            self._read.tokens[key] = token
            return
        at = token.at
        self.facts.append(ClassTokenFact(CLASS_TOKEN, self.file, at.line, at.column, token.raw, token.raw,
                                         token.declarations, token.alpha, element_id, token.variants, token.choice))
        if token.unresolved and (at.line, at.column, token.raw) not in self._told:
            self._told.add((at.line, at.column, token.raw))
            self.diagnostics.append(Diagnostic(UNRESOLVED_CLASS, self.file, at.line, at.column, token.raw,
                                               UNRESOLVED_MESSAGE))

    # --- constants ----------------------------------------------------------------------------------------------

    def reading(self, node: Any, argument: bool, read: Callable[[Any], bool]) -> Read:
        """What `node` holds; `read` reads it (True: a part is dynamic) and is called once per value."""
        key = (node.id, argument)
        if key in self._reads:
            return self._reads[key] or Read(known=False)
        self._reads[key] = None
        outer, choice = self._read, self._choice
        self._read, self._choice = Read(), ()
        found = self._read
        try:
            dynamic = read(node)
        finally:
            self._read, self._choice = outer, choice
        found.known = found.known and not dynamic
        self._reads[key] = found
        return found

    @property
    def gave_enough(self) -> bool:
        return self._given > MAX_GIVEN_TOKENS

    def give(self, read: Read, choice: Choice | None, use: Any, element_id: int | None) -> bool:
        """The classes of a constant, as classes of the element that uses it; False when not all of them are known."""
        self._given += 1 + len(read.tokens) + len(read.modules)
        if self.gave_enough:
            return False
        around = _joined(self._choice, (choice,) if choice is not None else ())
        for token in read.tokens.values():
            self._write(Token(**{**vars(token), "choice": _joined(around, token.choice)}), element_id)
        for spec in read.modules:
            self.module_class(use, ModuleClass(spec))
        return read.known

    # --- choices ------------------------------------------------------------------------------------------------

    def parts(self, node: Any, opened: Callable[[Any], Sequence[Any] | None]) -> Iterator[Any]:
        """`operands`, with the branch of `?:` each one stands in as the choice of the classes read from it."""
        def tagged(at: Any) -> Sequence[Any] | None:
            inner = opened(at)
            own = self._choices.get(at.id, ())
            if inner is None or not (own or at.type == _TERNARY):
                return inner
            condition = TERNARY_CHOICE + choice_text(at.child_by_field_name("condition"), self.src) if (
                at.type == _TERNARY) else ""
            for index, child in enumerate(inner):
                if child is not None:
                    self._choices[child.id] = _joined(own, ((condition, str(index)),)) if at.type == _TERNARY else own
            return inner

        around = self._choice
        try:
            for part in operands(node, tagged):
                self._choice = _joined(around, self._choices.get(part.id, ()))
                yield part
        finally:
            self._choice = around
