"""alpha.13 item 3a: which template files write HTML (`config.writes_html`, `template_ui_files`), from their text alone."""
from __future__ import annotations

import time

import pytest

from uxui_cli.config import holds_template_tag, is_template_candidate, select_ui_files, template_ui_files, writes_html

PAGES = {
    "theme/page.php": "<?php get_header(); ?>\n<main><?php the_content(); ?></main>\n",
    "views/show.html.erb": "<p><%= @post.title %></p>",
    "views/card.blade.php": "<x-card :title=\"$t\"/>",
    "views/nav.twig": "{% for i in items %}<li>{{ i }}</li>{% endfor %}",
    "views/upload.njk": '<input accept="image/*">',
    "views/unclosed.j2": "{{ {{ <b>x</b>",
    "pages/Counter.razor": "@code { int n; }\n<Counter />",
    "views/index.PUG": "main\n  p x",
    "views/index.haml": "%main",
    "views/index.slim": "main",
    "snippets/price.liquid": "<span>{{ price | money }}</span>",
    "WEB-INF/a.jsp": "<%@ page %><table><tr></tr></table>",
}
NOT_PAGES = {
    "app/Http/PostController.php": "<?php\nclass PostController { public $x = '<div>no</div>'; }\n",
    "etc/nginx.conf.erb": "server { <% if ssl %>listen 443;<% end %> }",
    "gen/card.tsx.hbs": "export const {{name}} = () => <div className=\"p-4\" />;",
    "gen/Service.ftl": "/** <p>doc</p> */\npublic class ${name} { List<A> items; }",
    "feed/rss.php": "<?xml version=\"1.0\"?>\n<rss><a>x</a></rss>",
    "helm/_helpers.tpl": "{{- define \"x\" }}\nname: <name>\n{{- end }}",
    "mail/plain.hbs": "Hello {{ name }}, {{!-- <div> --}} bye",
    "views/old.twig": "{# <div>gone</div> #}<!-- <p>gone</p> -->",
    "gen/doc.tmpl": "// {{.Name}} has <title> and <config>",
}


@pytest.mark.parametrize("rel", PAGES)
def test_a_template_with_html_outside_its_code_is_a_page(rel: str) -> None:
    assert is_template_candidate(rel) and writes_html(rel, PAGES[rel])


@pytest.mark.parametrize("rel", NOT_PAGES)
def test_code_configs_and_comments_are_no_page(rel: str) -> None:
    assert is_template_candidate(rel) and not writes_html(rel, NOT_PAGES[rel])


def test_a_file_that_cannot_be_read_counts_and_one_that_is_gone_does_not() -> None:
    texts = {"a.php": None, "b.php": "", "c.php": "<p>x</p>", "d.pug": "", "e.py": "<p>x</p>"}
    asked: list[str] = []

    def read(rel: str) -> str | None:
        asked.append(rel)
        return texts[rel]

    assert template_ui_files(texts, read) == {"a.php", "c.php", "d.pug"}
    assert asked == ["a.php", "b.php", "c.php"]  # the suffix of `.pug` decides; `.py` is no template


def test_the_selection_stays_pure_and_takes_the_judged_paths() -> None:
    cfg = {"sourceRoots": ["src"], "adapters": ["css-html"]}
    paths = ["src/a.css", "src/page.php", "src/Controller.php", "views/b.erb"]
    ui = select_ui_files(paths, cfg, trusted_lock=False, templates={"src/page.php", "views/b.erb"})
    assert ui.scopes[0].files == ["src/a.css", "src/page.php"] and ui.scopes[0].unsupported == ["src/page.php"]
    assert ui.uncovered == {"outside-source-roots": ["views/b.erb"]}
    before = select_ui_files(paths, cfg, trusted_lock=False)  # control: without the judged paths nothing changes
    assert before.scopes[0].files == ["src/a.css"] and before.uncovered == {}


@pytest.mark.parametrize("unit", ["{{ ", "<!--", "<div", "<a-", "<a-b", "/*\n", "<x ", "{% <b"])
def test_reading_a_hostile_file_stays_linear(unit: str) -> None:
    text = unit * 200_000
    started = time.perf_counter()
    writes_html("a.razor", text)
    holds_template_tag(text)
    assert time.perf_counter() - started < 20  # seconds; a quadratic pattern takes minutes
