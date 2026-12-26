"""The versioned facts schema of `verify` (Story 6.1, AD-10): what a Source adapter emits and a Check consumes.

A Source adapter is a pure function: the text of one file (and its project-relative path, written into every fact) in,
one `SourceFacts` out; it never reads the disk. A Check receives facts and returns Issues; it never reads a file.
Five fact kinds: `declaration`, `class_token`, `element`, `at_rule`, `custom_property`. Every fact carries `file`,
1-based `line` and `column`, and `snippet` (AD-12: the text the Issue fingerprint is computed on).

- `declaration` / `custom_property`: one CSS declaration (`custom_property` when the name starts with `--`); `property`
  (lower-case; a custom property as written: its name is case-sensitive, schema 6), `value` (serialized, trimmed), `important`, and `valueTokens` (the parsed value as a tree of
  `CssValueToken`, whitespace and comments left out) so a Check never parses CSS again. Since schema 5 (Story 7.2)
  `context`: the blocks around it, outermost first: each at-rule as `@<name> <prelude>` and the selector of its rule,
  whitespace runs as one space (`("@media (pointer: coarse)", ":root")`); empty in a JSX `style` object.
  Since schema 6 a nested rule has the selector it stands for (`css_nesting.py`), and in a CSS-in-JS template the first
  block is the template (`template <line>:<column>`).
- `at_rule`: `name` (lower-case), `prelude`, `supported` (the adapter understands it and emitted the facts of
  its block; an unsupported at-rule's block is not read), and since schema 4 (Story 6.6) `preludeTokens` (the parsed
  prelude, like `valueTokens`: a Check reads a media query's width conditions without parsing CSS).
- `element`: one start tag; `tag`, `attributes` (as written, in order, a valueless one has `None`), `elementId`, and since
  schema 8 `parentId` (the nearest element of the same file around it, absent at the top) and `content` (`button` and `a`
  only: `named`, `data`, `unknown` or `none`, `control_names.py`); since schema 9 `keyboard` (an element with a click
  handler that is no control: `reached`, `not-shown`, absent when the file shows no other way, `click_paths.py`). In HTML
  what a template mark writes is U+FFFC characters, a mark in the place of an attribute is a spread (`...`).
- `class_token`: one class of a `class`/`className` value, of a class-merge call (`cn()`, `cva()` ...) or, since
  Story 6.6, of a CSS `@apply`; `raw` (the
  class as written), `declarations` (the resolved CSS declarations, `None` when the class sets no color or length the
  resolver knows; since Story 6.7 HTML `class` too, and the scan resolves again under the repo's Tailwind themes),
  `variants` (since schema 3, Story
  6.4: `hover`, `md`, ... in order), `alpha` (0–1, only for a class with an opacity modifier) and `elementId` (the
  ordinal of the element holding it in the file, 1-based: every class of one element shares it; `None` for a class
  outside any JSX element, e.g. `cva()` in a `.ts` file or `@apply` in CSS); since schema 10 `choice`: what the class
  depends on, (condition or table index as written, branch or entry) pairs, empty for a class that is always there. A
  class of a constant is a fact of each element that uses it, at the place it is written.

A file-level `Diagnostic` is not a fact: `SourceFacts.diagnostics` carries it beside the facts. Kinds: `parse-error`
(CSS: an Issue of the CSS Check), and since schema version 2 (Story 6.3, AD-11) `recovered-parse-error` (JS/TS:
`tree-sitter` recovered from a syntax error; the facts of the rest of the file are kept and the file is only partly
checked, never an Issue) and `unanalyzed-expression` (one class or style expression the adapter cannot read
statically, since Story 6.5 a `role`/`tabIndex`/`type` expression an element Check cannot decide, and since Story
6.6 a CSS media query width condition or a Tailwind theme function the CSS adapter cannot read: the file is only
partly checked), and since schema version 3 (Story 6.4) `unresolved-class` (one
Tailwind class of a color or length utility whose value the resolver cannot give, `bg-primary`, `p-4`: the Check
needing it does not decide it, the file is only partly checked, `TAILWIND_CLASS_UNRESOLVED`).
"""
from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field

# Version of this schema; a change to a kind or a field is a new version and new golden files (AD-10).
# 2: Story 6.3 adds the diagnostic kinds `recovered-parse-error` and `unanalyzed-expression`.
# 3: Story 6.4 adds `class_token.variants`, `elementId` null outside a JSX element and the diagnostic `unresolved-class`.
# 4: Story 6.6 adds `at_rule.preludeTokens`.
# 5: Story 7.2 adds `declaration.context` / `custom_property.context`.
# 6: custom property names keep their case; CSS nesting is read, `context` holds the un-nested selector.
# 7: same fields; class facts of element factories, `.attrs()`, the DOM, variants configs and HTML class bindings; more
# at-rules are `supported` and give the facts of their block (`@counter-style`, `@page` margin boxes ...).
# 8: `element.parentId` (the element of the file around it) and `element.content` (what may name a button or link).
# 9: `element.keyboard`, `content` may be `data`; marks of a template language in HTML; at-rules of Tailwind v4 are read.
# 10: `class_token.choice`; classes of local constants, templates and class keys outside elements are read.
FACTS_SCHEMA_VERSION = 10

DECLARATION = "declaration"
CLASS_TOKEN = "class_token"
ELEMENT = "element"
AT_RULE = "at_rule"
CUSTOM_PROPERTY = "custom_property"
FACT_KINDS = (DECLARATION, CLASS_TOKEN, ELEMENT, AT_RULE, CUSTOM_PROPERTY)
# The one diagnostic kind of R1: text the adapter could not parse (tinycss2 `error` node).
PARSE_ERROR = "parse-error"
# Story 6.3 (AD-11): diagnostics that make a file only partly checked (file codes `PARSE_ERROR_RECOVERED`,
# `CLASS_EXPRESSION_UNANALYZED`); never an Issue.
RECOVERED_PARSE_ERROR = "recovered-parse-error"
UNANALYZED_EXPRESSION = "unanalyzed-expression"
# Story 6.4 (AD-11): a Tailwind class the resolver cannot give (file code `TAILWIND_CLASS_UNRESOLVED`); never an Issue.
UNRESOLVED_CLASS = "unresolved-class"
DIAGNOSTIC_KINDS = (PARSE_ERROR, RECOVERED_PARSE_ERROR, UNANALYZED_EXPRESSION, UNRESOLVED_CLASS)
# `elementId` of the first element of a file.
FIRST_ELEMENT_ID = 1


@dataclass(frozen=True)
class CssValueToken:
    """One tinycss2 component value: `type` as tinycss2 names it; `value` (hash, ident, string, url, number,
    percentage, dimension, literal, at-keyword), `unit` (dimension), `name` (function), `children` (function
    arguments or block content)."""

    type: str
    line: int
    column: int
    value: str | int | float | None = None
    unit: str | None = None
    name: str | None = None
    children: tuple[CssValueToken, ...] = ()


@dataclass(frozen=True)
class Fact:
    """Fields every fact carries."""

    kind: str
    file: str
    line: int
    column: int
    snippet: str

    def __post_init__(self) -> None:
        if self.kind not in FACT_KINDS:
            raise ValueError(f"unknown fact kind {self.kind!r}")


@dataclass(frozen=True)
class DeclarationFact(Fact):
    """`declaration` or `custom_property`."""

    property: str = ""
    value: str = ""
    important: bool = False
    value_tokens: tuple[CssValueToken, ...] = ()
    context: tuple[str, ...] = ()


@dataclass(frozen=True)
class AtRuleFact(Fact):
    name: str = ""
    prelude: str = ""
    supported: bool = True
    prelude_tokens: tuple[CssValueToken, ...] = ()


@dataclass(frozen=True)
class ElementFact(Fact):
    tag: str = ""
    attributes: tuple[tuple[str, str | None], ...] = ()
    element_id: int = FIRST_ELEMENT_ID
    parent_id: int | None = None
    content: str | None = None
    keyboard: str | None = None


@dataclass(frozen=True)
class ClassTokenFact(Fact):
    raw: str = ""
    declarations: tuple[tuple[str, str], ...] | None = None
    alpha: float | None = None
    element_id: int | None = FIRST_ELEMENT_ID
    variants: tuple[str, ...] = ()
    choice: tuple[tuple[str, str], ...] = ()

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.alpha is not None and not 0 <= self.alpha <= 1:
            raise ValueError(f"alpha {self.alpha} is not within 0-1")


@dataclass(frozen=True)
class Diagnostic:
    """A file-level finding of the adapter (not a fact): `kind` (`DIAGNOSTIC_KINDS`), position, `snippet`, `message`."""

    kind: str
    file: str
    line: int
    column: int
    snippet: str
    message: str


@dataclass(frozen=True)
class SourceFacts:
    """What one Source adapter run gives for one file: facts in source order, then file-level diagnostics."""

    file: str
    facts: tuple[Fact, ...] = ()
    diagnostics: tuple[Diagnostic, ...] = field(default_factory=tuple)

    def of_kinds(self, kinds: Iterable[str]) -> tuple[Fact, ...]:
        wanted = frozenset(kinds)
        return tuple(f for f in self.facts if f.kind in wanted)

    def diagnostics_of(self, kind: str) -> tuple[Diagnostic, ...]:
        return tuple(d for d in self.diagnostics if d.kind == kind)
