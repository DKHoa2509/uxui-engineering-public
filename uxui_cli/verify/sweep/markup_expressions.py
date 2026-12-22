"""The `{…}` attribute expressions of a Svelte, Astro or MDX start tag, for the markup lexer (FR-27; AD-11). Pure.

`html.parser` ends a start tag at the first `>` outside quotes, so `on:click={() => go()}` would end it at the arrow
and the attributes after it would be read as text. `mask_expressions` replaces what such an expression holds by
`PLACEHOLDER` characters, one for one (newlines kept), so the tag is read whole and every position stays that of the
file. An expression without `>` is left as it is. One that never closes cannot be read past: its position is returned
and the rest of the file is left as written. One pass over the text.
"""
from __future__ import annotations

import re

from ..adapters import PLACEHOLDER

# The templates whose attribute values are written `name={expression}`.
EXPRESSION_SUFFIXES = frozenset({".svelte", ".astro", ".mdx"})
_COMMENT, _COMMENT_END = "<!--", "-->"
_OPENING = re.compile(r"<!--|<([a-zA-Z][^\s/>{]*+)")
# Inside a start tag: a quoted attribute value (skipped), an expression, or the end of the tag.
_IN_TAG = re.compile(r"""=\s*+(?:"[^"]*+"|'[^']*+')|[{>]""")
_RAW_CONTENT_END = {tag: re.compile(rf"</{tag}\b", re.I) for tag in ("script", "style")}
# Inside an expression: a string (to its quote or the end of its line), a comment, a bracket or a template literal.
_IN_CODE = re.compile(r"""'(?:[^'\\\n]|\\.)*+'?|"(?:[^"\\\n]|\\.)*+"?|//[^\n]*+|/\*(?:[^*]|\*(?!/))*+(?:\*/)?|[{}`]""",
                      re.S)
_IN_TEMPLATE = re.compile(r"\\.|\$\{|`", re.S)
_TEMPLATE = "`"


def _expression_end(text: str, start: int) -> int | None:
    """Offset after the `}` closing the `{` at `start`; None when it never closes."""
    open_, at = ["{"], start + 1
    while open_:
        found = (_IN_TEMPLATE if open_[-1] == _TEMPLATE else _IN_CODE).search(text, at)
        if found is None:
            return None
        at, piece = found.end(), found.group()
        if piece == _TEMPLATE and open_[-1] != _TEMPLATE or piece in ("{", "${"):
            open_.append(_TEMPLATE if piece == _TEMPLATE else "{")
        elif piece in ("}", _TEMPLATE):
            open_.pop()
    return at


def mask_expressions(text: str) -> tuple[str, int | None]:
    """(`text` with the expressions holding a `>` masked, offset of the first expression that never closes)."""
    out: list[str] = []
    copied = at = 0
    while (opening := _OPENING.search(text, at)) is not None:
        at = opening.end()
        if opening.group() == _COMMENT:
            at = text.find(_COMMENT_END, at)
            if at < 0:
                break
            continue
        while (part := _IN_TAG.search(text, at)) is not None and part.group() != ">":
            at = part.end()
            if part.group() != "{":
                continue
            end = _expression_end(text, part.start())
            if end is None:
                return "".join((*out, text[copied:])), part.start()
            if ">" in text[at:end]:
                out += text[copied:at], "".join(c if c == "\n" else PLACEHOLDER for c in text[at:end - 1])
                copied = end - 1
            at = end
        if part is None:
            break
        at = part.end()
        raw_end = _RAW_CONTENT_END.get(opening.group(1).lower())
        if raw_end is not None:
            closing = raw_end.search(text, at)
            if closing is None:
                break
            at = closing.end()
    return "".join((*out, text[copied:])), None
