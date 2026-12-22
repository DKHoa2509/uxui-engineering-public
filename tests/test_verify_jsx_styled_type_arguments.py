"""Audit 2026-12-22 item 11 (FND-001): tree-sitter reads `` styled.div<Props>`…` `` as comparisons. The JSX/TSX adapter
and the sweep read its CSS all the same; a form they cannot prove is unanalyzed (`PARTIAL`), and a real comparison
stays one."""
from __future__ import annotations

from pathlib import Path

import pytest

from tests.app_scope_repos import enterprise_fixture
from tests.sweep_repos import sweep_repo, verify
from uxui_cli.config import DEFAULT_STRUCTURAL_VALUES
from uxui_cli.verify import RECOVERED_PARSE_ERROR, UNANALYZED_EXPRESSION, jsx_facts, structural_keys, sweep_file

STRUCTURAL = structural_keys(DEFAULT_STRUCTURAL_VALUES)
CSS = "`\n  color: #f00;\n  padding: 13px;\n`"
TAGS = ("styled.div", "styled(X)", "styled(X.Y)", "css", "createGlobalStyle", "keyframes", "styled.div.attrs({ a: 1 })",
        "styled.div.attrs<P>({ a: 1 })", "styled.div.withConfig({ a: b })", "styled.div.attrs<{ $a: P }>({ a: 1 })", "Button.attrs({ a: 1 })")
TYPES = ("P", "P<Q>", "P<Q<R>>", "N.P", "P & Q", "P | Q", "A, B", "P[]", "P['x']", "Pick<P, 'a'>", "P<Q> & R",
         "{ $on: boolean }", "{\n  $on: boolean;\n  b?: string;\n}", "P & { $on: boolean }", "typeof x",
         "React.HTMLAttributes<HTMLDivElement>", "{ a: P<Q> }", "'a' | 'b'")


@pytest.fixture(scope="module")
def enterprise(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return enterprise_fixture(tmp_path_factory)


def _declared(text: str, rel: str) -> list[tuple[int, int, str]]:
    return [(f.line, f.column, f.property) for f in jsx_facts(text, rel).facts if f.kind == "declaration"]


def _swept(text: str, rel: str) -> list[tuple[int, int, str, str]]:
    return [(f.line, f.column, f.literal, f.match_rule) for f in sweep_file(text, rel, None, STRUCTURAL, None).facts]


@pytest.mark.parametrize("rel", ["src/x.tsx", "src/x.ts"])
@pytest.mark.parametrize("types", TYPES)
@pytest.mark.parametrize("tag", TAGS)
def test_css_after_type_arguments_is_read(tag: str, types: str, rel: str) -> None:
    text = f"export const B = {tag}<{types}>{CSS};\n"
    line = 1 + types.count("\n")
    assert _declared(text, rel) == [(line + 1, 3, "color"), (line + 2, 3, "padding")]
    assert _swept(text, rel) == [(line + 1, 10, "#f00", "d"), (line + 2, 12, "13px", "d")]


@pytest.mark.parametrize("text", [
    f"const B = on && css<P>{CSS};\n", f"const B = on ? css<P>{CSS} : x;\n", f"const B = x ?? css<P<Q>>{CSS};\n",
    f"const f = () => css<P>{CSS}\nconst g = 1\n", f"export default styled.div<P>{CSS};\n",
    f"const B = styled.div<P> /* css */ {CSS};\n", f"if (css.length < 5) run();\nconst B = css<P>{CSS};\n",
    f"const B = css`${{p => p.on && css<P>{CSS}}}`;\n",
])
def test_the_place_of_the_template_does_not_matter(text: str) -> None:
    assert [p for _, _, p in _declared(text, "a.tsx")] == ["color", "padding"]
    assert [lit for _, _, lit, _ in _swept(text, "a.tsx")] == ["#f00", "13px"]


def test_a_substitution_is_unanalyzed_like_without_type_arguments() -> None:
    typed, plain = (jsx_facts(f"const B = css{t}`color: ${{p => p.c}}; top: 13px;`;\n", "a.tsx") for t in ("<P>", ""))
    assert [f.property for f in typed.facts] == [f.property for f in plain.facts] == ["top"]
    assert len(typed.diagnostics_of(UNANALYZED_EXPRESSION)) == len(plain.diagnostics_of(UNANALYZED_EXPRESSION)) == 1


@pytest.mark.parametrize("types", ["A extends B ? C : D", "(a: P) => Q", "keyof P", "P + 1", "string", "readonly P[]"])
def test_a_form_that_is_not_proved_is_never_silent(types: str) -> None:
    source = jsx_facts(f"const B = styled.div<{types}>{CSS};\n", "a.tsx")
    assert (len([f for f in source.facts if f.kind == "declaration"]) == 2
            or source.diagnostics_of(UNANALYZED_EXPRESSION) or source.diagnostics_of(RECOVERED_PARSE_ERROR))


@pytest.mark.parametrize("text", [
    "const ok = a < b;\nconst n = a < b && c > `color: #f00;`;\n",
    "if (css.length < 5 && name > `color:#f00;`) run();\n",
    "const y = styled < 3 || x > `color:#f00;`;\n", "const z = count < max > `color:#f00;`;\n",
    "const u = css.length < 5\nconst t = name > `color:#f00;`;\n",
    "const w = css < P;\nconst v = `color:#f00;` > css;\n",
])
def test_real_comparisons_stay_comparisons(text: str) -> None:
    source = jsx_facts(text, "a.ts")
    assert source.facts == () and source.diagnostics == ()
    assert _swept(text.replace("const v = `color:#f00;` > css;\n", ""), "a.ts") == []


def test_a_run_reports_the_css_and_never_passes(enterprise: Path, tmp_path: Path) -> None:
    text = "export const B=styled.div<Props>`color:#f00;padding:13px;`;\n"
    env, code = verify(sweep_repo(enterprise, tmp_path / "repo", {"src/x.tsx": text}))
    assert (env["status"], code) == ("FAIL", 1)
    assert sorted(i["column"] for i in env["issues"] if i["file"] == "src/x.tsx") == [40, 53]
