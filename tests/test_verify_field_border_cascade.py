"""`field-border` (FND-003) follows the cascade of one file: sides, specificity, fields that are off, conditions. An Issue
fails the CI of a repo, so where the file does not decide, nothing is said."""
from __future__ import annotations

import time

import pytest

from tests.test_verify_field_border import MAX_SECONDS, C, D, _lines

EDGE = f"border: 1px solid {D};"
FIELD = f"input {{ {EDGE} }}"
RULES = 4_000


@pytest.mark.parametrize("css", [
    f"input {{ {EDGE} border-top: 0; border-inline: 0; }}",  # an underline
    f"input {{ {EDGE} border-top-width: 0; }}",
    f"input {{ {EDGE} border-block-start-style: none; }}",
    f"input {{ {EDGE} border-inline: none; }}",
    f"input {{ {EDGE} border-bottom-color: {C}; }}",
    f"input {{ {EDGE} border-block-color: {D} {C}; }}",
    f"input {{ {EDGE} border-inline-end: 1px solid {C}; }}",
    f"{FIELD} .f input, input {{ border-left: 0; }}",
    f"input {{ border: 1px {D}; }}",  # a shorthand without a style draws no line
])
def test_a_side_without_the_divider_is_no_issue(css: str) -> None:
    assert _lines(css) == []


@pytest.mark.parametrize("css", [
    f"input {{ border-top: 0; {EDGE} }}",  # the shorthand comes after it
    f"input {{ {EDGE} border-bottom: 2px solid {D}; }}",
    f"input {{ {EDGE} border-top: 0; border-top: 1px solid {D}; }}",
    f"input {{ border: 0; border-width: 1px; border-style: solid; border-color: {D}; }}",
    f"{FIELD} input:focus {{ border-bottom-color: {C}; }}",
])
def test_a_side_that_keeps_the_divider_is_an_issue(css: str) -> None:
    assert _lines(css) == [1]


@pytest.mark.parametrize(("css", "found"), [
    # `:where()` has no specificity, whatever it holds
    (f":where(.f, #a) input {{ border-color: {C}; }} {FIELD}", [1]),
    (f":where(.f) input {{ {EDGE} }} input {{ border-color: {C}; }}", []),
    # each `:not()` counts, with its most specific argument
    (f"input:not([type=radio]):not([type=file]) {{ border-color: {C}; }} input:not(.c) {{ {EDGE} }}", []),
    (f"input:not([type=radio]) {{ border-color: {C}; }} input:not(.b):not(.c) {{ {EDGE} }}", [1]),
    (f"input:not([type=radio]#y) {{ border-color: {C}; }} input.a.b.c {{ {EDGE} }}", []),
    # so does `:is()`, also for the alternative that matches
    (f":is(input, #y) {{ border-color: {C}; }} input.a.b.c {{ {EDGE} }}", []),
    # an id is more than any number of classes
    (f"#p input {{ border-color: {C}; }} #p input{''.join(f'.c{i}' for i in range(11))} {{ {EDGE} }}", [1]),
    (f"#p .a input {{ border-color: {C}; }} .a input{''.join(f'.c{i}' for i in range(11))} {{ {EDGE} }}", [1]),
    (f"input#p {{ border-color: {C}; }} input#p {{ border-color: {C}; }} "
     f"input#p{''.join(f':not(.c{i})' for i in range(2))} {{ {EDGE} }}", [1]),
], ids=["where-loses", "where-divider", "two-not", "two-not-divider", "not-id",
        "is-id", "classes", "other-page", "not-more"])
def test_the_more_specific_rule_wins(css: str, found: list[int]) -> None:
    assert _lines(css) == found


@pytest.mark.parametrize("selector", [
    "fieldset:disabled input", "fieldset[disabled] input", "form fieldset:disabled .f > input", "input:not(:enabled)",
    "textarea:not(:read-write)", ":is(fieldset:disabled input)", ":is(fieldset:disabled, .f:disabled) select",
])
def test_a_field_that_is_off_needs_no_edge(selector: str) -> None:
    assert _lines(f"{selector} {{ {EDGE} }}") == []


def test_a_nested_rule_of_a_disabled_fieldset_is_off() -> None:
    assert _lines(f"form {{ fieldset:disabled {{ input {{ {EDGE} }} }} }}") == []


@pytest.mark.parametrize("css", [
    f"input:not(:disabled) {{ {EDGE} }}",
    f"input:not(:enabled:hover) {{ {EDGE} }}",
    f"[aria-disabled=false] input {{ {EDGE} }}",
    f"input[aria-readonly=\"false\"] {{ {EDGE} }}",
    f"button:disabled + input {{ {EDGE} }}",  # a neighbour that is off
    f"{FIELD} fieldset:disabled input {{ border-color: {C}; }}",
    f"fieldset input {{ {EDGE} }} fieldset:disabled input {{ border-color: {C}; }}",
])
def test_a_field_in_use_keeps_its_issue(css: str) -> None:
    assert _lines(css) == [1]


@pytest.mark.parametrize("css", [
    f"{FIELD} body input {{ border-color: {C}; }}",
    f"{FIELD} html > body input {{ border-color: {C}; }}",
    f".f input {{ {EDGE} }} :root .f input {{ border-color: {C}; }}",
    f"{FIELD} input:enabled {{ border-color: {C}; }}",
    f"input {{ @starting-style {{ border-color: {D}; }} }}",
    f"@starting-style {{ {FIELD} }}",
    f"@media (min-width: 40rem) {{ {FIELD} }} @MEDIA  (min-width:40REM) {{ input {{ border-color: {C}; }} }}",
    f"@layer a {{ {FIELD} }} @layer b {{ input {{ border: 0; }} }} @layer a {{ input {{ border-style: solid; }} }}",
    f"input {{ {EDGE} border-style: initial; }}",
    f"input {{ {EDGE} border-top-style: unset; }}",
    f"input {{ {EDGE} border-style: revert; }}",
    *(f"input {{ {EDGE} all: {word}; }}" for word in ("unset", "initial", "revert")),
    f"input {{ {EDGE} }} input:not(:disabled) {{ border-color: {C}; }}",
    f"input {{ {EDGE} }} input:not([type=checkbox], [type=radio], textarea) {{ border-color: {C}; }}",
    f"input:not(.a, .b) {{ {EDGE} }} input:not(.a) {{ border-color: {C} !important; }}",  # the same `:not()`
    f"input[type=search] {{ {EDGE} }} input:not([type=text]) {{ border-color: {C} !important; }}",
    f"fieldset input {{ {EDGE} }} fieldset:not(:disabled) input {{ border-color: {C}; }}",
    f".f:hover input {{ {EDGE} }} .f:hover input {{ border-color: {C}; }}",
    f"@layer {{ .f input {{ {EDGE} }} }} @layer {{ input {{ border-color: {C}; }} }}",  # two layers without a name
    f"input {{ border-color: {D} !important; }} @layer a {{ input {{ border-color: {C} !important; }} }}",
])
def test_a_rule_that_always_applies_corrects_the_divider(css: str) -> None:
    assert _lines(css) == []


@pytest.mark.parametrize("css", [
    f".f input {{ {EDGE} }} .f:focus-within input {{ border-color: {C}; }}",
    f".f input {{ {EDGE} }} .f:hover input {{ border: 0; }}",
    f".f input {{ {EDGE} }} .f:has(.error) input {{ border-color: {C}; }}",
    f".f:has(.a) input {{ {EDGE} }} .f:has(.b) input {{ border-color: {C}; }}",
    f"{FIELD} :is(.page input) {{ border-color: {C}; }}",
    f"{FIELD} input:not([type=text]) {{ border-color: {C}; }}",
    f"{FIELD} input:not(:placeholder-shown) {{ border-color: {C}; }}",
    f"{FIELD} input:not(.a) {{ border-color: {C}; }}",
    f"{FIELD} input:not([type=checkbox], .a) {{ border-color: {C}; }}",
    f"{FIELD} :root:not(.dark) input {{ border-color: {C}; }}",
    f"input:nth-child(1) {{ {EDGE} }} input:nth-child(2) {{ border-color: {C}; }}",
    f"@layer {{ input {{ border: 0; }} .f input {{ {EDGE} }} }}",  # one layer, though it has no name
    f"input {{ all: unset; {EDGE} }}",
    f"{FIELD} body.wide input {{ border-color: {C}; }}",
    f"{FIELD} :root[data-theme=\"dark\"] input {{ border-color: {C}; }}",
    f"{FIELD} @starting-style {{ input {{ border-color: {C}; }} }}",
    f"@media (min-width: 40rem) {{ {FIELD} }} @media (min-width: 50rem) {{ input {{ border-color: {C}; }} }}",
])
def test_a_rule_for_another_state_of_the_page_does_not(css: str) -> None:
    assert _lines(css) == [1]


@pytest.mark.parametrize("selector", [
    ".app .f{i} input", "x-{i} input", "input:nth-child({i})", ".app .list input:nth-child({i})", "input:not(.a{i})",
], ids=["shared-class", "tags", "same-name", "same-classes", "not"])
def test_rules_that_share_a_name_are_read_in_linear_time(selector: str) -> None:
    css = "".join(f"{selector.replace('{i}', str(i))}{{{EDGE}}}" for i in range(RULES))
    start = time.monotonic()
    assert len(_lines(css)) == RULES
    assert time.monotonic() - start < MAX_SECONDS
