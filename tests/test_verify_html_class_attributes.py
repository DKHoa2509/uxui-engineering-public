"""Classes of an HTML start tag: the `class` attribute itself, and the ones bound by Vue/Alpine in the page.

- `class=` written inside another attribute's value is not the class attribute.
- `:class`, `v-bind:class`, `x-bind:class`: static class strings of the expression are `class_token` facts at their
  place in the page; a part that is not static is `unanalyzed-expression` (the file is partly checked), never silent.
"""
from __future__ import annotations

import pytest

from uxui_cli.verify import UNANALYZED_EXPRESSION, ClassTokenFact, SourceFacts, html_facts


def _facts(html: str) -> SourceFacts:
    return html_facts(html, "src/a.html")


def _classes(source: SourceFacts) -> list[str]:
    return [f.raw for f in source.facts if isinstance(f, ClassTokenFact)]


@pytest.mark.parametrize("before", [
    "title=\"use class=btn here\"", "title=\" class='flex' \"", "data-x='a class=\"b\"'", "title=\"class=x\"", "hidden",
    "data-class=\"no\"", "title=x/class=y",
])
def test_class_written_in_another_value_is_not_the_class_attribute(before: str) -> None:
    html = f"<p {before} class=\"bg-red-500 p-4\">x</p>"
    source = _facts(html)
    assert _classes(source) == ["bg-red-500", "p-4"]
    first = next(f for f in source.facts if isinstance(f, ClassTokenFact))
    assert (first.line, first.column) == (1, html.index("bg-red-500") + 1)


@pytest.mark.parametrize("html", [
    "<p CLASS = flex>x</p>", "<p\n  class='flex'>x</p>", "<p id=\"a\"class=\"flex\">x</p>", "<br class=\"flex\"/>",
    "<p class=\"flex\" class=\"grid\">x</p>",
])
def test_forms_of_the_class_attribute_are_still_read(html: str) -> None:
    assert _classes(_facts(html)) == ["flex"]


@pytest.mark.parametrize("name", [":class", "v-bind:class", "x-bind:class"])
def test_static_classes_of_a_binding_are_read_in_place(name: str) -> None:
    html = f"<div id=a>\n<p {name}=\"open ? 'bg-red-500' : ''\">x</p></div>"
    source = _facts(html)
    (token,) = [f for f in source.facts if isinstance(f, ClassTokenFact)]
    line = html.split("\n")[1]
    assert (token.raw, token.line, token.column) == ("bg-red-500", 2, line.index("bg-red-500") + 1)
    assert token.element_id == 2 and source.diagnostics_of(UNANALYZED_EXPRESSION) == ()


@pytest.mark.parametrize(("value", "classes", "unanalyzed"), [
    ("{'p-4 flex': a, active: b}", ["p-4", "flex", "active"], 0),
    ("['flex', on && 'grid', {hidden: off}]", ["flex", "grid", "hidden"], 0),
    ("\n  'flex'", ["flex"], 0), ("", [], 0),
    ("cls", [], 1), ("['flex', cls]", ["flex"], 1), ("'flex' +", [], 1), ("a &amp;&amp; 'flex'", [], 1),
])
def test_binding_is_read_or_counted(value: str, classes: list[str], unanalyzed: int) -> None:
    source = _facts(f"<p :class=\"{value}\">x</p>")
    assert _classes(source) == classes and len(source.diagnostics_of(UNANALYZED_EXPRESSION)) == unanalyzed


def test_class_and_binding_of_one_tag_share_its_element() -> None:
    source = _facts("<p class=\"flex\" :class=\"'grid'\">x</p>")
    assert [(f.raw, f.element_id) for f in source.facts if isinstance(f, ClassTokenFact)] == [("flex", 1), ("grid", 1)]


def test_other_bindings_are_not_classes() -> None:
    source = _facts("<p :id=\"cls\" @click=\"go()\" x-bind:href=\"u\">x</p>")
    assert _classes(source) == [] and source.diagnostics == ()
