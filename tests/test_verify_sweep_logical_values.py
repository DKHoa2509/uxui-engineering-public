"""Audit 2026-12-22 item 9 (FND-001): colour literals at an operand of `||`, `??`, `&&` are swept like the branches of
a ternary; a `+` chain stays one value and an operand of a comparison stays no value."""
from __future__ import annotations

import pytest

from uxui_cli.config import DEFAULT_STRUCTURAL_VALUES
from uxui_cli.verify import structural_keys, sweep_file

STRUCTURAL = structural_keys(DEFAULT_STRUCTURAL_VALUES)
LONG_CHAIN = 1_500  # operands of one chain: past the recursion limit


def _hits(text: str, rel: str = "src/b.ts") -> list[tuple[int, str, str]]:
    return [(f.column, f.literal, f.match_rule) for f in sweep_file(text, rel, None, STRUCTURAL, None).facts]


@pytest.mark.parametrize("expr", [
    'x || "#ff0000"', 'x ?? "#ff0000"', 'x && "#ff0000"', '"#ff0000" ?? x', 'a || b || "#ff0000"', 'x ?? `#ff0000`',
    'x || ("#ff0000")', 'a ? x ?? "#ff0000" : y', 'x === 1 && "#ff0000"', 'x ?? "#ff" + "0000"',
    '(x ?? "#ff0000") as string',
])
def test_operand_of_a_logical_operator_is_a_value(expr: str) -> None:
    text = f"export const c = (x?: string) => {expr};\n"
    start = min(text.index(s) for s in ('"#ff', "`#ff") if s in text) + 2
    assert _hits(text) == [(start, "#ff0000", "a")]


def test_operand_keeps_the_property_it_is_written_for() -> None:
    assert _hits('const s = { color: c ?? "crimson" };\n') == [(26, "crimson", "c")]
    assert _hits('const A = () => <Box p={x || "13px"} />;\n', "a.tsx") == [(31, "13px", "c")]
    assert _hits('const A = () => <Box p={on ? x || "13px" : y} />;\n', "a.tsx") == [(36, "13px", "c")]
    assert _hits('const A = () => <a href={x || "#fff"} />;\n', "a.tsx") == []  # a fragment link, never a colour


def test_comparisons_concatenation_and_prose_stay_as_they_were() -> None:
    for expr in ('x === "#ff0000"', 'x !== "#ff0000"', '"#ff0000" == x', 'x === "#ff0000" || y', 'x + "#ff0000"',
                 'x || "Issue #123"', 'x ?? "red"'):
        assert _hits(f"export const c = {expr};\n") == [], expr
    assert _hits('const X = "#ff" + "0000";\n') == [(12, "#ff0000", "a")]
    assert _hits('const X = on ? "#ff0000" : y;\n') == [(17, "#ff0000", "a")]


def test_a_dynamic_operand_is_counted_once_for_its_value() -> None:
    swept = sweep_file('const s = { color: a ?? `#${b}` };\n', "lib/a.ts", None, STRUCTURAL, None)
    assert (swept.facts, swept.unanalyzed) == ([], [1])


def test_a_long_chain_is_read_without_recursion() -> None:
    assert len(_hits("const c = " + " || ".join(['"#ff0000"'] * LONG_CHAIN) + ";\n")) == LONG_CHAIN
