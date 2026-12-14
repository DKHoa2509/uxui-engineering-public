"""Documentation checks of Verify gói: Markdown anchors and links, HTML anchors, SVG assets.

Moved from alpha.1 `tools/verify.py` (`slug`, `md_parts`, `check_link`, `docs`; Story 1.2c). Error text
is unchanged; errors are `UxuiError` subclasses (`InvalidError`, path errors of `kernel.source_inside`).
"""
from __future__ import annotations

import re
import unicodedata
from collections import Counter
from pathlib import Path
from urllib.parse import unquote, urlsplit

from markdown_it import MarkdownIt

from uxui_cli.frameworkdata import is_built_payload_path
from uxui_cli.kernel import InvalidError, html_ids, list_files, read_text, require, source_inside

from .svg_check import check_svg

MD = MarkdownIt("commonmark", {"html": False})
SAFE_LINK_SCHEMES = ("https", "http", "mailto")
# Generated/installed vendor directories and historical evidence are not active docs.
NON_DOC_DIRS = ("verification", "vendor", "archive", "evidence")
_FULL_REFERENCE_RE = re.compile(r"\[[^\]\n]+\]\[([^\]\n]+)\]")


def slug(text: str) -> str:
    """GitHub-style heading slug for the supported Markdown subset. Keeps Unicode and hyphens."""
    text = unicodedata.normalize("NFC", text.lower()).strip()
    return "".join(ch if ch != " " else "-" for ch in text if ch in "-_ " or unicodedata.category(ch)[0] in ("L", "N", "M"))


def md_parts(path: Path) -> tuple[set[str], list[str]]:
    """(heading anchors, link targets) of a Markdown file."""
    env: dict = {}
    tokens = MD.parse(read_text(path), env)
    anchors: set[str] = set()
    counter: Counter[str] = Counter()
    links: list[str] = []
    for i, t in enumerate(tokens):
        if t.type == "heading_open" and i + 1 < len(tokens):
            text = "".join(x.content if x.type in ("text", "code_inline") else "" for x in (tokens[i + 1].children or []))
            s = slug(text)
            n = counter[s]
            counter[s] += 1
            anchors.add(s if not n else f"{s}-{n}")
        if t.type == "inline":
            for child in t.children or []:
                if child.type in ("link_open", "image"):
                    links.append(child.attrGet("href") or child.attrGet("src"))
    # Unresolved explicit full reference links do not become link nodes. Detect them
    # outside code spans/fences; collapsed/shortcut links not promised by this guard.
    for t in tokens:
        if t.type == "inline":
            text = "".join(x.content if x.type == "text" else " " for x in t.children or [])
            for m in _FULL_REFERENCE_RE.finditer(text):
                label = " ".join(m[1].split()).upper()
                require(label in env.get("references", {}), "Unresolved Markdown reference " + m[0] + " in " + path.name)
    return anchors, links


def check_link(root: Path, source: Path, target: str) -> str:
    """'external' or 'local'; a local link must stay inside `root` and its fragment must exist."""
    sp = urlsplit(target)
    if sp.scheme or sp.netloc:
        require(sp.scheme in SAFE_LINK_SCHEMES, "Unsafe link scheme " + target)
        return "external"
    raw = unquote(sp.path)
    if raw:
        require(not raw.startswith("/") and "\\" not in raw, "Absolute local link")
        p = (source.parent / raw).resolve()
        require(p.is_relative_to(root), "Link escapes package " + target)
        source_inside(root, p.relative_to(root).as_posix())  # POSIX in the message on every OS
    else:
        p = source
    frag = unquote(sp.fragment)
    if frag:
        if p.suffix == ".md":
            require(frag in md_parts(p)[0], "Missing Markdown anchor " + target)
        elif p.suffix == ".html":
            require(frag in html_ids(read_text(p)), "Missing HTML anchor " + target)
        else:
            raise InvalidError("Unsupported local fragment target " + target)
    return "local"


def check_docs(root: Path) -> dict[str, int]:
    """Check every active Markdown file's links and every SVG asset; counts per kind."""
    counts: Counter[str] = Counter()
    for p in list_files(root):
        parts = p.relative_to(root).parts
        # The built payload (`uxui_cli/_data`, Story 1.6a) copies docs already counted at their source.
        if any(x in NON_DOC_DIRS for x in parts) or is_built_payload_path(p.relative_to(root).as_posix()):
            continue
        if p.suffix == ".md":
            counts["markdown"] += 1
            for link in md_parts(p)[1]:
                counts[check_link(root, p, link)] += 1
        elif p.suffix == ".svg":
            check_svg(p)
            counts["svg"] += 1
    return dict(counts)
