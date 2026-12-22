"""Parsing for the JSX/TSX Source adapter (Story 6.3, AD-11): grammar choice, parser loading, source positions.

`tree-sitter` and `tree-sitter-typescript` are pinned required dependencies of the CLI install. They are imported
on first use, so an install where they cannot be loaded still checks its CSS and HTML: the JSX adapter then raises
`AdapterDependencyMissing` and the engine gives the file `NOT_RUN` / `ADAPTER_DEPENDENCY_MISSING`. The parser only
reads the text it is given: no code of the Consumer repo is ever run (AD-2).
"""
from __future__ import annotations

import functools
import re
import threading
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any

# AD-11: `.ts`, `.mts`, `.cts` use the `typescript` grammar (angle-bracket casts); every other suffix of the adapter
# (`.tsx`, `.jsx`, `.js`, `.mjs`, `.cjs`) uses the `tsx` grammar (JSX).
TYPESCRIPT_GRAMMAR = "typescript"
TSX_GRAMMAR = "tsx"
TYPESCRIPT_SUFFIXES = (".ts", ".mts", ".cts")
TSX_SUFFIXES = (".tsx", ".jsx", ".js", ".mjs", ".cjs")
ADAPTER_DEPENDENCY_MISSING = "ADAPTER_DEPENDENCY_MISSING"
_PARSER = "parser"  # key of the `tree_sitter.Parser` class among the loaded grammars
_MISSING_MESSAGE = "The JSX/TSX parser (tree-sitter, tree-sitter-typescript) cannot be loaded: {error}"
# Fact columns are 1-based code points (like tinycss2's); tree-sitter gives 0-based byte columns.
COLUMN_BASE = 1
LINE_BASE = 1


class AdapterDependencyMissing(Exception):
    """The parser modules cannot be imported or loaded (`ADAPTER_DEPENDENCY_MISSING`, file level)."""

    reason_code = ADAPTER_DEPENDENCY_MISSING


def grammar_for(file: str) -> str:
    """The grammar of a project-relative path, by suffix (case-insensitive)."""
    name = file.rsplit("/", 1)[-1]
    dot = name.rfind(".")
    suffix = name[dot:].lower() if dot > 0 else ""  # a leading dot names a hidden file, not a suffix
    return TYPESCRIPT_GRAMMAR if suffix in TYPESCRIPT_SUFFIXES else TSX_GRAMMAR


@functools.cache
def _languages() -> dict[str, Any]:
    try:
        import tree_sitter
        import tree_sitter_typescript
        return {TYPESCRIPT_GRAMMAR: tree_sitter.Language(tree_sitter_typescript.language_typescript()),
                TSX_GRAMMAR: tree_sitter.Language(tree_sitter_typescript.language_tsx()),
                _PARSER: tree_sitter.Parser}
    except (ImportError, OSError, ValueError, AttributeError) as e:
        # functools.cache keeps no exception: the next call tries again.
        raise AdapterDependencyMissing(_MISSING_MESSAGE.format(error=e)) from e


# Story 6.10a (AD-24): one parser per grammar per thread, made on first use and kept for the process (a worker
# process loads it once); per thread because one verify run may use threads (`deadline`).
_PARSERS = threading.local()


def clear_parser_cache() -> None:
    """Forget the loaded grammars and parsers (tests that block the parser import call it before and after)."""
    _languages.cache_clear()
    _PARSERS.__dict__.clear()


def language(grammar: str) -> Any:
    """The loaded `tree_sitter.Language` of `grammar` (Story 6.9b: the sweep lexer's queries); raises
    `AdapterDependencyMissing` like `parse_tree`."""
    return _languages()[grammar]


def parse_tree(source: bytes, grammar: str) -> Any:
    """The `tree-sitter` tree of `source` in `grammar`, by this thread's parser of the grammar."""
    parser = _PARSERS.__dict__.get(grammar)
    if parser is None:
        loaded = _languages()
        parser = _PARSERS.__dict__[grammar] = loaded[_PARSER](loaded[grammar])
    return parser.parse(source)


@dataclass(frozen=True)
class Position:
    line: int
    column: int


class SourceText:
    """The UTF-8 bytes of one file and their positions as fact positions (1-based line, code point column)."""

    def __init__(self, text: str) -> None:
        self.bytes = text.encode("utf-8")
        starts = [0]
        at = self.bytes.find(b"\n")
        while at >= 0:
            starts.append(at + 1)
            at = self.bytes.find(b"\n", at + 1)
        self._line_starts = starts
        self.callees: dict[int, Any] = {}  # node id -> its `jsx_callee.Callee`, for the one tree read from this text

    def text(self, node: Any) -> str:
        return self.bytes[node.start_byte:node.end_byte].decode("utf-8", "replace")

    def at_byte(self, offset: int, row: int) -> Position:
        start = self._line_starts[row]
        return Position(row + LINE_BASE, len(self.bytes[start:offset].decode("utf-8", "replace")) + COLUMN_BASE)

    def start(self, node: Any) -> Position:
        return self.at_byte(node.start_byte, node.start_point[0])

    def inner(self, node: Any) -> tuple[str, Position]:
        """Text between the quotes or backticks of a string or template node, and the position of its first char."""
        start = node.start_byte + 1
        return self.bytes[start:node.end_byte - 1].decode("utf-8", "replace"), self.at_byte(start, node.start_point[0])


def char_positions(text: str, start: Position) -> Iterator[Position]:
    """The position of each code point of `text`, which begins at `start` in the file."""
    line, column = start.line, start.column
    for ch in text:
        yield Position(line, column)
        if ch == "\n":
            line, column = line + 1, COLUMN_BASE
        else:
            column += 1


def walk(root: Any, *, into_errors: bool = False) -> Iterator[Any]:
    """Every node below `root` in source order, anonymous ones included so a `MISSING` token is seen (iterative: deep
    JSX never hits the recursion limit). An `ERROR` node is yielded but its subtree is skipped unless `into_errors`."""
    stack = [root]
    while stack:
        node = stack.pop()
        yield node
        if node.type == "ERROR" and not into_errors:
            continue
        stack.extend(reversed(node.children))


_TS_ANY_SUFFIXES = (".ts", ".tsx", ".mts", ".cts")
_EXPORT_TYPE_STAR_STMT = re.compile(
    r"^export\s+type\s+\*(?:\s+as\s+[A-Za-z_$][\w$]*)?\s+from\s+(?:'[^'\n]*'|\"[^\"\n]*\")\s*;?$"
)


def is_ts_export_type_star_error(node: Any, src: SourceText, file: str) -> bool:
    """True when `node` is the exact TS 5.0 `export type * [as Ns] from '...'` error in tree-sitter-typescript 0.23."""
    if node.type != "ERROR" or not file.lower().endswith(_TS_ANY_SUFFIXES):
        return False
    parent = getattr(node, "parent", None)
    if parent is None or parent.type != "export_statement" or parent.child_by_field_name("source") is None:
        return False
    return src.text(node).strip() == "type" and bool(_EXPORT_TYPE_STAR_STMT.fullmatch(src.text(parent).strip()))


def has_real_syntax_error(root: Any, src: SourceText, file: str) -> bool:
    """True when `root` has any syntax error other than the harmless TS 5.0 `export type *` grammar gap."""
    if not root.has_error:
        return False
    for node in walk(root):
        if node.is_missing:
            return True
        if node.type == "ERROR" and not is_ts_export_type_star_error(node, src, file):
            return True
    return False
