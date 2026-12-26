"""Story 6.3 (FR-22; AD-10, AD-11): the JSX/TSX Source adapter turns JS/TS text into facts (pure function, no run).

- AC 1: grammar by suffix (`typescript` for `.ts`/`.mts`/`.cts`, `tsx` otherwise); a `.ts` angle-bracket cast parses
  without an error node; static imports for the import graph of Story 6.2 (`static_imports`, wired by
  `verify.import_graph`).
- AC 2: the facts of `<div style={{ color: '#123456', padding: 13 }} className="p-4 text-[11px]">`.
- AC 3: unsupported syntax gives a `recovered-parse-error` diagnostic while the healthy part still gives facts.
- AC 5: every dynamic class/style construct is one `unanalyzed-expression`; literal values are facts; `class` reads
  like `className`; each class-prop form of the `config` defaults has its own expected facts.
Runs (Envelope, status, exit codes) are in `tests/test_verify_jsx_run.py`; golden facts in `test_verify_facts.py`.
"""
from __future__ import annotations

from typing import Any

import pytest

from uxui_cli.config import CLASS_PROP_NAMES, CLASS_PROP_SUFFIX, READ_CLASS_PROPS
from uxui_cli.verify import (
    RECOVERED_PARSE_ERROR,
    TSX_GRAMMAR,
    TYPESCRIPT_GRAMMAR,
    UNANALYZED_EXPRESSION,
    SourceFacts,
    grammar_for,
    jsx_facts,
    static_imports,
)

ANGLE_CAST = "const y = <string>v;\n"
AC2_TSX = "export const A = () => <div style={{ color: '#123456', padding: 13 }} className=\"p-4 text-[11px]\" />;\n"


def _facts(text: str, file: str = "src/A.tsx") -> SourceFacts:
    return jsx_facts(text, file)


def _view(source: SourceFacts) -> list[tuple[Any, ...]]:
    out: list[tuple[Any, ...]] = []
    for f in source.facts:
        if f.kind in ("declaration", "custom_property"):
            out.append((f.kind, f.property, f.value))
        elif f.kind == "class_token":
            out.append((f.kind, f.raw))
        else:
            out.append((f.kind, getattr(f, "tag", None)))
    return out


def _unanalyzed(source: SourceFacts) -> list[str]:
    return [d.snippet for d in source.diagnostics_of(UNANALYZED_EXPRESSION)]


# --- AC 1 -----------------------------------------------------------------------------------------------------

@pytest.mark.parametrize(("suffix", "grammar"), [
    (".ts", TYPESCRIPT_GRAMMAR), (".mts", TYPESCRIPT_GRAMMAR), (".cts", TYPESCRIPT_GRAMMAR), (".TS", TYPESCRIPT_GRAMMAR),
    (".tsx", TSX_GRAMMAR), (".jsx", TSX_GRAMMAR), (".js", TSX_GRAMMAR), (".mjs", TSX_GRAMMAR), (".cjs", TSX_GRAMMAR)])
def test_story_6_3_grammar_by_suffix(suffix: str, grammar: str) -> None:
    assert grammar_for(f"src/a{suffix}") == grammar


def test_story_6_3_ts_angle_bracket_cast_has_no_error_node() -> None:
    # No error node: no `recovered-parse-error` diagnostic (the adapter records every ERROR and MISSING node).
    assert _facts(ANGLE_CAST, "src/a.ts").diagnostics == ()
    # The same text read with the `tsx` grammar is JSX: the cast is not valid there.
    assert _facts(ANGLE_CAST, "src/a.tsx").diagnostics_of(RECOVERED_PARSE_ERROR)


def test_story_6_3_static_imports_for_the_import_graph() -> None:
    text = ("import a from './a';\nimport './side';\nexport * from './b';\nexport { P } from '@/__tests__/Page.stories';\n"
            "const c = require('./c');\nimport('./d');\nrequire(name);\nimport(`./e`);\n")
    got = static_imports(text, "src/index.tsx")
    assert got.specifiers == ("./a", "./side", "./b", "@/__tests__/Page.stories", "./c", "./d", "./e")
    assert (got.dynamic, got.recovered) == (1, False)
    assert static_imports("import t = require('./t');\n", "src/a.ts").specifiers == ("./t",)
    assert static_imports("import a from './a'\nexport type * from './x';\n", "src/a.tsx").recovered is True


# --- AC 2 -----------------------------------------------------------------------------------------------------

def test_story_6_3_style_object_and_class_string_become_facts() -> None:
    source = _facts(AC2_TSX)
    assert _view(source) == [("element", "div"), ("declaration", "color", "#123456"),
                             ("declaration", "padding", "13px"), ("class_token", "p-4"), ("class_token", "text-[11px]")]
    element = source.facts[0]
    assert [name for name, _ in element.attributes] == ["style", "className"]
    color = source.facts[1]
    # Positions are in the `.tsx` file: the value token sits where `#123456` is written.
    assert (color.line, color.column) == (1, AC2_TSX.index("color") + 1)
    assert (color.value_tokens[0].line, color.value_tokens[0].column) == (1, AC2_TSX.index("#123456") + 1)
    # Story 6.4: `p-4` (theme spacing) is not resolved; `text-[11px]` is.
    assert [(d.kind, d.snippet) for d in source.diagnostics] == [("unresolved-class", "p-4")]


@pytest.mark.parametrize(("key", "number", "value"), [
    ("padding", "13", "13px"), ("marginTop", "-4", "-4px"), ("zIndex", "2", "2"), ("lineHeight", "1.5", "1.5"),
    ("margin", "0", "0"), ("--gap", "4", "4")])
def test_story_6_3_bare_number_in_style_is_pixels_as_react_reads_it(key: str, number: str, value: str) -> None:
    source = _facts(f"const A = () => <div style={{{{ '{key}': {number} }}}} />;\n")
    assert [(f.property, f.value) for f in source.facts if f.kind != "element"][0][1] == value


# --- AC 3 -----------------------------------------------------------------------------------------------------

def test_story_6_3_unsupported_syntax_is_a_recovered_parse_error_with_facts_of_the_healthy_part() -> None:
    source = _facts("export const broken = @@@;\n" + AC2_TSX)
    assert [d.line for d in source.diagnostics_of(RECOVERED_PARSE_ERROR)] == [1]
    assert ("declaration", "color", "#123456") in _view(source)


def test_story_6_3_raw_color_inside_the_error_region_gives_no_fact() -> None:
    source = _facts("export const A = () => <div className=\"p-4\" />;\nconst broken = { color: '#123456' ) ;\n")
    assert source.diagnostics_of(RECOVERED_PARSE_ERROR)
    assert all(getattr(f, "value", None) != "#123456" for f in source.facts)


def test_story_6_3_unclosed_bracket_in_mjs_is_a_recovered_parse_error() -> None:
    source = _facts("export function f() {\n  return 1;\n", "src/broken.mjs")
    assert source.diagnostics_of(RECOVERED_PARSE_ERROR) and source.facts == ()


# --- AC 5 -----------------------------------------------------------------------------------------------------

@pytest.mark.parametrize(("jsx", "tokens", "unanalyzed"), [
    ("<div className={`p-4 ${cls} m-2 text-${c}`} />", ["p-4", "m-2"], 1),
    ("<div className={cls} />", [], 1),
    ("<div className={'a ' + cls + ' b'} />", ["a", "b"], 1),
    ("<div {...props} />", [], 1),
    ("<div className=\"p-4 m-2\" />", ["p-4", "m-2"], 0),
    ("<div className={'p-4'} />", ["p-4"], 0),
    ("<div className={`p-4 m-2`} />", ["p-4", "m-2"], 0),
])
def test_story_6_3_dynamic_class_expressions_are_counted(jsx: str, tokens: list[str], unanalyzed: int) -> None:
    source = _facts(f"export const A = ({{ cls, c, ...props }}) => {jsx};\n")
    assert [f.raw for f in source.facts if f.kind == "class_token"] == tokens
    assert len(_unanalyzed(source)) == unanalyzed


@pytest.mark.parametrize(("text", "facts", "unanalyzed"), [
    ("const box = { color: '#ff0000' };\nconst A = () => <div style={box} />;\n", [], 1),
    ("const A = ({ theme }) => <div style={{ color: theme.danger }} />;\n", [], 1),
    ("const A = (p) => <div style={{ ...p, margin: 2 }} />;\n", [("declaration", "margin", "2px")], 1),
    ("const S = styled.div`color: ${p => p.c};`;\n", [], 1),
    ("const T = css`color: #ff0000;`;\n", [("declaration", "color", "#ff0000")], 0),
    ("const T = styled(Btn).attrs({ x: 1 })`margin: 2px;`;\n", [("declaration", "margin", "2px")], 0),
    ("const V = css({ fontSize: 12 });\n", [("declaration", "font-size", "12px")], 0),
    ("const A = ({ c }) => <path fill={c} />;\n", [], 1),
    ("const A = () => <path fill=\"#f00\" stroke=\"#0f0\" />;\n",
     [("declaration", "fill", "#f00"), ("declaration", "stroke", "#0f0")], 0),
    ("const A = () => <div style=\"color: red; margin: 3px\" />;\n",
     [("declaration", "color", "red"), ("declaration", "margin", "3px")], 0),
])
def test_story_6_3_style_constructs_are_facts_or_counted(text: str, facts: list[tuple[str, ...]], unanalyzed: int) -> None:
    source = _facts(text)
    assert [v for v in _view(source) if v[0] != "element"] == facts
    assert len(_unanalyzed(source)) == unanalyzed


# One expected result per class-prop form of the `config` defaults (`CLASS_PROP_NAMES`, `*ClassName`).
CLASS_PROP_GOLDEN = {
    "className": (["p-4", "text-[11px]"], 0),
    "class": (["p-4", "text-[11px]"], 0),
    # Alpha.13: every class key is read, not only the element's own.
    "classNames": (["p-4", "text-[11px]"], 0),
    "iconClassName": (["p-4", "text-[11px]"], 0),
}


def test_story_6_3_class_prop_forms_come_from_the_config_defaults() -> None:
    assert set(CLASS_PROP_NAMES) | {"icon" + CLASS_PROP_SUFFIX} == set(CLASS_PROP_GOLDEN)
    assert set(READ_CLASS_PROPS) <= {k for k, (tokens, _) in CLASS_PROP_GOLDEN.items() if tokens}


@pytest.mark.parametrize("prop", sorted(CLASS_PROP_GOLDEN))
def test_story_6_3_golden_for_each_class_prop_form(prop: str) -> None:
    source = _facts(f"const A = () => <Icon {prop}=\"p-4 text-[11px]\" />;\n")
    tokens, unanalyzed = CLASS_PROP_GOLDEN[prop]
    assert [f.raw for f in source.facts if f.kind == "class_token"] == tokens
    assert len(_unanalyzed(source)) == unanalyzed


@pytest.mark.parametrize("prop", ["sx={{ color: '#f00' }}", "bg=\"#f00\"", "p={4}", "css={{ color: '#f00' }}",
                                  "stopColor=\"#f00\""])
def test_story_6_3_other_props_belong_to_the_raw_literal_sweep(prop: str) -> None:
    source = _facts(f"const A = () => <Box {prop} />;\n")
    assert _view(source) == [("element", "Box")] and source.diagnostics == ()
