"""HTML element ID extraction (standard-library `html.parser`), used by package link checks (Story 1.2b)."""
from __future__ import annotations

from html.parser import HTMLParser


class HtmlIdCollector(HTMLParser):
    """Collects `ids`; consumer verify extends it with its HTML checks (Story 3.1)."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.ids: set[str | None] = set()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        # dict(): the last duplicate attribute wins, exactly as alpha.1 `lint_consumer.HTML` reads it.
        a = dict(attrs)
        if "id" in a:
            self.ids.add(a["id"])

    handle_startendtag = handle_starttag


def html_ids(text: str) -> set[str | None]:
    """IDs declared in an HTML document; a valueless `id` attribute contributes `None` (alpha.1 parity)."""
    parser = HtmlIdCollector()
    parser.feed(text)
    return parser.ids
