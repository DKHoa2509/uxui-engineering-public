"""`appearance: none` of a `select`: which declarations take the browser's own drawing away, and on which screens. Pure.

Read by the Check `select-appearance` for the rules of its file, and by `project_css` for those of the other `.css` files of
the App scope (feedback on alpha.12, point 67): a reset in `base.css` counts for the `select` styled in `form.css`.
"""
from __future__ import annotations

import re
from collections.abc import Sequence

from .facts import DeclarationFact

SELECT_TAG = "select"
_APPEARANCE = frozenset({"appearance", "-webkit-appearance"})
_NATIVE = frozenset({"auto", "menulist", "initial", "unset", "revert", "revert-layer"})
_MEDIA = re.compile(r"@media\b\s*", re.IGNORECASE)
_EVERYWHERE = ("@supports", "@layer", "@utility")  # a browser without the feature draws as before, whatever the rule says
# Media conditions every phone and desktop browser meets in its usual mode.
_USUAL = frozenset({"screen", "all", "only screen", "not print", "(forced-colors:none)"})
_AND = re.compile(r"\band\b", re.IGNORECASE)


def removes_appearance(f: DeclarationFact) -> bool:
    """The declaration of a rule takes the browser's drawing away."""
    return (f.property in _APPEARANCE and f.value.strip().lower() not in _NATIVE and bool(f.context)
            and not f.context[-1].startswith("@"))


def _usual(query: str) -> bool:
    parts = [" ".join(p.split()).lower() for p in _AND.split(query)]
    return all((p.replace(" ", "") if p.startswith("(") else p) in _USUAL for p in parts)


def narrowing(context: Sequence[str]) -> frozenset[str]:
    """The at-rules of a `context` that leave some screens or places out: a declaration in one says nothing outside it."""
    out = set()
    for part in context:
        if not part.startswith("@") or part.lower().startswith(_EVERYWHERE):
            continue
        media = _MEDIA.match(part)
        if media is None or not any(_usual(q) for q in part[media.end():].split(",")):
            out.add(part)
    return frozenset(out)
