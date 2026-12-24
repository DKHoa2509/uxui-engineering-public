"""`raw-literal-sweep` reads a whole start tag, reports CSS it could not parse, and reads unitless numbers as React does.

- A `>` inside a `{…}` attribute expression (`on:click={() => go()}`) does not end a Svelte/Astro/MDX tag: the
  attributes after it are read, at their own position; an expression that never closes is `unanalyzed`.
- CSS that does not parse is `recovered` in `<style>`, in a `style` attribute and in a static CSS-in-JS template, as in
  a `.css` file.
- A bare number of a property React keeps unitless (`lineHeight: 1.5`) is no length.
"""
from __future__ import annotations

import pytest

from uxui_cli.config import DEFAULT_STRUCTURAL_VALUES
from uxui_cli.verify import structural_keys, sweep_file

STRUCTURAL = structural_keys(DEFAULT_STRUCTURAL_VALUES)
MANY = 20_000


def _sweep(text: str, rel: str):  # type: ignore[no-untyped-def]
    return sweep_file(text, rel, None, STRUCTURAL, None)


def _literals(text: str, rel: str) -> list[str]:
    return [f.literal for f in _sweep(text, rel).facts]


# --- attribute expressions ------------------------------------------------------------------------------------

@pytest.mark.parametrize("handler", [
    "on:click={() => go()}", "on:click={() => { if (a > b) { go(); } }}", "on:click={() => go('}')}",
    "on:click={() => go(`}${ {a: 1}.a > 0 }`)}", "on:click={() => /* } */ go()}", "on:click={go}",
    "on:click={() =>\n  go()}",
])
@pytest.mark.parametrize("suffix", [".svelte", ".astro", ".mdx"])
def test_attributes_after_an_expression_are_read(handler: str, suffix: str) -> None:
    text = f"<button {handler} style=\"color:#ff0000\">x</button>\n"
    swept = _sweep(text, "src/A" + suffix)
    assert [f.literal for f in swept.facts] == ["#ff0000"] and not swept.unanalyzed
    before = text[:text.index("#ff0000")]
    assert (swept.facts[0].line, swept.facts[0].column) == (before.count("\n") + 1, len(before) - before.rfind("\n"))


def test_expression_that_never_closes_is_unanalyzed() -> None:
    swept = _sweep("<button on:click={() => go( style=\"color:#ff0000\">x</button>\n", "src/A.svelte")
    assert swept.unanalyzed == [1]


@pytest.mark.parametrize("text", [
    "{#if a < b}<p style=\"color:#ff0000\">x</p>{/if}\n", "<!-- <b {a => --><p style=\"color:#ff0000\">x</p>\n",
    "<p title=\"{ >\" style=\"color:#ff0000\">x</p>\n",
    "<script>const f = a <b; const o = {</script><p style=\"color:#ff0000\">x</p>\n",
])
def test_braces_outside_a_tag_are_left_alone(text: str) -> None:
    swept = _sweep(text, "src/A.svelte")
    assert [f.literal for f in swept.facts] == ["#ff0000"] and not swept.unanalyzed


@pytest.mark.parametrize("piece", ["<b {", "<b a={'", "<b a={`${", "<b a='", "{", "<b a={() => 1}>"])
def test_many_open_pieces_are_read_in_one_pass(piece: str) -> None:
    _sweep(piece * MANY, "src/A.svelte")  # a quadratic reader would run into the suite's time limit


# --- CSS that does not parse ----------------------------------------------------------------------------------

BAD_CSS = ".a{color} } .b{x}"


@pytest.mark.parametrize(("rel", "text"), [
    ("tools/x.css", BAD_CSS), ("tools/x.vue", f"<style>{BAD_CSS}</style>"), ("tools/x.html", f"<style>{BAD_CSS}</style>"),
    ("tools/x.html", "<p style=\"color red; margin: 0\">x</p>"),
    ("tools/x.tsx", "const A = () => <style>{`" + BAD_CSS + "`}</style>;\n"),
    ("tools/x.tsx", "const A = styled.div`color red; margin: 0;`;\n"),
])
def test_css_not_parsed_is_reported(rel: str, text: str) -> None:
    assert _sweep(text, rel).recovered


@pytest.mark.parametrize(("rel", "text"), [
    ("tools/x.vue", "<style>.a{color:red}</style>"), ("tools/x.html", "<p style=\"margin: 0\">x</p>"),
    ("tools/x.html", "<p style=\"\">x</p>"), ("tools/x.svelte", "<p style=\"{css}\">x</p>"),
    ("tools/x.tsx", "const A = () => <style>{`.a{margin:0}`}</style>;\n"),
    ("tools/x.tsx", "const A = styled.div`${mixin}\n  margin: 0;`;\n"),  # dynamic: counted by the JSX adapter
    ("tools/x.tsx", "const A = () => <style>{`${base} .a{margin:0}`}</style>;\n"),
])
def test_css_that_parses_or_is_dynamic_is_not_recovered(rel: str, text: str) -> None:
    assert not _sweep(text, rel).recovered


# --- unitless numbers -----------------------------------------------------------------------------------------

@pytest.mark.parametrize("entry", ["lineHeight: 1.5", "'line-height': 1.5", "strokeWidth: 3"])
def test_unitless_number_is_no_length(entry: str) -> None:
    assert _literals(f"const A = () => <div style={{{{ {entry} }}}} />;\n", "src/A.tsx") == []


@pytest.mark.parametrize(("entry", "literal"), [("fontSize: 13", "13px"), ("lineHeight: '13px'", "13px")])
def test_length_number_and_written_length_stay_raw(entry: str, literal: str) -> None:
    assert _literals(f"const A = () => <div style={{{{ {entry} }}}} />;\n", "src/A.tsx") == [literal]
