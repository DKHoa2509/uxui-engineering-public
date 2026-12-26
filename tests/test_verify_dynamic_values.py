"""Plan alpha.13, 2e and 2g: dynamic values `raw-literal-sweep` counts, and values the web platform wants written out."""
from __future__ import annotations

from pathlib import Path

import pytest

from tests.contrast_fixtures import css_color, framework_values
from tests.test_verify_jsx_run import _project, _verify, enterprise  # noqa: F401  (module fixture)
from uxui_cli.verify import js_sweep, markup_sweep

# (code, values not read, literals found; `*`: a color the platform wants written out)
CASES: list[tuple[str, int, str]] = [
    ('const a = <B gap={g} width={w} transform={t} p={x} />;', 0, ''),
    ('const a = <B bg={c} />;', 1, ''),
    ('const a = <B sx={x} css={x} />;', 2, ''),
    ('const a = <B width={n+"px"} height={`${n}px`} w={"#"+h} m={`rgb(${r},1,2)`} />;', 4, ''),
    ('const a = <B width={Math.max(0,w)} />;', 0, ''),
    ('const a = <B width={fmt(`${n}px`)} />;', 1, ''),
    ('({ gap: x.gap, color: x.color, transform: t })', 0, ''),
    ('({ fontSize: n })', 1, ''),
    ('({ fill: c })', 1, ''),
    ('({ color: palette[i] })', 1, ''),
    ('({ color: getTone() })', 1, ''),
    ('({ display: "flex", color: x.color })', 1, ''),
    ('({ color: x.color ?? "tomato" })', 0, 'tomato'),
    ('({ width: box.width - 8 })', 0, ''),
    ('({ display:"flex", width: w })', 1, ''),
    ('({ width: `${n}px` })', 1, ''),
    ('const T="tomato"; const a={ fill: T }; const b=<B bg={T}/>;', 0, 'tomato'),
    ('const T="#ff0000"; const a={ fill: T }', 0, '#ff0000'),
    ('let T="tomato"; const a={ fill: T }', 1, ''),
    ('const a = <img sizes="100vw" />;', 0, ''),
    ('const a = <Image sizes="50vw" media="10px" />;', 0, ''),
    ('const a = <Foo sizes="50vw" />;', 0, '50vw'),
    ('const sizes={sm:"13px"}', 0, '13px'),
    ('new IO(cb,{rootMargin:"200px"})', 0, ''),
    ('new IO(cb,{root:r,scrollMargin:"200px"})', 0, ''),
    ('({scrollMargin:"200px"})', 0, '200px'),
    ('const a = <meta name="theme-color" content="#ff0000" />;', 0, '#ff0000*'),
    ('const a = <meta name="x" content="#ff0000" />;', 0, '#ff0000'),
    ('const a = <link rel="mask-icon" color="#ff0000" />;', 0, '#ff0000*'),
    ('({themeColor:"#ff0000",background_color:"#00ff00"})', 0, '#ff0000* #00ff00*'),
    ('({themeColor:[{media:"x",color:"#ff0000"}]})', 0, '#ff0000*'),
    ('ctx.fillStyle="#ff0000"', 0, '#ff0000'),
    ('css.includes(s); css({color:c})', 0, ''),
    ('({ width: 300, gap: 8 })', 0, ''),
    ('({ width: 300, padding: "1rem" })', 0, '300px 1rem'),
    ('createTheme({ a: { b: x } })', 1, ''),
    ('const a = <B textEmphasis={c} />;', 1, ''),
]


@pytest.mark.parametrize(("code", "unread", "found"), CASES)
def test_a_dynamic_value_counts_where_a_raw_one_would_be_an_issue(code: str, unread: int, found: str) -> None:
    swept = js_sweep(code, "a.tsx", frozenset())
    assert " ".join(h.literal + "*" * h.platform for h in swept.hits) == found
    assert len(swept.unanalyzed) == unread


@pytest.mark.parametrize(("text", "found"), [
    ('<img sizes="100vw">', ""),
    ('<meta name="theme-color" content="#ff0000">', "#ff0000*"),
    ('<link rel="mask-icon" color="#ff0000">', "#ff0000*"),
    ('<style>@property --a { syntax: "<color>"; initial-value: #ff0000; }</style>', "#ff0000*"),
    ('<p title="#ff0000">', "#ff0000"),
])
def test_platform_values_of_markup(text: str, found: str) -> None:
    assert " ".join(h.literal + "*" * h.platform for h in markup_sweep(text, ".html", frozenset()).hits) == found


PAGE_COLOR = css_color(framework_values("dark")["semantic.color.bg.page"])


@pytest.mark.parametrize(("rel", "text"), [
    ("src/A.tsx", "export const A = () => <meta name=\"theme-color\" content=\"{}\" />;\n"),
    ("src/A.tsx", "export const A = () => <link rel=\"mask-icon\" color=\"{}\" />;\n"),
    ("src/viewport.ts", "export const viewport = {{ themeColor: [{{ media: 'x', color: '{}' }}] }};\n"),
    ("src/p.css", "@property --a {{ syntax: '<color>'; inherits: true; initial-value: {}; }}\n"),
])
def test_a_color_of_the_platform_is_right_when_it_is_a_token_value(enterprise: Path, tmp_path: Path, rel: str,  # noqa: F811
                                                                   text: str) -> None:
    token = _verify(_project(enterprise, tmp_path / "t", {rel: text.format(PAGE_COLOR)}))[0]
    other = _verify(_project(enterprise, tmp_path / "o", {rel: text.format("#123456")}))[0]
    assert token["issues"] == []
    assert [i["file"] for i in other["issues"]] == [rel]


def test_the_same_token_value_elsewhere_is_still_raw(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    env = _verify(_project(enterprise, tmp_path, {"src/a.css": f".a {{ color: {PAGE_COLOR}; }}\n"}))[0]
    assert env["status"] == "FAIL"
