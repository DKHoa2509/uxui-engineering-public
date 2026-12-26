"""Story 6.5 (FR-22; AD-5, AD-10, AD-11): static accessibility on JSX elements (`img-alt`, `click-non-interactive`).

Fixtures: the staged Reference consumer `enterprise` (clean: `PASS`) with the AC's `.tsx` added (helpers of Story 6.3).
- AC 1: `<img src={a} />` gives exactly one `A11Y-005` Issue (file, line, column, checkId); `alt=""` none.
- AC 2: of `<div onClick>`, `<span onClick role="button" tabIndex={0} onKeyDown>`, `<button onClick>` only the `div`.
- AC 3: spread props and components give no Issue; a spread is counted (`CLASS_EXPRESSION_UNANALYZED`), so
  `<img {...props} />` is `PARTIAL`, never `PASS`; a component is not counted. Owner rule of the track: a `role` /
  `tabIndex` expression that decides the element is counted the same way (never a silent pass).
- AC 4: each Check declares its Rule ID and the fact kind `element` in its module and runs on HTML and JSX facts
  without reading the file.
"""
from __future__ import annotations

import ast
from pathlib import Path

import pytest

from tests.test_verify_jsx_run import CLASS_EXPRESSION_UNANALYZED, EXIT_OK, _partial, _project, _verify
from tests.test_verify_jsx_run import enterprise  # noqa: F401  (module fixture)
from uxui_cli.verify import VERIFY_CHECKS, CheckContext, html_facts, jsx_facts

ROOT = Path(__file__).resolve().parents[1]
CHECKS_DIR = ROOT / "uxui_cli" / "verify" / "checks"
A11Y_RULE = "A11Y-005"
IMG_CHECK = "img-alt"
CLICK_CHECK = "click-non-interactive"
AC1_TSX = ("export const A = ({ a, b }) => (\n"
           "  <main>\n"
           "    <img src={a} />\n"
           "    <img src={b} alt=\"\" />\n"
           "  </main>\n"
           ");\n")
AC2_TSX = ("export const B = ({ f, g }) => (\n"
           "  <main>\n"
           "    <div onClick={f}>x</div>\n"
           "    <span onClick={f} role=\"button\" tabIndex={0} onKeyDown={g}>y</span>\n"
           "    <button onClick={g}>z</button>\n"  # alpha.13: with `f` the button would give the div its keyboard way
           "  </main>\n"
           ");\n")
SPREAD_FIXTURES = {
    "img-spread": "export const C = (props) => <img {...props} />;\n",
    "div-spread-click": "export const C = ({ f, ...props }) => <div {...props} onClick={f} />;\n",
}
COMPONENT_TSX = "export const D = ({ f }) => <main><Image /><Card onClick={f} /></main>;\n"


def _a11y(env: dict) -> list[tuple]:
    return [(i["file"], i["line"], i["column"], i["ruleId"], i["checkId"]) for i in env["issues"]
            if i["checkId"] in (IMG_CHECK, CLICK_CHECK)]


def test_story_6_5_ac1_img_without_alt_gives_one_a11y_005(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    env, code = _verify(_project(enterprise, tmp_path, {"src/A.tsx": AC1_TSX}))
    assert (env["status"], code) == ("FAIL", 1)
    assert _a11y(env) == [("src/A.tsx", 3, 5, A11Y_RULE, IMG_CHECK)]
    assert [i["message"] for i in env["issues"]] == ["Missing image alt"]
    assert IMG_CHECK in env["checksRun"] and CLICK_CHECK in env["checksRun"]


def test_story_6_5_ac2_only_the_div_click_handler_is_an_issue(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    env, code = _verify(_project(enterprise, tmp_path, {"src/B.tsx": AC2_TSX}))
    assert (env["status"], code) == ("FAIL", 1)
    assert _a11y(env) == [("src/B.tsx", 3, 5, A11Y_RULE, CLICK_CHECK)]
    assert env["issues"][0]["snippet"] == "<div onClick={f}>"


@pytest.mark.parametrize("name", sorted(SPREAD_FIXTURES))
def test_story_6_5_ac3_spread_props_give_no_issue_and_partial_not_pass(
        enterprise: Path, tmp_path: Path, name: str) -> None:  # noqa: F811
    env, code = _verify(_project(enterprise, tmp_path, {"src/C.tsx": SPREAD_FIXTURES[name]}))
    assert (env["status"], code, env["issues"]) == ("PARTIAL", EXIT_OK, [])
    entry = _partial(env)["src/C.tsx"]
    assert (entry["reasonCode"], entry["unanalyzedClassExpressions"]) == (CLASS_EXPRESSION_UNANALYZED, 1)
    assert env["status"] != "PASS"


def test_story_6_5_ac3_components_give_no_issue_and_are_not_counted(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    env, code = _verify(_project(enterprise, tmp_path, {"src/D.tsx": COMPONENT_TSX}))
    assert (env["status"], code, env["issues"]) == ("PASS", EXIT_OK, [])
    assert env["partialFiles"] == [] and env["unanalyzedClassExpressions"] == 0


@pytest.mark.parametrize("text", [
    "export const E = ({ r, f, g }) => <div role={r} tabIndex={0} onKeyDown={g} onClick={f} />;\n",
    "export const E = ({ i, f, g }) => <div role=\"button\" tabIndex={i} onKeyDown={g} onClick={f} />;\n",
    "export const E = ({ t, f }) => <input type={t} onClick={f} />;\n",
], ids=["role", "tab-index", "input-type"])
def test_story_6_5_undecidable_prop_expression_is_counted_partial(
        enterprise: Path, tmp_path: Path, text: str) -> None:  # noqa: F811
    env, code = _verify(_project(enterprise, tmp_path, {"src/E.tsx": text}))
    assert (env["status"], code, env["issues"]) == ("PARTIAL", EXIT_OK, [])
    assert _partial(env)["src/E.tsx"]["reasonCode"] == CLASS_EXPRESSION_UNANALYZED


@pytest.mark.parametrize("text", [
    "export const F = ({ a, f }) => <img src={a} alt={a} />;\n",  # an `alt` whatever its value
    "export const F = ({ f, g }) => <div role={'link'} tabIndex={-0} onKeyUp={g} onClick={f} />;\n",
    "export const F = ({ f, h }) => <a href={h} onClick={f}>x</a>;\n",
    "export const F = ({ r }) => <div role={r} />;\n",  # no click handler: nothing to decide, nothing counted
], ids=["alt-expression", "literal-expressions", "link-href-expression", "role-without-click"])
def test_story_6_5_decided_elements_pass(enterprise: Path, tmp_path: Path, text: str) -> None:  # noqa: F811
    env, code = _verify(_project(enterprise, tmp_path, {"src/F.tsx": text}))
    assert (env["status"], code, env["issues"], env["partialFiles"]) == ("PASS", EXIT_OK, [], [])


@pytest.mark.parametrize("text", [
    "export const G = ({ f }) => <div role=\"button\" onClick={f} />;\n",  # no tabIndex, no key handler
    "export const G = ({ f, g }) => <div role=\"presentation\" tabIndex={0} onKeyDown={g} onClick={f} />;\n",
    "export const G = ({ f, g }) => <div role=\"button\" tabIndex={-1} onKeyDown={g} onClick={f} />;\n",
    "export const G = ({ f }) => <a onClick={f}>x</a>;\n",
    "export const G = ({ f }) => <input type=\"hidden\" onClick={f} />;\n",
], ids=["role-only", "non-interactive-role", "negative-tab-index", "link-without-href", "hidden-input"])
def test_story_6_5_click_on_element_not_operable_is_an_issue(
        enterprise: Path, tmp_path: Path, text: str) -> None:  # noqa: F811
    env, _code = _verify(_project(enterprise, tmp_path, {"src/G.tsx": text}))
    assert [(i["ruleId"], i["checkId"]) for i in env["issues"]] == [(A11Y_RULE, CLICK_CHECK)]


# --- AC 4 -----------------------------------------------------------------------------------------------------

def test_story_6_5_ac4_checks_declare_rule_and_element_facts_in_their_module() -> None:
    decls = {c.check_id: c for c in VERIFY_CHECKS}
    for check_id, module in ((IMG_CHECK, "img_alt"), (CLICK_CHECK, "click_non_interactive")):
        decl = decls[check_id]
        assert (decl.rule_ids, decl.fact_kinds, decl.adapters) == ((A11Y_RULE,), frozenset({"element"}), frozenset())
        assert decl.run.__module__ == f"uxui_cli.verify.checks.{module}"
        tree = ast.parse((CHECKS_DIR / f"{module}.py").read_text(encoding="utf-8"))
        called = {n.func.id for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
        assert not called & {"open"}, "a Check never reads a file"
        assert "read_text" not in {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}


@pytest.mark.parametrize("rel, adapter", [("src/x.html", html_facts), ("src/x.tsx", jsx_facts)])
def test_story_6_5_ac4_checks_run_on_html_and_jsx_facts_without_the_file(tmp_path: Path, rel: str, adapter) -> None:
    text = ('<main><img src="a.png"><div onclick="go()">x</div></main>' if rel.endswith(".html") else
            "export const H = ({ go }) => <main><img src=\"a.png\" /><div onClick={go}>x</div></main>;\n")
    facts = adapter(text, rel)
    ctx = CheckContext(tmp_path, tmp_path / rel)  # the path does not exist: nothing is read
    found = {c.check_id: c.run(facts.of_kinds(c.fact_kinds), facts.diagnostics, ctx) for c in VERIFY_CHECKS
             if c.check_id in (IMG_CHECK, CLICK_CHECK)}
    assert [len(found[IMG_CHECK]), len(found[CLICK_CHECK])] == [1, 1]
    assert found[CLICK_CHECK][0]["snippet"].lower().startswith("<div onclick=")
