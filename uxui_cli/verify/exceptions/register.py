"""The exception register `verify` owns (Story 6.9; FR-25; AD-5, AD-10; Rules EXC-002, EXC-003).

Two entry forms, both with the alpha.1 fields `id`, `ruleId`, `reason`, `owner`, `reviewer` (not the owner), `expires`,
`mitigation`:
- alpha.1 `{file, property, value}` (`ticket` optional): accepts the raw-length Issues of that CSS declaration, as
  alpha.1 did;
- scoped `{checkId, glob, ticket, value?}`: accepts the Issues of that Check and Rule on files matching `glob`, and
  only those naming one of `value` (a string or a list) when the Check reads raw values (`css-design-values`).

`load_register` stops the run with `EXCEPTION_INVALID` (ERROR, exit 2; Envelope `invalidException` `{id, condition}`)
on the first entry breaking a condition: a Rule of the mandatory floor (`rules.mandatory_floor` of the opened Runtime's
Rule index: `SEC-*`, every `A11Y-*`, every Rule with a WCAG mapping), a Rule no Check declares, a missing field, the
reviewer as owner, `expires` more than `EXCEPTION_MAX_DAYS` after the run date, a scoped entry without `checkId`,
`ticket` or (raw-value Check) `value`, a `glob` matching every File UI of one App scope, an alpha.1 `file` outside the
checked roots. An entry past its `expires` is not applied: `apply.expired_issues` (`EXCEPTION_EXPIRED`, FAIL).
"""
from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Any

from ...config import path_matches
from ...kernel import InvalidError, same_person
from ...rules import mandatory_floor
from ..checks import CSS_CHECK_ID, SWEEP_CHECK_ID
from ..css_literals import canonical_literal

EXCEPTION_INVALID = "EXCEPTION_INVALID"
EXCEPTION_EXPIRED = "EXCEPTION_EXPIRED"
# Rule EXC-002 (an exception has a deadline and is re-reviewed) and FR-25: an entry expires at most one year after the
# run date; a later `expires` (e.g. alpha.1 fixtures' 2099) is EXCEPTION_INVALID. Applies to both entry forms.
EXCEPTION_MAX_DAYS = 365
INVALID_EXCEPTION_FIELD = "invalidException"  # Envelope field of an EXCEPTION_INVALID run: {id, condition}
BASE_FIELDS = ("id", "ruleId", "reason", "owner", "reviewer", "expires", "mitigation")
LEGACY_FIELDS = (*BASE_FIELDS, "file", "property", "value")
SCOPED_FIELDS = (*BASE_FIELDS, "checkId", "glob", "ticket")
TICKET, VALUE, GLOB, FILE = "ticket", "value", "glob", "file"
# Checks whose Issues name a raw value: a scoped entry for them must list the values it accepts (`value`).
VALUE_SCOPED_CHECKS = frozenset({CSS_CHECK_ID, SWEEP_CHECK_ID})  # Story 6.9b: the sweep too


@dataclass(frozen=True)
class ExceptionEntry:
    id: str
    rule_id: str
    expires: date
    file: str | None = None  # alpha.1 form
    prop: str | None = None  # alpha.1 `property`
    legacy_value: str | None = None
    check_id: str | None = None  # scoped form (`checkId`, `glob`, canonical `value`s; None: every value)
    glob: str | None = None
    values: frozenset[str] | None = None
    ticket: str | None = None  # EXC-002 tracking reference (required on scoped form, optional on legacy)

    @property
    def legacy(self) -> bool:
        return self.file is not None


@dataclass(frozen=True)
class Register:
    live: tuple[ExceptionEntry, ...] = ()
    expired: tuple[ExceptionEntry, ...] = ()


@dataclass(frozen=True)
class RegisterContext:
    """What validation reads: the opened Runtime's Rule index, the Check -> Rule IDs map (`VERIFY_CHECKS`), the run
    date, the File UI of each App scope in scope, and whether an alpha.1 `file` is a checked file."""

    rule_index: Mapping[str, Any]
    check_rules: Mapping[str, Sequence[str]]
    today: date
    app_scope_files: Mapping[str, Sequence[str]]
    file_ok: Callable[[str], bool]
    # Story 6.9b: swept files by group (`suffix-.ts`, `app-scope-web`), computed on the whole candidate set.
    swept_groups: Mapping[str, Sequence[str]] = field(default_factory=dict)


def _invalid(entry_id: Any, condition: str) -> InvalidError:
    eid = entry_id if isinstance(entry_id, str) else None
    return InvalidError(f"Invalid exception {eid}: {condition}", reason_code=EXCEPTION_INVALID,
                        fields={INVALID_EXCEPTION_FIELD: {"id": eid, "condition": condition}})


def _text(e: Mapping[str, Any], key: str) -> bool:
    return isinstance(e.get(key), str) and bool(e[key].strip())


def _values(raw: Any, eid: str) -> frozenset[str]:
    items = [raw] if isinstance(raw, str) else raw
    if not isinstance(items, list) or not items or not all(isinstance(v, str) and v.strip() for v in items):
        raise _invalid(eid, "value-not-a-string-or-list")
    return frozenset(canonical_literal(v) for v in items)


def _form(e: Any) -> tuple[str, tuple[str, ...]]:
    if not isinstance(e, dict):
        raise _invalid(None, "entry-not-an-object")
    if GLOB in e and FILE in e:
        raise _invalid(e.get("id"), "file-and-glob")
    if GLOB in e:
        return GLOB, SCOPED_FIELDS
    if FILE in e:
        return FILE, LEGACY_FIELDS
    raise _invalid(e.get("id"), "missing-file-or-glob")


def _check_fields(e: dict[str, Any], form: str, fields: tuple[str, ...]) -> None:
    eid = e.get("id")
    for key in fields:
        if not _text(e, key):
            # Scoped form: `checkId` and `ticket` are what make a glob entry reviewable (EXC-002 tracking).
            raise _invalid(eid, f"glob-without-{key}" if form == GLOB and key in ("checkId", TICKET) else
                           f"missing-{key}")
    allowed = {*fields, TICKET, *((VALUE,) if form == GLOB else ())}
    unknown = sorted(set(e) - allowed)
    if unknown:
        raise _invalid(eid, "unknown-field-" + unknown[0])
    if TICKET in e and not _text(e, TICKET):
        raise _invalid(eid, "missing-ticket")


def _expires(e: dict[str, Any], today: date) -> date:
    try:
        expires = date.fromisoformat(e["expires"])
    except ValueError:
        raise _invalid(e["id"], "expires-not-a-date") from None
    if expires > today + timedelta(days=EXCEPTION_MAX_DAYS):
        raise _invalid(e["id"], f"expires-beyond-{EXCEPTION_MAX_DAYS}-days")
    return expires


def _entry(e: Any, ctx: RegisterContext, floor: frozenset[str], checked_rules: frozenset[str]) -> ExceptionEntry:
    form, fields = _form(e)
    _check_fields(e, form, fields)
    eid, rule = e["id"], e["ruleId"]
    if same_person(e["owner"], e["reviewer"]):
        raise _invalid(eid, "reviewer-is-owner")
    if rule in floor:
        raise _invalid(eid, "rule-in-mandatory-floor")
    if rule not in checked_rules:
        raise _invalid(eid, "rule-without-check")
    expires = _expires(e, ctx.today)
    if form == FILE:
        if not ctx.file_ok(e[FILE]):
            raise _invalid(eid, "file-outside-source-roots")
        return ExceptionEntry(eid, rule, expires, file=e[FILE], prop=e["property"], legacy_value=e[VALUE],
                              ticket=e.get(TICKET))
    check = e["checkId"]
    if rule not in ctx.check_rules.get(check, ()):
        raise _invalid(eid, "check-not-for-rule")
    if check in VALUE_SCOPED_CHECKS and VALUE not in e:
        raise _invalid(eid, "glob-without-value")
    values = _values(e[VALUE], eid) if VALUE in e else None
    for name, files in ctx.app_scope_files.items():
        if files and all(path_matches(f, e[GLOB]) for f in files):
            raise _invalid(eid, "glob-matches-every-file-ui-of-app-scope-" + name)
    for group, files in ctx.swept_groups.items() if check == SWEEP_CHECK_ID else ():
        if files and all(path_matches(f, e[GLOB]) for f in files):
            raise _invalid(eid, "glob-matches-every-swept-file-of-" + group)  # Story 6.9b
    return ExceptionEntry(eid, rule, expires, check_id=check, glob=e[GLOB], values=values, ticket=e.get(TICKET))


def load_register(raw: Sequence[Any], ctx: RegisterContext) -> Register:
    """Live and expired entries of the register, or `EXCEPTION_INVALID` on the first entry breaking a condition."""
    floor = mandatory_floor(ctx.rule_index)
    checked_rules = frozenset(r for rules in ctx.check_rules.values() for r in rules)
    entries: list[ExceptionEntry] = []
    seen: set[str] = set()
    for e in raw:
        entry = _entry(e, ctx, floor, checked_rules)
        if entry.id in seen:
            raise _invalid(entry.id, "duplicate-id")
        seen.add(entry.id)
        entries.append(entry)
    return Register(live=tuple(x for x in entries if x.expires >= ctx.today),
                    expired=tuple(x for x in entries if x.expires < ctx.today))
