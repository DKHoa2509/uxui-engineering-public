"""Static imports of one JS/TS file, read with the JSX/TSX adapter's parser (Story 6.3, AD-11; input of the import
graph that selects test/story files imported by product code, Story 6.2).

A pure function of the file text, like a Source adapter: `import … from 'x'`, `import 'x'`, `export … from 'x'`,
`import('x')` and `require('x')` with a static string (or a template without substitution) give the specifier `x`
as written; resolving it (relative path, `tsconfig` `paths`/`baseUrl`) is the selection's job. An `import()` or
`require()` whose argument is not static is counted in `dynamic`; a file with a recovered syntax error says so in
`recovered`, so the caller keeps it among the files it could not fully read instead of inferring "no import".
Raises `AdapterDependencyMissing` when the parser cannot be loaded (the caller must then not infer "no import").
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .jsx_parse import SourceText, grammar_for, parse_tree, walk

REQUIRE = "require"
_STATEMENTS = ("import_statement", "export_statement", "import_require_clause")  # last: TS `import t = require(…)`


@dataclass(frozen=True)
class StaticImports:
    specifiers: tuple[str, ...]  # in source order, as written
    dynamic: int  # `import()` / `require()` calls whose argument is not a static string
    recovered: bool  # the file has a syntax error: some import may be missing from `specifiers`


def _static_string(node: Any, src: SourceText) -> str | None:
    if node is None:
        return None
    if node.type == "string":
        return src.inner(node)[0]
    if node.type == "template_string" and not any(c.type == "template_substitution" for c in node.named_children):
        return src.inner(node)[0]
    return None


def static_imports(text: str, file: str) -> StaticImports:
    """The static import specifiers of one JS/TS file (`file` picks the grammar by suffix)."""
    src = SourceText(text)
    tree = parse_tree(src.bytes, grammar_for(file))
    specifiers: list[str] = []
    dynamic = 0
    for node in walk(tree.root_node):
        if node.type in _STATEMENTS:
            spec = _static_string(node.child_by_field_name("source"), src)
            if spec is not None:
                specifiers.append(spec)
        elif node.type == "call_expression":
            function, arguments = node.child_by_field_name("function"), node.child_by_field_name("arguments")
            if function is None or arguments is None or arguments.type != "arguments":
                continue
            if function.type == "import" or (function.type == "identifier" and src.text(function) == REQUIRE):
                args = [a for a in arguments.named_children if a.type != "comment"]
                spec = _static_string(args[0], src) if len(args) == 1 else None
                if spec is None:
                    dynamic += 1
                else:
                    specifiers.append(spec)
    return StaticImports(tuple(specifiers), dynamic, tree.root_node.has_error)
