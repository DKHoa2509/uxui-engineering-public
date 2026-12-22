"""Where contrast was not evaluated, why and in which App scope (A6-T1; FR-57, FR-53; AD-5, AD-12, AD-14).

`Unevaluated` is one place a per-use contrast Check could not compute. The worker that read the file records it with
the file's App scope, so a `NOT_RUN` outcome belongs to that App scope alone. Envelope `contrastDiagnostics` lists those
places and, per App scope, what kept `token-contrast` from running: `{total, truncated, byCause, items}`. `total` and
`byCause` count every entry, `items` holds the first `CONTRAST_DIAGNOSTICS_LIMIT` in a fixed order. It names tokens
and roles, never the CSS text of the repo, and changes no status, Reason code, count or gap.
"""
from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

CONTRAST_DIAGNOSTICS_FIELD = "contrastDiagnostics"
# Report key of the per-use places (`UseContrast.report`).
USE_CONTRAST_PLACES = "useContrastPlaces"
# Items listed in one Envelope: enough to work through by hand; a monorepo with thousands of places keeps a readable
# Envelope, and `total` / `byCause` still say how many there are.
CONTRAST_DIAGNOSTICS_LIMIT = 200
TOKEN_UNRESOLVED = "TOKEN_UNRESOLVED"
TOKEN_ROLE_UNMAPPED = "TOKEN_ROLE_UNMAPPED"
TOKEN_THEME_UNDECLARED = "TOKEN_THEME_UNDECLARED"
# Causes of `token-contrast` entries (the per-use causes are in `contrast_value` and `checks.contrast_use`).
ROLE_UNMAPPED, THEME_UNDECLARED, UNRESOLVED_TOKEN = "role-unmapped", "theme-undeclared", "unresolved-token"
SOURCE_PARTLY_READ = "token-source-partly-read"  # Audit 2026-12-22 item 22


@dataclass(frozen=True)
class Unevaluated:
    """One place of a per-use contrast Check that was not evaluated. `themes`: those without a value (empty: all)."""

    app_scope: str
    check_id: str
    file: str
    line: int
    column: int
    cause: str
    themes: tuple[str, ...] = ()


def _item(app_scope: str, check_id: str, reason_code: str, cause: str, *, file: str | None = None,
          line: int | None = None, column: int | None = None, themes: Iterable[str] = (),
          subject: str | None = None) -> dict[str, Any]:
    return {"appScope": app_scope, "checkId": check_id, "reasonCode": reason_code, "cause": cause, "file": file,
            "line": line, "column": column, "themes": sorted(themes), "subject": subject}


def _place_items(places: Iterable[Unevaluated]) -> list[dict[str, Any]]:
    return [_item(p.app_scope, p.check_id, TOKEN_UNRESOLVED, p.cause, file=p.file, line=p.line, column=p.column,
                  themes=p.themes) for p in places]


def scope_items(check_id: str, app_scope: str, missing_roles: Sequence[str], undeclared: bool,
                unresolved: Iterable[tuple[str, Any]], unread: Iterable[Any] = ()) -> list[dict[str, Any]]:
    """Entries of `token-contrast` in one App scope; `unresolved`: (theme, resolved token without a color); `unread`:
    the parts of its token sources that were not read."""
    items = [_item(app_scope, check_id, TOKEN_ROLE_UNMAPPED, ROLE_UNMAPPED, subject=role) for role in missing_roles]
    if undeclared:
        items.append(_item(app_scope, check_id, TOKEN_THEME_UNDECLARED, THEME_UNDECLARED))
    items += [_item(app_scope, check_id, TOKEN_UNRESOLVED, UNRESOLVED_TOKEN, file=t.file, line=t.line, column=t.column,
                    themes=[theme], subject=t.name) for theme, t in unresolved]
    items += [_item(app_scope, check_id, TOKEN_UNRESOLVED, SOURCE_PARTLY_READ, file=u.file, line=u.line,
                    column=u.column) for u in unread]
    return items


def _order(i: Mapping[str, Any]) -> tuple[Any, ...]:
    return (i["appScope"], i["checkId"], i["file"] or "", i["line"] or 0, i["column"] or 0, i["cause"],
            i["subject"] or "", i["themes"])


def diagnostics_report(places: Iterable[Unevaluated], scope_entries: Iterable[Mapping[str, Any]] = ()
                         ) -> dict[str, Any]:
    """Envelope `contrastDiagnostics` (module text)."""
    items = sorted([*_place_items(places), *(dict(e) for e in scope_entries)], key=_order)
    causes = Counter((i["appScope"], i["checkId"], i["cause"]) for i in items)
    return {"total": len(items), "truncated": len(items) > CONTRAST_DIAGNOSTICS_LIMIT,
            "byCause": [{"appScope": s, "checkId": c, "cause": why, "count": n}
                        for (s, c, why), n in sorted(causes.items())],
            "items": items[:CONTRAST_DIAGNOSTICS_LIMIT]}
