"""Plan alpha.13, 1a to 1c: `html-document` says only what is wrong on any site, and a template is read around its marks."""
from __future__ import annotations

import time
from pathlib import Path

import pytest

from tests.test_verify_jsx_run import _project, _verify, enterprise  # noqa: F401  (module fixture)
from uxui_cli.verify import VERIFY_CHECKS, CheckContext, ClassTokenFact, ElementFact, html_facts, lost_links

PAGE = '<!doctype html><html lang="en"><head><title>x</title></head><body>{}</body></html>\n'
HTML_CHECK, IMG_CHECK = "html-document", "img-alt"
MAX_SECONDS = 10


def _found(body: str, check: str = HTML_CHECK) -> tuple[list[str], int]:
    """The Issues of the Check on a page of an App scope without Framework tokens, and what is not decided."""
    source = html_facts(PAGE.format(body), "a.html")
    decl = next(c for c in VERIFY_CHECKS if c.check_id == check)
    issues = decl.run(source.of_kinds(decl.fact_kinds), source.diagnostics,
                      CheckContext(Path(), Path("a.html"), framework=False))
    return [i["message"] for i in issues], len(source.diagnostics)


def _classes(html: str) -> list[str]:
    return [f.raw for f in html_facts(html, "a.html").facts if isinstance(f, ClassTokenFact)]


@pytest.mark.parametrize(("body", "found"), [
    ('<a href>a</a><label for>b</label><img src srcset alt=""><div id>c</div><div id>d</div>', []),
    ('<div id="a">c</div><div id="a">d</div>', ["Duplicate ID a"]),
    ('<div id="a">c</div><template><div id="a">d</div></template>', []),
    ('<a href="#no">a</a><label for="nope">b</label>', ["Missing ID reference nope", "Missing anchor #no"]),
    ('<a href="#">a</a><a href="#top">a</a><a href="#/x">a</a><a href="#!x">a</a><a href="#:~:text=x">a</a>', []),
    ('<a href="#c%C3%A0">a</a><p id="cà">b</p><a href="#old">a</a><a name="old">b</a>', []),
    ('<a href="https://example.com">a</a><a href="/x">a</a><button onclick="go()">b</button><script>go()</script>', []),
    ('<p data-theme="neon">a</p>', []),
])
def test_a_page_is_told_only_what_is_wrong_on_any_site(body: str, found: list[str]) -> None:
    assert sorted(_found(body)[0]) == found


def test_a_part_of_a_page_or_a_base_says_nothing_of_references() -> None:
    assert _found('<a href="#no">a</a>')[0] == ["Missing anchor #no"]
    assert _found('<base href="/x/"><a href="#no">a</a>')[0] == []
    decl = next(c for c in VERIFY_CHECKS if c.check_id == HTML_CHECK)
    source = html_facts('<a href="#no">a</a>', "a.html")
    assert decl.run(source.of_kinds(decl.fact_kinds), (), CheckContext(Path(), Path("a.html"), framework=False)) == []


@pytest.mark.parametrize(("html", "classes"), [
    ('<p class="a {% if x == "b" %}text-red-500{% endif %} c">', ["a", "text-red-500", "c"]),
    ('<p class="{{#if on}}a{{else}}b{{/if}}">', ["a", "b"]),
    ('<p class="<% if on %>a<% end %>">', ["a"]),
    ('<p class="{{ if .On }}a{{ end }}">', ["a"]),
])
def test_the_classes_of_both_branches_are_read(html: str, classes: list[str]) -> None:
    assert _classes(html) == classes and html_facts(html, "a.html").diagnostics == ()


@pytest.mark.parametrize("html", ['<p class="btn-{{ x }}">', "<p class=\"{% trans 'x' %}\">", '<p class="{% include "x" %}">',
                                  '<p class="text-{% if a %}red{% endif %}-500">', '<p class="<?php echo $x ?>">'])
def test_a_class_a_mark_writes_is_counted(html: str) -> None:
    assert len(html_facts(html, "a.html").diagnostics) == 1


def test_a_mark_in_the_place_of_an_attribute_leaves_the_element_open() -> None:
    assert _found('<img src="a.png" {{ attrs }}>', IMG_CHECK) == ([], 1)
    assert _found('<img src="a.png">', IMG_CHECK) == (["Missing image alt"], 0)


@pytest.mark.parametrize("body", ['{% if a %}<p id="m">a</p>{% else %}<p id="m">b</p>{% endif %}',
                                  '<p v-if="a" id="m">a</p><p v-else id="m">b</p>', '{{ form }}<label for="email">a</label>'])
def test_what_a_template_may_choose_is_counted_and_no_issue(body: str) -> None:
    assert _found(body) == ([], 1)


@pytest.mark.parametrize("html", ['<div {% > %}><img src="a.png">', '<p title="{% " %}><img src="a.png"></p>'])
def test_a_mark_never_hides_a_tag(html: str) -> None:
    assert "img" in [f.tag for f in html_facts(html, "a.html").facts if isinstance(f, ElementFact)]


@pytest.mark.parametrize("part", ["{% ", "{{ ", "<% ", '<p class="{% ', "{% if a %}<p>", "<?php "])
def test_open_marks_take_little_time(part: str) -> None:
    start = time.monotonic()
    html_facts(part * 20_000, "a.html")
    assert time.monotonic() - start < MAX_SECONDS


@pytest.mark.parametrize("link", ["%5C%5Chost%5Cshare%5Cx.html", "\\\\host\\x.html", "%2Fetc/hosts", "C:%5Cx", "a%00b",
                                  "../../../x.html", "%2e%2e/%2e%2e/x.html"])
def test_a_link_out_of_the_project_is_told_without_asking_the_disk(monkeypatch: pytest.MonkeyPatch, tmp_path: Path,
                                                                   link: str) -> None:
    asked: list[object] = []
    monkeypatch.setattr("uxui_cli.verify.checks.html_document.source_inside", lambda *a, **k: asked.append(a))
    source = html_facts(PAGE.format(f'<a href="{link}">a</a>'), "src/a.html")
    lines = lost_links(source.facts, CheckContext(tmp_path, tmp_path / "src/a.html"))
    assert asked == [] and lines == (() if link.startswith("C:") else (1,))  # `C:` reads as a scheme: another site


def test_raw_colors_of_a_page_are_still_found_and_a_lost_link_is_a_note(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    body = '<p style="color:#f00">a</p><style>.x { color: #0f0 }</style>\n<a href="gone.html">b</a><a href="index.html">c</a>'
    env, _code = _verify(_project(enterprise, tmp_path, {"src/x.html": PAGE.format(body)}))
    assert [i["checkId"] for i in env["issues"]] == ["raw-literal-sweep"] * 2
    assert env["consistencySignals"]["localLinksToReview"] == [
        {"appScope": "default", "file": "src/x.html", "count": 1, "lines": [2]}]


def test_modes_belong_to_an_app_scope_that_uses_the_framework(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    env, _code = _verify(_project(enterprise, tmp_path, {"src/x.html": PAGE.format('<p data-theme="neon">a</p>')}))
    assert [i["ruleId"] for i in env["issues"]] == ["FND-007", "FND-007"]
