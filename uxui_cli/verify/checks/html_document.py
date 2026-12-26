"""Check `html-document`: IDs, ID references and links to a place in one HTML page (A11Y-005), and the modes of a scope
(FND-007). Image alt is the Check `img-alt`.

Story 6.1 (AD-10): it consumes the `element` facts of the HTML Source adapter, never the HTML text. Every Issue reports on one
element fact (its `snippet`, line and column). Since alpha.13 it says only what is wrong on any site:

- `../html_ids.py` finds duplicate IDs, missing ID references and missing anchors; those the page does not let it decide
  were counted by the adapter, with the same message (the file is partly checked).
- `data-brand`, `data-theme` and `data-density` without the other two, or with a mode the config does not declare, only in
  an App scope that uses Framework tokens (`CheckContext.framework`): on another site they mean something else.

A relative link to a file that is not there is a note for a person (`lost_links`, `consistencySignals.localLinksToReview`): a
build or a server may make it. External links, inline CSS, scripts and handlers are no accessibility defect; raw values in
them belong to `raw-literal-sweep`. The Framework's own reference pages stay stricter (`tools/reference_page.py`).
"""
from __future__ import annotations

import posixpath
from collections.abc import Sequence
from pathlib import PurePosixPath, PureWindowsPath
from typing import Any
from urllib.parse import unquote, urlsplit

from ...kernel import UxuiError, source_inside
from ..adapters import HOLE, HTML_ADAPTER
from ..facts import ELEMENT, Diagnostic, ElementFact, Fact
from ..html_ids import UNDECIDED, id_findings
from .declaration import CheckContext, CheckDecl
from .element_issue import element_issue

MODE_ATTRS = (("data-theme", "themes"), ("data-density", "densities"), ("data-brand", "brands"))
SCOPE_TUPLE = ("data-brand", "data-theme", "data-density")
HTML_RULE_ID = "A11Y-005"
MODE_RULE_ID = "FND-007"
HTML_CHECK_ID = "html-document"
_BASE = "base"
# Attributes that name one file.
_LINKS = ("href", "src")


def _mode_findings(a: dict[str, str | None], ctx: CheckContext) -> list[str]:
    if not any(k in a for k in SCOPE_TUPLE):
        return []
    out = [] if all(k in a for k in SCOPE_TUPLE) else ["Scope requires complete brand/theme/density tuple"]
    return out + ["HTML mode not declared: " + str(a[att]) for att, axis in MODE_ATTRS
                  if att in a and HOLE not in (a[att] or "") and a[att] not in ctx.modes[axis]]


def html_document_issues(facts: Sequence[Fact], diagnostics: Sequence[Diagnostic],
                         ctx: CheckContext) -> list[dict[str, Any]]:
    """Issues of one HTML page's `element` facts: IDs, then modes in source order."""
    elements = [el for el in facts if isinstance(el, ElementFact)]
    open_ = {(d.line, d.column, d.message) for d in diagnostics}
    issues = [element_issue(f.element, HTML_RULE_ID, HTML_CHECK_ID, f.message) for f in id_findings(elements, HOLE)
              if (f.element.line, f.element.column, UNDECIDED.format(f.message)) not in open_]
    if ctx.framework:
        issues.extend(element_issue(el, MODE_RULE_ID, HTML_CHECK_ID, message) for el in elements
                      for message in _mode_findings(dict(el.attributes), ctx))
    return issues


def _lost(link: str, ctx: CheckContext) -> bool:
    try:
        parts = urlsplit(link)
        if parts.scheme or parts.netloc or not parts.path or parts.path.startswith("/"):
            return False  # another site, a place in this page, or a path only the server knows
        written = unquote(parts.path)
        # Judged as text before any file is asked for: on Windows `%5C%5Chost%5Cx` names another machine.
        if "\\" in written or "\0" in written or written.startswith("/") or PureWindowsPath(written).drive:
            return True
        folder = ctx.path.parent.relative_to(ctx.root).as_posix()
        name = posixpath.normpath(posixpath.join(folder, written))
        if name == ".." or name.startswith("../"):
            return True
        rel = PurePosixPath(name)
        source_inside(ctx.root, rel, exists=ctx.view is None)
        return ctx.view is not None and not ctx.view.exists(rel)
    except (UxuiError, OSError, ValueError):  # no such file, or a name no file can have
        return True


def lost_links(facts: Sequence[Fact], ctx: CheckContext) -> tuple[int, ...]:
    """Lines with a relative link or resource whose file is not in the project (module text); none under `<base href>`."""
    elements = [(el, dict(el.attributes)) for el in facts if isinstance(el, ElementFact)]
    if any(el.tag == _BASE and "href" in a for el, a in elements):
        return ()
    lines: set[int] = set()
    seen: dict[str, bool] = {}
    for el, a in elements:
        links = [a[k] or "" for k in _LINKS if k in a]
        links += [item.split()[0] for item in (a.get("srcset") or "").split(",") if item.strip()]
        for link in links:
            if HOLE not in link and link not in seen:
                seen[link] = _lost(link.strip(), ctx)
            if seen.get(link):
                lines.add(el.line)
    return tuple(sorted(lines))


# Story 6.3: an HTML document Check: not run on the `element` facts of JSX.
CHECK = CheckDecl(HTML_CHECK_ID, (HTML_RULE_ID, MODE_RULE_ID), frozenset({ELEMENT}), html_document_issues,
                  adapters=frozenset({HTML_ADAPTER}))
