"""Feedback on alpha.10, points 13 and 14: sizes that are no style, spread constants, and where a partial file stopped."""
from __future__ import annotations

from pathlib import Path

import pytest

from tests.test_verify_jsx_run import _partial, _project, _verify, enterprise  # noqa: F401  (module fixture)
from uxui_cli.config import DEFAULT_STRUCTURAL_VALUES
from uxui_cli.verify import structural_keys
from uxui_cli.verify.sweep import js_sweep


@pytest.mark.parametrize("code", [
    "const viewport = { width: 1440, height: 900 };",
    "const size = (s) => ({ width: s.width });",
    "const seen = { height: Math.round(box.height) };",
    "const next = { width: a.width - 8, height: 3 };",
    'const s = { fontSize: "max(16px, var(--ds-component-input-font-size))" };',
])
def test_a_size_that_is_no_style_is_no_issue(code: str) -> None:
    sweep = js_sweep(code, "a.ts", structural_keys(DEFAULT_STRUCTURAL_VALUES))
    assert [h.literal for h in sweep.hits] == [] and len(sweep.unanalyzed) == 0


@pytest.mark.parametrize("code", [
    "const cardStyle = { width: 312 };",
    "const a = { width: 312 }; const b = <div style={a} />;",
    "const a: CSSProperties = { width: 312 };",
    'const a = { width: "312px" };',
    "Object.assign(el.style, { width: 312 });",
    "const a = <motion.div animate={{ height: 312 }} />;",
])
def test_a_size_that_is_a_style_stays_an_issue(code: str) -> None:
    assert js_sweep(code, "a.tsx", structural_keys(DEFAULT_STRUCTURAL_VALUES)).hits


def test_a_spread_of_a_constant_is_read(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    code = 'const props = { 'aria-expanded': true, id: "menu" };\nexport const A = () => <div {...props}>a</div>;\n'
    env, _ = _verify(_project(enterprise, tmp_path, {"src/a.tsx": code}))
    assert "src/a.tsx" not in _partial(env)


def test_a_partial_file_names_the_lines(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    code = "export const A = ({ look }) => (\n  <div className={look()}>a</div>\n);\n"
    env, _ = _verify(_project(enterprise, tmp_path, {"src/a.tsx": code}))
    assert _partial(env)["src/a.tsx"]["lines"] == [2]
