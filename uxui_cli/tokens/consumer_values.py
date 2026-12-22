"""Consumer token values per App scope, theme and density (Story 7.2; FR-51; AD-14).

Pure: the input is the `custom_property` facts of the `tokenSources` files (`TokenSourceFacts`, the engine parses the
files) and the Token bridge; nothing here reads a file of the Consumer repo. For one App scope:
- files: a `tokenSources` file of the App scope wins over a file of no App scope; a file of another App scope is left
  out unless `scopes[i].tokenSources` of the App scope names it (Story 7.2 follow-up: a shared package that is its own
  App scope), and then it sits in the layer of files of no App scope; within one layer, the file of a later entry of
  `TokenBridge.sources_of` (root entries, then the App scope's own) wins (then the later path), and within one file the
  later declaration.
- slot of a declaration: its condition at-rules (`@media`, `@supports`, `@container`; `@layer` orders declarations
  instead, `cascade.winner`; `@starting-style` gives no value) and its selector, compared in one form (`cascade`; each
  part of a selector list; a declaration block at-rule such as `@theme` stands for `:root`). Theme `t` with selector `S` and density `d` (an at-rule such as `@media (pointer: coarse)` or a selector)
  read `:root`, `S` and `d`, the winner by `!important`, `@layer`, then source order (`cascade.winner`);
  a theme or density that redefines nothing reads `:root`. With no `themes` there is one theme, `default` (`:root`); density `default` reads no density slot.
- `var(--a, fallback)` chains resolve at the one element the slots describe; a cycle or a token defined nowhere (with
  no fallback) is unresolved with a reason, never guessed. A token whose own value is bare HSL channels is given wrapped
  in `hsl()`; inside another token's `hsl(var(--x))` they are substituted as written. Each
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

import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, replace

from ..config import glob_matches
from .bridge import TokenBridge
from .cascade import (ROOT_SELECTOR, CustomPropertyFact, canonical_selector, is_starting_style, slots,
                      winner)
from .color_value import Rgba, is_bare_hsl, parse_color, value_kind

DEFAULT_THEME, DEFAULT_DENSITY = "default", "default"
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


@dataclass(frozen=True)
class UnreadPart:
    """Where a token source holds something its facts do not show (Audit 2026-12-22 item 22)."""

    file: str
    line: int
    column: int


@dataclass(frozen=True)
class TokenSourceFacts:
    """The `custom_property` facts of one `tokenSources` file; `app_scope`: the App scope owning it, None for none;
    `refused`: why the file could not be read (its facts are not known); `unread`: the parts of it that were not."""

    file: str
    app_scope: str | None
    facts: tuple[CustomPropertyFact, ...]
    refused: str | None = None
    unread: tuple[UnreadPart, ...] = ()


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


def _ordered(bridge: TokenBridge, sources: Iterable[TokenSourceFacts], app_scope: str) -> list[TokenSourceFacts]:
    """The files `app_scope` reads, the winning one last."""
    entries = bridge.sources_of(app_scope)

    def entry(source: TokenSourceFacts) -> int:
        return next((i for i, p in enumerate(entries) if glob_matches(source.file, p)), -1)

    def read(source: TokenSourceFacts) -> bool:  # named for this App scope, and not another App scope's file unless
        return entry(source) >= 0 and (source.app_scope in (None, app_scope)  # its own scope entry names it
                                       or bridge.scope_reads(app_scope, source.file))
    kept = [s for s in sources if read(s)]
    kept.sort(key=lambda s: (s.app_scope == app_scope, entry(s), s.file))
    return kept


@dataclass(frozen=True)
class ScopeTokens:
    """The resolved tokens of one App scope (module text); `refused`: why a file it reads could not be read, so that no
    token is resolved from the files left; `unread`: the parts of those files not read (a value may be missing)."""

    app_scope: str
    themes: Mapping[str, str]
    density: Mapping[str, str]
    facts: tuple[CustomPropertyFact, ...]
    undeclared: tuple[UndeclaredSelector, ...]
    refused: str | None = None
    unread: tuple[UnreadPart, ...] = ()

    def _table(self, theme: str, density: str) -> tuple[dict[str, CustomPropertyFact], dict[str, str]]:
        """(token -> its declaration, token -> why its declaration is not known) of one slot."""
        selectors = {ROOT_SELECTOR, canonical_selector(self.themes.get(theme, ROOT_SELECTOR))}
        spec = canonical_selector(self.density.get(density, ""))
        conditions = {spec} if spec.startswith("@") else set()
        if spec and not spec.startswith("@"):
            selectors.add(spec)
        applying: dict[str, list[CustomPropertyFact]] = {}
        for fact in self.facts:
            conds, parts = slots(fact.context)
            if (not is_starting_style(fact) and {canonical_selector(c) for c in conds} <= conditions
                    and any(canonical_selector(p) in selectors for p in parts)):
                applying.setdefault(fact.property, []).append(fact)
        won = {name: winner(facts) for name, facts in applying.items()}
        return ({name: fact for name, (fact, _) in won.items()},
                {name: reason for name, (_, reason) in won.items() if reason is not None})

    def value(self, name: str, theme: str = DEFAULT_THEME, density: str = DEFAULT_DENSITY) -> ResolvedToken:
        if self.refused is not None:
            return ResolvedToken(name, None, self.refused)
        return _Resolver(*self._table(theme, density)).resolve(name, ())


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
    (cycle, depth, step budget), so it is not memoized; `undecided`: a token it needs is defined, but which declaration
    wins is not known, so a fallback does not stand in for it."""

    text: str | None
    reason: str = ""
    on_path: bool = False
    undecided: bool = False


class _Resolver:
    """`var()` substitution over one slot table with a memo and a step budget (module text)."""

    def __init__(self, table: Mapping[str, CustomPropertyFact], unknown: Mapping[str, str]) -> None:
        self.table, self.unknown = table, unknown
        self.undecided: set[str] = set()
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
            if name in self.undecided:
                return _Outcome(None, done.reason or "", on_path, True)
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
        elif name in self.unknown:
            self.undecided.add(name)
            result = ResolvedToken(name, None, self.unknown[name], fact.file, fact.line, fact.column), False
        else:
            sub = self.substitute(fact.value, (*stack, name), depth)
            text = sub.text
            if sub.undecided:
                self.undecided.add(name)
            result = ResolvedToken(name, text, sub.reason or None, fact.file, fact.line, fact.column), sub.on_path
        if not result[1]:
            self.memo[name] = result
        return result

    def resolve(self, name: str, stack: tuple[str, ...]) -> ResolvedToken:
        """The token's own value: bare HSL channels are wrapped only here, so `hsl(var(--x))` gets them as written."""
        token = self.lookup(name, stack)[0]
        if token.text is None or not is_bare_hsl(token.text):
            return token
        return replace(token, text=f"hsl({_SPACES.sub(' ', token.text).strip()})")


def _undeclared(bridge: TokenBridge, facts: Iterable[CustomPropertyFact], mapped: Iterable[str]
                ) -> tuple[UndeclaredSelector, ...]:
    density = [canonical_selector(d) for d in bridge.density.values()]
    known_selectors = {ROOT_SELECTOR, *map(canonical_selector, bridge.themes.values()),
                       *(d for d in density if not d.startswith("@"))}
    known_conditions = {d for d in density if d.startswith("@")}
    names = set(mapped)
    found: dict[str, set[str]] = {}
    for fact in facts:
        if fact.property not in names or is_starting_style(fact):
            continue
        conds, parts = slots(fact.context)
        for part in parts:
            if (canonical_selector(part) not in known_selectors
                    or not {canonical_selector(c) for c in conds} <= known_conditions):
                found.setdefault(" ".join((*conds, part)), set()).add(fact.property)
    return tuple(UndeclaredSelector(s, tuple(sorted(found[s]))) for s in sorted(found))


def resolve_scope_tokens(bridge: TokenBridge, sources: Iterable[TokenSourceFacts], app_scope: str) -> ScopeTokens:
    """The tokens of `app_scope` (module text); themes default to `{"default": ":root"}`."""
    read = _ordered(bridge, sources, app_scope)
    facts = [f for s in read for f in s.facts]
    refused = next((f"{s.file}: {s.refused}" for s in read if s.refused is not None), None)
    themes = dict(bridge.themes) or {DEFAULT_THEME: ROOT_SELECTOR}
    return ScopeTokens(app_scope, themes, {DEFAULT_DENSITY: "", **bridge.density}, tuple(facts),
                       _undeclared(bridge, facts, bridge.effective(app_scope)), refused,
                       tuple(u for s in read for u in s.unread))
