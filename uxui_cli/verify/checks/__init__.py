"""The Checks of `verify` (Story 6.1, AD-10; replaces the Story 3.6 table of `checks.py`).

Each Check declares itself in its own module (`CHECK`: ID, Rule IDs, fact kinds, layer); `VERIFY_CHECKS` only lists
those modules' declarations, so the Check -> Rule mapping has one source. A Check runs on a file when the file's
Source adapter emits a fact kind it declares, and only when every Rule ID it declares is in the opened Runtime's Rule
index; else it is `NOT_RUN` with `RULE_NOT_IN_RUNTIME` (`check` level) and the other Checks still run.

verify does not depend on the Profile (AD-9): every `static` Check runs on every repo, whatever `profiles` the config
declares; no Profile puts a Check into `checksNotApplicable` or `checksDisabled`.
"""
from __future__ import annotations

from collections.abc import Collection, Iterable, Mapping, Sequence
from typing import Any

from ..adapters import ADAPTER_BY_SUFFIX, FACT_KINDS_BY_SUFFIX
from ..engine import CheckOutcome
from ..facts import SourceFacts
from . import click_non_interactive, css_design_values, html_document, img_alt
from . import raw_literal_sweep
from . import field_border  # feedback on alpha.11
from . import class_contrast, declaration_contrast  # Story 7.3b
from . import control_name, hover_action, select_appearance, viewport_height  # feedback on alpha.10
from .class_contrast import CLASS_CONTRAST_CHECK_ID
from .click_non_interactive import CLICK_CHECK_ID
from .css_design_values import (CSS_CHECK_ID, DESIGN_RULE_ID, LITERAL_FIELD, css_design_value_issues, css_issues,
                                token_walk)
from .declaration import STATIC_TIER, CheckContext, CheckDecl
from .declaration_contrast import DECLARATION_CONTRAST_CHECK_ID
from .contrast_use import rule_places
from .html_document import HTML_CHECK_ID, HTML_RULE_ID, lost_links
from .img_alt import IMG_ALT_CHECK_ID
from .raw_literal_sweep import (MATCH_RULE_FIELD, SWEEP_CHECK_ID, SweepFact, approved_tokens,  # Story 6.9b
                                sweep_issues)

RULE_NOT_IN_RUNTIME = "RULE_NOT_IN_RUNTIME"

# The registry: each entry is declared in its Check's module. Tests replace it (`verify.checks.VERIFY_CHECKS`) to add
# a Check; no CLI flag or config key does.
VERIFY_CHECKS: tuple[CheckDecl, ...] = (
    css_design_values.CHECK,  # raw colour and length literals, unknown tokens, unsupported at-rules (FND-001)
    html_document.CHECK,  # IDs, references and anchors of HTML (A11Y-005), modes of a scope (FND-007)
    img_alt.CHECK,  # Story 6.5: `<img>` without `alt`, HTML and JSX/TSX (A11Y-005)
    click_non_interactive.CHECK,  # Story 6.5: click handler on a non-interactive element, HTML and JSX/TSX (A11Y-005)
    raw_literal_sweep.CHECK,  # Story 6.9b: raw literals in every git-listed code and style file (FND-001)
    class_contrast.CHECK,  # Story 7.3b: text and background color classes of one element (A11Y-001)
    declaration_contrast.CHECK,  # Story 7.3b: `color` and `background-color` of one CSS rule (A11Y-001)
    viewport_height.CHECK,  # `100vh` without `100dvh`/`100svh` (RSP-003)
    select_appearance.CHECK,  # a styled `select` without `appearance: none` (CMP-004)
    field_border.CHECK,  # a field with the divider color as its border (FND-003)
    control_name.CHECK,  # a button or link without a name (A11Y-005)
    hover_action.CHECK,  # an action shown only on hover (A11Y-002)
)
# Story 7.3b: the per-use contrast Checks (`UseContrast` gives them the token colors of each App scope).
USE_CONTRAST_CHECK_IDS = (CLASS_CONTRAST_CHECK_ID, DECLARATION_CONTRAST_CHECK_ID)
# Fact kinds of each Source adapter by name (the `filesByAdapter` keys).
_KINDS_BY_ADAPTER: Mapping[str, frozenset[str]] = {
    name: FACT_KINDS_BY_SUFFIX[suffix] for suffix, name in ADAPTER_BY_SUFFIX.items()}


def registry() -> tuple[CheckDecl, ...]:
    """The Checks in force (read at call time, so a test that replaces `VERIFY_CHECKS` is seen)."""
    return VERIFY_CHECKS


def runtime_rule_ids(rule_index: Mapping[str, Any]) -> frozenset[str]:
    """Rule IDs of an opened Runtime's Rule index."""
    return frozenset(r["id"] for r in rule_index.get("rules", []))


def runnable_checks(rule_ids: Collection[str]) -> tuple[tuple[CheckDecl, ...], list[CheckOutcome]]:
    """(`static` Checks whose every Rule ID is in `rule_ids`, `NOT_RUN` outcome of each other `static` Check)."""
    runnable: list[CheckDecl] = []
    not_run: list[CheckOutcome] = []
    for check in registry():
        if check.tier != STATIC_TIER:
            continue
        if all(rid in rule_ids for rid in check.rule_ids):
            runnable.append(check)
        else:
            not_run.append(CheckOutcome(check.check_id, ran=False, reason_code=RULE_NOT_IN_RUNTIME))
    return tuple(runnable), not_run


def run_checks(source: SourceFacts, adapter_kinds: Collection[str], checks: Iterable[CheckDecl],
               ctx: CheckContext) -> list[dict[str, Any]]:
    """Issues of one file: each Check whose fact kinds the file's adapter emits, given only those facts."""
    issues: list[dict[str, Any]] = []
    adapter = _adapter_of(source.file)
    for check in checks:
        if check.fact_kinds & frozenset(adapter_kinds) and check.applies_to(adapter):
            issues.extend(_once(check.run(source.of_kinds(check.fact_kinds), source.diagnostics, ctx)))
    return issues


def _once(issues: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
    """A class of a constant is a fact of each element that uses it: what is wrong with it is said once, where it is
    written."""
    return list({repr(sorted(i.items())): i for i in issues}.values())


def _adapter_of(rel: str) -> str | None:
    dot = rel.rfind(".")
    return ADAPTER_BY_SUFFIX.get(rel[dot:].lower()) if dot >= 0 else None


def files_by_adapter(files: Iterable[str]) -> dict[str, list[str]]:
    """`filesByAdapter`: checked files per Source adapter, every adapter present (empty when none ran)."""
    out: dict[str, list[str]] = {name: [] for name in ADAPTER_BY_SUFFIX.values()}
    for rel in files:
        adapter = _adapter_of(rel)
        if adapter is not None:
            out[adapter].append(rel)
    return out


def checks_run(by_adapter: Mapping[str, Sequence[str]], not_run: Collection[str] = ()) -> list[str]:
    """`checksRun`: every `static` Check that ran (not in `not_run`) on at least one file whose Source adapter emits
    a fact kind it declares and that the Check applies to (`CheckDecl.adapters`)."""
    used = [name for name, files in by_adapter.items() if files]
    return [c.check_id for c in registry()
            if c.tier == STATIC_TIER and c.check_id not in not_run
            and any(c.applies_to(name) and c.fact_kinds & _KINDS_BY_ADAPTER.get(name, frozenset()) for name in used)]


def rules_not_statically_checked(rule_index: Mapping[str, Any]) -> int:
    """Number of Rules in the Runtime's Rule index that no `static` Check of the registry declares."""
    declared = {rid for c in registry() if c.tier == STATIC_TIER for rid in c.rule_ids}
    return len(runtime_rule_ids(rule_index) - declared)


__all__ = [
    "MATCH_RULE_FIELD",
    "SWEEP_CHECK_ID",
    "SweepFact",
    "approved_tokens",
    "sweep_issues",
    "CLASS_CONTRAST_CHECK_ID",
    "CLICK_CHECK_ID",
    "CSS_CHECK_ID",
    "CheckContext",
    "CheckDecl",
    "DECLARATION_CONTRAST_CHECK_ID",
    "DESIGN_RULE_ID",
    "LITERAL_FIELD",
    "HTML_CHECK_ID",
    "HTML_RULE_ID",
    "IMG_ALT_CHECK_ID",
    "RULE_NOT_IN_RUNTIME",
    "STATIC_TIER",
    "USE_CONTRAST_CHECK_IDS",
    "VERIFY_CHECKS",
    "checks_run",
    "css_design_value_issues",
    "css_issues",
    "files_by_adapter",
    "registry",
    "rule_places",
    "rules_not_statically_checked",
    "run_checks",
    "runnable_checks",
    "runtime_rule_ids",
    "token_walk",
]
