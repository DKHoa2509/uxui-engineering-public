"""How strict the Framework's own reference pages are (plan alpha.13, 1b): what `html-document` no longer asks of every site.

The browser suite serves them offline under a strict Content Security Policy (`browser_smoke.open_fixture`), so they
hold no inline script, handler or CSS and nothing from another host, and they show a complete, declared mode.
"""
from html.parser import HTMLParser

MODES = (('data-brand', 'brands'), ('data-theme', 'themes'), ('data-density', 'densities'))
INERT_SCHEMES = ('mailto:', 'tel:')


class _Page(HTMLParser):
    def __init__(self, modes):
        super().__init__(); self.modes = modes; self.found = []

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)

    def handle_starttag(self, tag, attrs):
        a = {k: v or '' for k, v in attrs}
        if any(k.startswith('on') for k in a): self._add('inline event handler')
        if 'style' in a or tag == 'style': self._add('inline CSS')
        if tag == 'script' and not a.get('src'): self._add('inline script')
        for link in (a[k] for k in ('src', 'href') if k in a):
            if link.startswith('//') or (':' in link and not link.startswith(INERT_SCHEMES)): self._add('external resource '+link)
        if any(k in a for k, _ in MODES):
            for k, axis in MODES:
                if k not in a: self._add('incomplete mode, no '+k)
                elif self.modes is not None and a[k] not in self.modes[axis]: self._add(f'undeclared mode {k}={a[k]}')

    def _add(self, what): self.found.append(f'line {self.getpos()[0]}: {what}')


def reference_page_findings(html, modes=None):
    """What a reference page must not hold, with its line; `modes`: those of its `design.config.json`, when it has one."""
    page = _Page(modes); page.feed(html); page.close()
    return page.found
