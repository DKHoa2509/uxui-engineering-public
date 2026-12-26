"""Sweep one file (Story 6.9b; AD-10, AD-11): the lexer of its suffix family, then `SweepFact`s for the Check.

CSS family -> `lexer_css`, markup -> `lexer_markup`, JS/TS (and a Tailwind/PostCSS config of another suffix, read as
one TS expression) -> `lexer_js`. A JS/TS file the JSX/TSX Source adapter does not read in this run gets that adapter's
diagnostics too (recovered syntax error, class/style expressions not read), so a dynamic class string outside
`sourceRoots` still makes the file `PARTIAL`. A parser that cannot be loaded leaves the file `NOT_RUN`.
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

from ...config import CSS_FAMILY_SUFFIXES, MARKUP_SUFFIXES
from ...kernel import ReasonCode
from ..adapters import JSX_ADAPTER, AdapterDependencyMissing, SourceAdapter
from ..checks import SweepFact
from ..css_literals import LengthKey
from ..facts import DECLARATION, RECOVERED_PARSE_ERROR, UNANALYZED_EXPRESSION
from ..safe_read import read_project_file
from ..source_text import source_text
from ..unread_markup import not_read_messages
from .hits import SweepHit
from .lexer_css import TINYCSS_SUFFIXES, css_sweep
from .lexer_js import js_sweep, text_holds_jsx
from .lexer_markup import markup_sweep

_JS_FAMILY = frozenset({".tsx", ".jsx", ".js", ".mjs", ".cjs", ".ts", ".mts", ".cts"})
_JS_GROUP = frozenset({".js", ".mjs", ".cjs"})
# Largest file the sweep reads (authored sources are far smaller; a bigger one is generated or minified). A file over
# it, a symlink, a file outside the root or not regular is refused: `NOT_RUN` / `SOURCE_FILE_REFUSED`, never clean.
SWEEP_MAX_FILE_BYTES = 4 * 1024 * 1024
# Longest line the regex-based lexers (CSS preprocessors, markup) read: authored lines are far shorter, a longer one is
# minified or generated. Their patterns are linear; the cap bounds what a hostile file costs anyway (security review).
# A file over it is refused like an unsafe one (`NOT_RUN` / `SOURCE_FILE_REFUSED`), never clean.
SWEEP_MAX_LINE_CHARS = 20_000
_EXPRESSION_SUFFIX = ".ts"  # a config file of another suffix (`tailwind.config.json`) is read as a TS expression
# Story 7.6a: the source of a file Reason code the sweep emits (Envelope `fileReasonCodeSources`): its lexer, or the
# JSX/TSX Source adapter whose diagnostics it adds (`JSX_ADAPTER`).
SWEEP_SOURCE_PREFIX = "raw-literal-sweep:"
CSS_LEXER, MARKUP_LEXER, JS_LEXER = (SWEEP_SOURCE_PREFIX + n for n in ("css", "markup", "js"))
_PARSE = ReasonCode.PARSE_ERROR_RECOVERED.code
_UNANALYZED = ReasonCode.CLASS_EXPRESSION_UNANALYZED.code
_MISSING = ReasonCode.ADAPTER_DEPENDENCY_MISSING.code


@dataclass
class SweptFile:
    rel: str
    owner: str | None
    facts: list[SweepFact] = field(default_factory=list)
    unanalyzed: list[int] = field(default_factory=list)  # the line of each place not read
    not_read: list[str] = field(default_factory=list)  # markup the added Source adapter diagnostics name
    recovered: bool = False
    has_jsx: bool = False
    not_run: bool = False
    sources: dict[str, list[str]] = field(default_factory=dict)  # Story 7.6a: file Reason code -> its sources

    def emitted(self, code: str, source: str) -> None:
        listed = self.sources.setdefault(code, [])
        if source not in listed:
            listed.append(source)


def lexer_of(suffix: str) -> str:
    """Story 7.6a: the sweep lexer that reads `suffix` (named as a source of file Reason codes)."""
    if suffix in CSS_FAMILY_SUFFIXES:
        return CSS_LEXER
    return MARKUP_LEXER if suffix in MARKUP_SUFFIXES else JS_LEXER


def _lex(text: str, rel: str, suffix: str, structural: frozenset[LengthKey]) -> tuple[list[SweepHit], list[int], bool, bool]:
    """(hits, lines of the unanalyzed places, recovered parse error, holds JSX)."""
    if suffix in CSS_FAMILY_SUFFIXES:
        c = css_sweep(text, suffix, structural)
        return c.hits, [p.line for p in c.unanalyzed], c.recovered, False
    if suffix in MARKUP_SUFFIXES:
        m = markup_sweep(text, suffix, structural)
        return m.hits, [p.line for p in m.unanalyzed], m.recovered, False
    if suffix in _JS_FAMILY:
        j = js_sweep(text, rel, structural)
        return j.hits, [p.line for p in j.unanalyzed], j.recovered, j.has_jsx
    j = js_sweep(f"({text})", rel + _EXPRESSION_SUFFIX, structural)
    return j.hits, [p.line for p in j.unanalyzed], j.recovered, False


def long_line_reason(text: str, suffix: str) -> str | None:
    """Why the sweep refuses a text a regex-based lexer would read (a line over `SWEEP_MAX_LINE_CHARS`), else None."""
    regex_lexed = suffix in MARKUP_SUFFIXES or (suffix in CSS_FAMILY_SUFFIXES and suffix not in TINYCSS_SUFFIXES)
    if regex_lexed and any(len(line) > SWEEP_MAX_LINE_CHARS for line in text.splitlines()):
        return f"refused: a line longer than {SWEEP_MAX_LINE_CHARS} characters"
    return None


def sweep_file(text: str, rel: str, owner: str | None, structural: frozenset[LengthKey],
               adapter: SourceAdapter | None) -> SweptFile:
    """`adapter`: the JSX/TSX Source adapter when this run does not read the JS/TS file with it, else None."""
    suffix = PurePosixPath(rel).suffix.lower()
    out = SweptFile(rel, owner)
    lexer = lexer_of(suffix)
    try:
        hits, out.unanalyzed, out.recovered, out.has_jsx = _lex(text, rel, suffix, structural)
        for code, on in ((_PARSE, out.recovered), (_UNANALYZED, out.unanalyzed)):
            if on:
                out.emitted(code, lexer)
        lexer = JSX_ADAPTER  # from here on, a missing parser is the Source adapter's
        if adapter is not None and suffix in _JS_FAMILY:
            source = adapter(text, rel)
            for code, found in ((_PARSE, source.diagnostics_of(RECOVERED_PARSE_ERROR)),
                                (_UNANALYZED, source.diagnostics_of(UNANALYZED_EXPRESSION))):
                if found:
                    out.emitted(code, JSX_ADAPTER)
            out.recovered = out.recovered or bool(source.diagnostics_of(RECOVERED_PARSE_ERROR))
            out.unanalyzed.extend(d.line for d in source.diagnostics_of(UNANALYZED_EXPRESSION))
            out.not_read = not_read_messages(source.diagnostics)
    except AdapterDependencyMissing:
        out.not_run = True
        out.emitted(_MISSING, lexer)
        return out
    out.facts = [SweepFact(DECLARATION, rel, h.line, h.column, h.snippet, property=h.prop, value=h.snippet,
                           literal=h.literal, literal_kind=h.kind, match_rule=h.match_rule, token_refs=h.token_refs,
                           platform=h.platform,
                           app_scope=owner) for h in hits]
    return out


def holds_jsx(root: Path, rel: str) -> bool:
    """Story 6.9b (AD-9): a `.js`/`.mjs`/`.cjs` file on disk holds JSX (a `platform: no-ui` project must have none)."""
    if PurePosixPath(rel).suffix.lower() not in _JS_GROUP:
        return False
    data = read_project_file(root, rel, SWEEP_MAX_FILE_BYTES).data
    try:
        return data is not None and text_holds_jsx(source_text(data), rel)
    except (UnicodeDecodeError, AdapterDependencyMissing):
        return False  # refused, not text or no parser: nothing proves JSX (a refused file is `NOT_RUN` in the sweep)


# (project-relative path, bytes) -> whether it is a Framework token file of the pinned Runtime (Story 6.8).
TokenFile = Callable[[str, bytes], bool]
