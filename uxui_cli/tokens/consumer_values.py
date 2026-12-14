"""Consumer token values per App scope, theme and density (Story 7.2; FR-51; AD-14).

Pure: the input is the `custom_property` facts of the `tokenSources` files (`TokenSourceFacts`, the engine parses the
files) and the Token bridge; nothing here reads a file of the Consumer repo. For one App scope:
- files: a `tokenSources` file of the App scope wins over a file of no App scope; a file of another App scope is left
  out unless `scopes[i].tokenSources` of the App scope names it (Story 7.2 follow-up: a shared package that is its own
  App scope), and then it sits in the layer of files of no App scope; within one layer, the file of a later entry of
  `TokenBridge.sources_of` (root entries, then the App scope's own) wins (then the later path), and within one file the
  later declaration.
- slot of a declaration: its condition at-rules (`@media`, `@supports`, `@container`; `@layer` and other groupings do
  not count) and its selector (each part of a selector list; a declaration block at-rule such as `@theme` stands for
  `:root`). Theme `t` with selector `S` and density `d` (an at-rule such as `@media (pointer: coarse)` or a selector)
  read `:root`, then `S`, then `d`, in cascade order; a theme or density that redefines nothing reads `:root`. With no
  `themes` there is one theme, `default` (`:root`); density `default` reads no density slot.
- `var(--a, fallback)` chains resolve at the one element the slots describe; a cycle or a token defined nowhere (with
  no fallback) is unresolved with a reason, never guessed. Bare HSL channels are given wrapped in `hsl()`. Each
  token is computed once per lookup (memo of every result that does not depend on the lookup path: values, undefined
  tokens, over-long or unbalanced values); a chain deeper than `MAX_VAR_DEPTH`, a value longer than
  `MAX_RESOLVED_LENGTH` or a lookup past `MAX_RESOLVE_STEPS` steps is unresolved with a reason (a repo's CSS cannot
  make a run explode, and never `PASS`es).
- undeclared selectors: every slot of the App scope's files, other than `:root` and the declared theme and density
  selectors, that redefines a token of the effective mapping (the contrast Check reports them).
- type check: a mapping whose token resolves to a `color` or a `dimension` (`color_value.value_kind`) under a role of
  another `$type` is an entry of `TOKEN_BRIDGE_INVALID`; an unresolved token or a value of no kind concludes nothing.
"""
from __future__ import annotations

import builtins
import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Protocol

from ..config import glob_matches
from .bridge import TokenBridge
from .color_value import Rgba, is_bare_hsl, parse_color, value_kind

DEFAULT_THEME, DEFAULT_DENSITY, ROOT_SELECTOR = "default", "default", ":root"
CONDITION_AT_RULES = ("@media", "@supports", "@container")
_VAR = re.compile(r"var\(", re.IGNORECASE)
_SPACES = re.compile(r"\s+")
# Nesting of `var()` references and fallbacks one lookup follows; far beyond hand-written token chains (a few levels),
# low enough that the recursion stays well under the interpreter's limit.
MAX_VAR_DEPTH = 32
# Longest substituted value kept (64 KiB): a real token value is a few dozen characters; `--a: var(--b) var(--b)` fan-out
# doubles per level, so the cap stops it before memory or time grow.
MAX_RESOLVED_LENGTH = 64 * 1024
# Resolve + substitute steps of one lookup: path-dependent failures (cycles, depth) are not memoized, so fallbacks
# over them could still branch exponentially; real token sheets need a few hundred steps at most.
MAX_RESOLVE_STEPS = 10_000


class CustomPropertyFact(Protocol):
    """What the resolver reads of a `custom_property` fact of `verify` (AD-10); `builtins.property`: a field is named
    `property`."""

    @builtins.property
    def property(self) -> str: ...
    @builtins.property
    def value(self) -> str: ...
    @builtins.property
    def file(self) -> str: ...
    @builtins.property
    def line(self) -> int: ...
    @builtins.property
    def column(self) -> int: ...
    @builtins.property
    def context(self) -> tuple[str, ...]: ...


@dataclass(frozen=True)
class TokenSourceFacts:
    """The `custom_property` facts of one `tokenSources` file; `app_scope`: the App scope owning it, None for none."""

    file: str
    app_scope: str | None
    facts: tuple[CustomPropertyFact, ...]


@dataclass(frozen=True)
class ResolvedToken:
    """One token under one theme and density: `text` None means unresolved (`reason` says why)."""

    name: str
    text: str | None
    reason: str | None = None
    file: str = ""
    line: int = 0
    column: int = 0

    @property
    def color(self) -> Rgba | None:
        return parse_color(self.text) if self.text is not None else None

    @property
    def kind(self) -> str | None:
        return value_kind(self.text) if self.text is not None else None


@dataclass(frozen=True)
class UndeclaredSelector:
    selector: str
    tokens: tuple[str, ...]


def _selectors(selector: str) -> tuple[str, ...]:
    parts, depth, start = [], 0, 0
    for i, ch in enumerate(selector):
        if ch in "([":
            depth += 1
        elif ch in ")]":
            depth -= 1
        elif ch == "," and depth == 0:
            parts.append(selector[start:i])
            start = i + 1
    parts.append(selector[start:])
    return tuple(_SPACES.sub(" ", p).strip() for p in parts)


def _slots(context: Sequence[str]) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """(condition at-rules, selector parts) of a declaration; no selector part means `:root`."""
    conditions = tuple(c for c in context if c.lower().startswith(CONDITION_AT_RULES))
    last = context[-1] if context else ""
    return conditions, (_selectors(last) if last and not last.startswith("@") else (ROOT_SELECTOR,))


def _ordered(bridge: TokenBridge, sources: Iterable[TokenSourceFacts], app_scope: str) -> list[CustomPropertyFact]:
    entries = bridge.sources_of(app_scope)

    def entry(source: TokenSourceFacts) -> int:
        return next((i for i, p in enumerate(entries) if glob_matches(source.file, p)), -1)

    def read(source: TokenSourceFacts) -> bool:  # named for this App scope, and not another App scope's file unless
        return entry(source) >= 0 and (source.app_scope in (None, app_scope)  # its own scope entry names it
                                       or bridge.scope_reads(app_scope, source.file))
    kept = [s for s in sources if read(s)]
    kept.sort(key=lambda s: (s.app_scope == app_scope, entry(s), s.file))
    return [f for s in kept for f in s.facts]


@dataclass(frozen=True)
class ScopeTokens:
    """The resolved tokens of one App scope (module text)."""

    app_scope: str
    themes: Mapping[str, str]
    density: Mapping[str, str]
    facts: tuple[CustomPropertyFact, ...]
    undeclared: tuple[UndeclaredSelector, ...]

    def _table(self, theme: str, density: str) -> dict[str, CustomPropertyFact]:
        selectors = {ROOT_SELECTOR, self.themes.get(theme, ROOT_SELECTOR)}
        spec = self.density.get(density)
        conditions = {spec} if spec and spec.startswith("@") else set()
        if spec and not spec.startswith("@"):
            selectors.add(spec)
        table: dict[str, CustomPropertyFact] = {}
        for fact in self.facts:
            conds, parts = _slots(fact.context)
            if set(conds) <= conditions and selectors.intersection(parts):
                table[fact.property] = fact
        return table

    def value(self, name: str, theme: str = DEFAULT_THEME, density: str = DEFAULT_DENSITY) -> ResolvedToken:
        return _Resolver(self._table(theme, density)).resolve(name, ())


def _var_end(text: str, start: int) -> int:
    depth = 0
    for i in range(start, len(text)):
        depth += 1 if text[i] == "(" else (-1 if text[i] == ")" else 0)
        if depth == 0:
            return i
    return -1


def _split_fallback(args: str) -> tuple[str, str | None]:
    depth = 0
    for i, ch in enumerate(args):
        depth += 1 if ch == "(" else (-1 if ch == ")" else 0)
        if ch == "," and depth == 0:
            return args[:i].strip(), args[i + 1:].strip()
    return args.strip(), None


@dataclass(frozen=True)
class _Outcome:
    """A substitution: `text` None means unresolved (`reason`); `on_path`: the failure depends on the lookup path
    (cycle, depth, step budget), so it is not memoized."""

    text: str | None
    reason: str = ""
    on_path: bool = False


class _Resolver:
    """`var()` substitution over one slot table with a memo and a step budget (module text)."""

    def __init__(self, table: Mapping[str, CustomPropertyFact]) -> None:
        self.table = table
        self.memo: dict[str, tuple[ResolvedToken, bool]] = {}
        self.steps = 0

    def _spent(self) -> _Outcome | None:
        self.steps += 1
        if self.steps > MAX_RESOLVE_STEPS:
            return _Outcome(None, f"var() resolution took more than {MAX_RESOLVE_STEPS} steps", True)
        return None

    def substitute(self, text: str, stack: tuple[str, ...], depth: int) -> _Outcome:
        """`text` with every `var()` replaced."""
        spent = self._spent()
        if spent:
            return spent
        if depth > MAX_VAR_DEPTH:
            return _Outcome(None, f"var() nesting deeper than {MAX_VAR_DEPTH}", True)
        out, pos, size = [], 0, 0
        for m in _VAR.finditer(text):
            if m.start() < pos:
                continue
            end = _var_end(text, m.end() - 1)
            if end < 0:
                return _Outcome(None, f"unbalanced var() in {text}")
            name, fallback = _split_fallback(text[m.end():end])
            done, on_path = self.lookup(name, stack, depth + 1)
            if done.text is None and fallback is not None and name not in stack:
                sub = self.substitute(fallback, stack, depth + 1)
                if sub.text is None:
                    return sub
                done, on_path = ResolvedToken(name, sub.text), False
            if done.text is None:
                return _Outcome(None, done.reason or "", on_path)
            out.append(text[pos:m.start()] + done.text)
            size += len(out[-1])
            if size > MAX_RESOLVED_LENGTH:
                return _Outcome(None, f"value longer than {MAX_RESOLVED_LENGTH} characters after var() substitution")
            pos = end + 1
        return _Outcome("".join(out) + text[pos:])

    def lookup(self, name: str, stack: tuple[str, ...], depth: int = 0) -> tuple[ResolvedToken, bool]:
        """(token, whether an unresolved result depends on the lookup path)."""
        if name in self.memo:
            return self.memo[name]
        if name in stack:
            cycle = " -> ".join((*stack[stack.index(name):], name))
            return ResolvedToken(name, None, "var() cycle: " + cycle), True
        spent = self._spent()
        if spent:
            return ResolvedToken(name, None, spent.reason), True
        fact = self.table.get(name)
        if fact is None:
            result = ResolvedToken(name, None, f"{name} is not defined"), False
        else:
            sub = self.substitute(fact.value, (*stack, name), depth)
            text = sub.text
            if text is not None and is_bare_hsl(text):
                text = f"hsl({_SPACES.sub(' ', text).strip()})"
            result = ResolvedToken(name, text, sub.reason or None, fact.file, fact.line, fact.column), sub.on_path
        if not result[1]:
            self.memo[name] = result
        return result

    def resolve(self, name: str, stack: tuple[str, ...]) -> ResolvedToken:
        return self.lookup(name, stack)[0]


def _undeclared(bridge: TokenBridge, facts: Iterable[CustomPropertyFact], mapped: Iterable[str]
                ) -> tuple[UndeclaredSelector, ...]:
    known_selectors = {ROOT_SELECTOR, *bridge.themes.values(), *(d for d in bridge.density.values()
                                                                if not d.startswith("@"))}
    known_conditions = {d for d in bridge.density.values() if d.startswith("@")}
    names = set(mapped)
    found: dict[str, set[str]] = {}
    for fact in facts:
        if fact.property not in names:
            continue
        conds, parts = _slots(fact.context)
        for part in parts:
            if part not in known_selectors or not set(conds) <= known_conditions:
                found.setdefault(" ".join((*conds, part)), set()).add(fact.property)
    return tuple(UndeclaredSelector(s, tuple(sorted(found[s]))) for s in sorted(found))


def resolve_scope_tokens(bridge: TokenBridge, sources: Iterable[TokenSourceFacts], app_scope: str) -> ScopeTokens:
    """The tokens of `app_scope` (module text); themes default to `{"default": ":root"}`."""
    facts = _ordered(bridge, sources, app_scope)
    themes = dict(bridge.themes) or {DEFAULT_THEME: ROOT_SELECTOR}
    return ScopeTokens(app_scope, themes, {DEFAULT_DENSITY: "", **bridge.density}, tuple(facts),
                       _undeclared(bridge, facts, bridge.effective(app_scope)))
