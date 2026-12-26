"""IDs of one HTML page and what names them (plan alpha.13, 1b, 1c): the one decision of the Check `html-document` and of the
HTML adapter, which counts what the page does not let it decide. Pure.

- An ID used twice, outside `<template>` and `<ng-template>` (their content is no part of the page until a script copies it).
- An ID reference (`for`, `aria-describedby`, `aria-labelledby`, `aria-controls`) and a link `#…` to an ID that is not in
  the page. Only for a whole page (it has `<html>`), without `<base href>`: a part of a page is put where the ID may be.

A `Finding` the page cannot decide (`undecided`) is no Issue: the file is partly checked. That is an ID on both sides of a
branch (`{% if %}`, `@if`, `*ngIf`, `v-if`, `x-if`), and a missing ID in a page where a mark or a binding writes content or
an ID.
"""
from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass
from urllib.parse import unquote

from .facts import ElementFact

ID_REFERENCE_ATTRS = ("for", "aria-describedby", "aria-labelledby", "aria-controls")
TEMPLATE_TAGS = frozenset({"template", "ng-template"})
# Attributes that show an element only sometimes (Angular, Vue, Alpine; lower case, as `html.parser` gives them).
BRANCH_ATTRS = frozenset({"*ngif", "*ngswitchcase", "*ngswitchdefault", "v-if", "v-else", "v-else-if", "x-if"})
# Attributes that write an ID when the page runs.
BOUND_IDS = frozenset({"[id]", "[attr.id]", ":id", "v-bind:id", "x-bind:id"})
# Angular control flow in the text of a page: `@if (a) {`, `} @else {`.
BRANCH_TEXT = re.compile(r"@(?:if|else|switch|case|default)\b[^{}<>@]{0,200}\{")
UNDECIDED = "{}: not decided, the page writes or chooses content when it runs (partly checked)"
# `#` and `#top` are the start of the page; `#/a`, `#!a` are routes of a script; `#:~:text=` is a text fragment.
_NO_ANCHOR = ("/", "!", ":~:")
_PAGE_TOP = "top"
_HTML, _BASE = "html", "base"

DUPLICATE, REFERENCE = "duplicate", "reference"


@dataclass(frozen=True)
class Finding:
    kind: str
    message: str
    element: ElementFact


def in_template(elements: Sequence[ElementFact]) -> frozenset[int]:
    """The `elementId`s inside a `<template>` (a parent comes before what is in it)."""
    inside: set[int] = set()
    tags = {el.element_id: el.tag for el in elements}
    for el in elements:
        if el.parent_id is not None and (el.parent_id in inside or tags.get(el.parent_id) in TEMPLATE_TAGS):
            inside.add(el.element_id)
    return frozenset(inside)


def _anchor(link: str) -> str | None:
    """The ID a link inside the page points at, None when it points at none."""
    name = link[1:] if link.startswith("#") else ""
    return None if not name or name.lower() == _PAGE_TOP or name.startswith(_NO_ANCHOR) else name


def id_findings(elements: Sequence[ElementFact], hole: str) -> list[Finding]:
    """The findings of one page in source order, duplicates first; `hole`: what a mark that writes a value was read as (a
    name with one is not known, so nothing is said of it)."""
    hidden = in_template(elements)
    attributes = [(el, dict(el.attributes)) for el in elements]
    out: list[Finding] = []
    seen: set[str] = set()
    known: set[str] = set()
    for el, a in attributes:
        value = a.get("id")
        if value and hole not in value:
            known.add(value)
            if el.element_id not in hidden:
                if value in seen:
                    out.append(Finding(DUPLICATE, "Duplicate ID " + value, el))
                seen.add(value)
        if el.tag == "a" and a.get("name"):
            known.add(str(a["name"]))
    if not any(el.tag == _HTML for el in elements) or any(el.tag == _BASE and "href" in a for el, a in attributes):
        return out
    told: set[str] = set()
    for el, a in attributes:
        if el.element_id in hidden:
            continue
        for name in ID_REFERENCE_ATTRS:
            for ref in (a.get(name) or "").split():
                if ref not in known and ref not in told and hole not in ref:
                    told.add(ref)
                    out.append(Finding(REFERENCE, "Missing ID reference " + ref, el))
        link = a.get("href") or ""
        anchor = _anchor(link)
        if anchor is not None and hole not in link and anchor not in known and unquote(anchor) not in known:
            out.append(Finding(REFERENCE, "Missing anchor " + link, el))
    return out


def undecided(findings: Sequence[Finding], branched: bool, written: bool) -> list[Finding]:
    """The findings the page cannot decide: `branched`, it chooses between contents; `written`: it writes content or IDs."""
    return [f for f in findings if (branched if f.kind == DUPLICATE else written)]
