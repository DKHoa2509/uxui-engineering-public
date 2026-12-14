"""Check `html-document` (A11Y-005): IDs, ID references, links and resources, inline handlers/CSS/scripts, mode
tuples of one HTML document. Story 6.5 moved image alt to the Check `img-alt` (HTML and JSX/TSX), message unchanged.

Moved from alpha.1 `tools/lint_consumer.py` (`HTML` and the HTML branch of `scan`, Story 3.1) with its messages
unchanged. Story 6.1 (AD-10): it consumes the `element` facts of the HTML Source adapter, never the HTML text. Every
Issue reports on one element fact (its `snippet`, line and column); a missing ID reference reports on the first
element that names the ID. Order as before: findings per element in source order, then missing ID references, mode
values, links. A link target is resolved against the file's path and must exist (on disk, or in the index of a
`--scope staged` run, review H-5); the target is never read.
"""
from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlsplit

from ...kernel import UxuiError, require, source_inside
from ..adapters import HTML_ADAPTER
from ..facts import ELEMENT, Diagnostic, ElementFact, Fact
from ..fingerprint import CHECK_ID_FIELD, SNIPPET_FIELD
from ..index_view import MISSING_PATH, MISSING_PATH_MESSAGE, IndexView
from .declaration import CheckContext, CheckDecl

# Attributes whose value lists IDs that must exist in the same document.
ID_REFERENCE_ATTRS = ("for", "aria-describedby", "aria-labelledby", "aria-controls")
MODE_ATTRS = (("data-theme", "themes"), ("data-density", "densities"), ("data-brand", "brands"))
SCOPE_TUPLE = ("data-brand", "data-theme", "data-density")
# Link schemes that never point at a resource.
INERT_SCHEMES = ("mailto:", "tel:")
HTML_RULE_ID = "A11Y-005"
HTML_CHECK_ID = "html-document"


def _element_findings(el: ElementFact, a: dict[str, Any], ids: set[str | None]) -> list[str]:
    found: list[str] = []
    if "id" in a and a["id"] in ids:
        # A valueless duplicate `id` raises TypeError here, as in alpha.1 (a defect of the run: INTERNAL_ERROR).
        found.append("Duplicate ID " + a["id"])
    if any(k.startswith("on") for k in a):
        found.append("Inline event handler unsupported")
    if "style" in a or el.tag == "style":
        found.append("Inline CSS unsupported; external authored CSS required")
    if el.tag == "script" and not a.get("src"):
        found.append("Inline script unsupported")
    if any(k in a for k in SCOPE_TUPLE) and not all(k in a for k in SCOPE_TUPLE):
        found.append("Scope requires complete brand/theme/density tuple")
    return found


def html_document_issues(facts: Sequence[Fact], diagnostics: Sequence[Diagnostic],
                         ctx: CheckContext) -> list[dict[str, Any]]:
    """Issues of one HTML document's `element` facts."""
    found: list[tuple[str, ElementFact]] = []
    ids: set[str | None] = set()
    references: list[tuple[str, ElementFact]] = []
    links: list[tuple[str, ElementFact]] = []
    elements = [(el, dict(el.attributes)) for el in facts if isinstance(el, ElementFact)]
    for el, a in elements:
        # dict(): the last duplicate attribute wins, exactly as alpha.1 read it (`kernel.HtmlIdCollector`).
        found.extend((message, el) for message in _element_findings(el, a, ids))
        if "id" in a:
            ids.add(a["id"])
        for k in ID_REFERENCE_ATTRS:
            if k in a:
                references.extend((ref, el) for ref in a[k].split())
        for k in ("src", "href"):
            if k in a:
                links.append((a[k], el))
        if "srcset" in a:
            links.extend((item.strip().split()[0], el) for item in a["srcset"].split(",") if item.strip())
    missing: set[str] = set()
    for ref, el in references:
        if ref not in ids and ref not in missing:
            missing.add(ref)
            found.append(("Missing ID reference " + ref, el))
    for el, a in elements:
        if any(k in a for k, _axis in MODE_ATTRS):
            for att, axis in MODE_ATTRS:
                if a.get(att) not in ctx.modes[axis]:
                    found.append(("HTML mode not declared: " + str(a.get(att)), el))
    for link, el in links:
        message = _link_issue(ctx.root, ctx.path, link, ids, ctx.view)
        if message is not None:
            found.append((message, el))
    return [{"file": el.file, "line": el.line, "column": el.column, "ruleId": HTML_RULE_ID, "message": message,
             CHECK_ID_FIELD: HTML_CHECK_ID, SNIPPET_FIELD: el.snippet} for message, el in found]


def _link_issue(root: Path, file: Path, link: str, ids: set[str | None], view: IndexView | None) -> str | None:
    if link.startswith("#"):
        return "Missing anchor " + link if link[1:] and link[1:] not in ids else None
    if link.startswith(INERT_SCHEMES):
        return None
    if ":" in link or link.startswith("//"):
        return "External/active resource unsupported: " + link
    target = (file.parent / unquote(urlsplit(link).path)).resolve()
    try:
        require(target.is_relative_to(root), "HTML path escapes root")
        source_inside(root, target.relative_to(root), exists=view is None)
    except (UxuiError, OSError) as e:
        if not isinstance(e, UxuiError) or e.reason_code != MISSING_PATH:
            return str(e)
    else:
        if view is None or view.exists(target.relative_to(root)):
            return None
    # Keep native paths for boundary and existence checks; emit the same project path in both scopes.
    return MISSING_PATH_MESSAGE.format(path=target.relative_to(root).as_posix())


# Story 6.3: an HTML document Check (IDs, links, inline CSS of a page): not run on the `element` facts of JSX.
CHECK = CheckDecl(HTML_CHECK_ID, (HTML_RULE_ID,), frozenset({ELEMENT}), html_document_issues,
                  adapters=frozenset({HTML_ADAPTER}))
