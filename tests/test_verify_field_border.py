"""Feedback on alpha.11, point 47 (FND-003): the Check `field-border` and the note `dividerButtonBorders`."""
from __future__ import annotations

import time
from pathlib import Path
from typing import Any

import pytest

from tests.test_verify_jsx_run import _project, _verify, enterprise  # noqa: F401  (module fixture)
from uxui_cli.verify import VERIFY_CHECKS, CheckContext, css_facts

CHECK_ID, RULE_ID, NOTE = "field-border", "FND-003", "dividerButtonBorders"
D = "var(--ds-semantic-color-border-divider)"
C = "var(--ds-component-input-border)"
MAX_SECONDS = 5  # a quadratic reader needs minutes on these texts


class _Bridge:
    """The part of `ScopePalette` the Check reads: the roles of a bridged repo token."""

    def __init__(self, **roles: tuple[str, ...]) -> None:
        self._roles = {"--" + name: found for name, found in roles.items()}

    def roles(self, name: str) -> tuple[str, ...]:
        return self._roles.get(name, ())


def _lines(css: str, contrast: Any = None) -> list[int]:
    [check] = [c for c in VERIFY_CHECKS if c.check_id == CHECK_ID]
    source = css_facts(css, "a.css")
    issues = check.run(source.of_kinds(check.fact_kinds), source.diagnostics,
                       CheckContext(Path(), Path("a.css"), contrast=contrast))
    assert all((i["checkId"], i["ruleId"]) == (CHECK_ID, RULE_ID) and i["snippet"] for i in issues)
    return [i["line"] for i in issues]


@pytest.mark.parametrize("css", [
    f"input {{ border: 1px solid {D}; }}",
    f".f :is(input, textarea) {{ border-color: {D}; }}",
    "select { border: 1px solid var(--ds-component-card-border); }",
    "textarea { border: 1px solid var(--ds-component-table-divider); }",
    f"input[type=\"search\"] {{ border: 1px solid {D}; }}",
    f"input:not([type=\"checkbox\"]) {{ border: 1px solid {D}; }}",
    f"@media (min-width: 40rem) {{ input {{ border: 1px solid {D}; }} }}",
    f"input {{ border: 1px solid {D}; }} @media (pointer: coarse) {{ input {{ border-color: {C}; }} }}",
    f"input {{ border: 1px solid {D}; }} @media print {{ input {{ border: 0; }} }}",
    f"input {{ border: 1px solid {D}; }} input:focus {{ border-color: {C}; }}",  # only while it has the focus
    f"input {{ border: 1px solid {D}; }} .page input {{ border-color: {C}; }}",  # only on that page
    f"input, button {{ border: 0; }} .f input {{ border: 1px solid {D}; }}",  # a reset before it
    f"input {{ border-color: {C}; }} .f input {{ border-color: {D}; }}",
    f"input {{ border: 1px solid {D}; }} @layer base {{ .f input {{ border-color: {C}; }} }}",
    f".a {{ color: inherit; }} input {{ border: 1px solid {D}; border-radius: 0; }}",
])
def test_a_field_with_a_divider_edge_is_an_issue(css: str) -> None:
    assert _lines(css) == [1]


@pytest.mark.parametrize("css", [
    f"input {{ border-bottom: 1px solid {D}; }}",
    f"input {{ border: 0; border-bottom: 1px solid; border-color: {D}; }}",
    f"input {{ border-width: 0 0 1px; border-style: solid; border-color: {D}; }}",
    f"input {{ border-color: transparent transparent {D}; }}",
    f"input:disabled {{ border: 1px solid {D}; }}",
    f"input:read-only {{ border: 1px solid {D}; }}",
    f"textarea[readonly] {{ border: 1px solid {D}; }}",
    f"input[aria-disabled=\"true\"] {{ border: 1px solid {D}; }}",
    f"input[type=\"checkbox\"] {{ border: 1px solid {D}; }}",
    f"input[type=radio] {{ border: 1px solid {D}; }}",
    f"input::placeholder {{ border: 1px solid {D}; }}",
    f"input {{ border: 0; }} .f input {{ border-color: {D}; }}",
    f"input {{ border: 1px solid {D}; }} .f input {{ border: 0; }} input {{ border: none; }}",
    f"input {{ border: 1px solid {D}; }} input {{ border-color: {C}; }}",
    f"input {{ border: 1px solid {D}; border-color: {C}; }}",
    f".f input {{ border: 1px solid {D}; }} input {{ border-color: {C} !important; }}",
    f"input {{ border: 1px solid {D}; }} input:not([type=\"checkbox\"]) {{ border-color: {C}; }}",
    f"@layer base {{ .f input {{ border: 1px solid {D}; }} }} input {{ border-color: {C}; }}",
    f"@layer a {{ .f input {{ border: 1px solid {D}; }} }} @layer b {{ input {{ border-color: {C}; }} }}",
    f"@media print {{ input {{ border: 1px solid {D}; }} }}",
    f"@media (forced-colors: active) {{ input {{ border-color: {D}; }} }}",
    f".card {{ border: 1px solid {D}; }}",
    f".table td {{ border: 1px solid {D}; }}",
    f"button {{ border: 1px solid {D}; }}",  # the note only
    f"fieldset {{ border: 1px solid {D}; }}",
    f"input {{ border: 1px solid {C}; }}",
    f"input {{ border: 1px solid var(--line, {D}); }}",  # what `--line` holds is not known
])
def test_other_borders_are_no_issue(css: str) -> None:
    assert _lines(css) == []


def test_one_issue_per_selector() -> None:
    twice = f"input {{ border: 1px solid {D}; }}\n@media (min-width: 40rem) {{ input {{ border: 2px solid {D}; }} }}"
    assert _lines(twice) == [1]
    assert _lines(f"input {{ border: 1px solid {D}; }}\nselect {{ border: 1px solid {D}; }}") == [1, 2]


def test_a_bridged_token_counts_by_its_role() -> None:
    css = "input { border: 1px solid var(--line); }"
    assert _lines(css) == []
    assert _lines(css, _Bridge(line=("semantic.color.border.divider", "component.table.divider"))) == [1]
    # one token for both: `token-contrast` holds it to the 3:1 of a control
    assert _lines(css, _Bridge(line=("semantic.color.border.divider", "semantic.color.border.control"))) == []


@pytest.mark.parametrize("css", [
    "".join(f".f{i} input{{border:1px solid {D}}}" for i in range(3_000)),
    "".join(f".b{i}{{border:0}}.f{i} input{{border:1px solid {D}}}" for i in range(3_000)),
], ids=["fields", "other-rules"])
def test_a_long_file_is_read_in_linear_time(css: str) -> None:
    start = time.monotonic()
    assert len(_lines(css)) == 3_000
    assert time.monotonic() - start < MAX_SECONDS


def test_a_field_fails_the_run_and_a_button_is_a_note(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    buttons = "\n".join((f"button {{ border: 1px solid {D}; }}", f".btn-quiet {{ border-color: {D}; }}",
                         f"button.x {{ border-top: 1px solid {D}; }}", f".btn-a:disabled {{ border-color: {D}; }}",
                         f".btn-b {{ border: 1px solid {D}; border-color: {C}; }}", f".card {{ border-color: {D}; }}"))
    env, code = _verify(_project(enterprise, tmp_path / "note", {"src/x.css": buttons + "\n"}))
    assert (env["status"], code, env["issues"]) == ("PASS", 0, [])
    assert env["consistencySignals"][NOTE] == [
        {"appScope": env["consistencySignals"][NOTE][0]["appScope"], "file": "src/x.css", "count": 2, "lines": [1, 2]}]
    env, code = _verify(_project(enterprise, tmp_path / "issue", {"src/x.css": f"input {{ border: 1px solid {D}; }}\n"}))
    assert (env["status"], code) == ("FAIL", 1)
    assert [(i["checkId"], i["ruleId"], i["file"], i["line"]) for i in env["issues"]] == [
        (CHECK_ID, RULE_ID, "src/x.css", 1)]
    assert env["consistencySignals"][NOTE] == []
