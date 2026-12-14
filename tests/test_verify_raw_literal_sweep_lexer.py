"""Story 6.9b (FR-22, FR-23; AD-2, AD-10, AD-11): the `raw-literal-sweep` lexer and Check, before dedupe.

- AC 1: every list lives in the `config` defaults module (read from there, never copied here); `.svg` is not swept.
- AC 2: `matchRule` of each variant (a)-(l) equals the table; `p="4"`, `<Box p={4} />` and `sx={{ variant: 'red' }}`
  give nothing, `p="13px"` gives a hit.
- AC 3: colour functions over approved tokens are token use at the Check boundary (a simulated approved set
  `--primary`, `--muted-foreground`); `hsl(var(--unknown-x))` is a hit with `matchRule` `a`.
- AC 5: `` `#${''}ff0000` `` is evaluated; dynamic values at (c) are `unanalyzed`; golden output on the fixed sample set.
- AC 6: prose strings give nothing; `'#ff0000'`, `'#ff' + '0000'` and `'1px solid #ccc'` give `a` hits (`1px` is
  structural, Story 6.9).
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from tests.verify_sweep.golden import GOLDEN, sweep_samples
from uxui_cli import config
from uxui_cli.config import DEFAULT_STRUCTURAL_VALUES
from uxui_cli.verify import SWEEP_CHECK_ID, CheckContext, is_swept, structural_keys, sweep_file, sweep_issues
from uxui_cli.verify import SWEEP_MATCH_RULES as MATCH_RULES

STRUCTURAL = structural_keys(DEFAULT_STRUCTURAL_VALUES)
SIMULATED_TOKENS = frozenset({"--primary", "--muted-foreground"})


def _facts(rel: str, text: str) -> list[tuple[str, str]]:
    return [(f.literal, f.match_rule) for f in sweep_file(text, rel, None, STRUCTURAL, None).facts]


def _issues(rel: str, text: str, known: frozenset[str] = SIMULATED_TOKENS) -> list[dict[str, object]]:
    swept = sweep_file(text, rel, None, STRUCTURAL, None)
    return sweep_issues(swept.facts, (), CheckContext(Path(), Path(rel), known=known))


# --- AC 1: lists from the defaults module ------------------------------------------------------------------------

def test_story_6_9b_sweep_lists_come_from_the_config_defaults_module() -> None:
    assert config.SWEEP_SUFFIXES == config.UI_FILE_SUFFIXES | config.SWEEP_CODE_SUFFIXES
    assert {".js", ".mjs", ".cjs", ".ts", ".mts", ".cts"} <= config.SWEEP_SUFFIXES and ".svg" not in config.SWEEP_SUFFIXES
    assert not config.CSS_NAMED_COLORS & config.NOT_COLOR_KEYWORDS
    assert {"transparent", "currentcolor", "inherit", "initial", "unset", "revert", "none"} == config.NOT_COLOR_KEYWORDS
    assert "rebeccapurple" in config.CSS_NAMED_COLORS and "crimson" in config.CSS_NAMED_COLORS
    assert config.CSS_LENGTH_PROPERTIES <= config.CSS_PROPERTY_NAMES and config.CSS_COLOR_PROPERTIES <= config.CSS_PROPERTY_NAMES
    assert "p" in config.STYLE_SYSTEM_SPACING_KEYS["mui"] and "createTheme" in config.STYLE_FACTORY_FUNCTIONS
    assert "styled" in config.STYLE_TEMPLATE_TAGS and "sx" in config.STYLE_PROP_NAMES
    for rel in ("lib/a.ts", "x.mts", "tailwind.config.ts", "postcss.config.json", "src/a.vue", "a.css"):
        assert is_swept(rel), rel
    for rel in ("logo.svg", "main.py", "README.md"):
        assert not is_swept(rel), rel


# --- AC 2: matchRule table ----------------------------------------------------------------------------------------

MATCH_TABLE = [
    ("a", "src/Card.tsx", "export const A = () => <Box sx={{ color: '#ff0000' }} />;\n", "#ff0000", "c"),
    ("b", "src/Card.tsx", "export const A = () => <Box bg=\"#f00\" p=\"13px\" />;\n", "#f00", "c"),
    ("c", "src/Card.tsx", "export const A = () => <div css={{ color: '#f00' }} />;\n", "#f00", "c"),
    ("d", "src/Card.tsx", "export const A = () => <stop stopColor=\"#f00\" />;\n", "#f00", "c"),
    ("e", "src/Card.tsx", "export const A = () => <style>{`.x{color:#f00}`}</style>;\n", "#f00", "d"),
    ("f", "src/Button.styles.ts", "export const Wrapper = styled.div`\n  color: #ff0000;\n`;\n", "#ff0000", "d"),
    ("g", "packages/variants/button.ts", "export const b = cva('bg-[#123456]');\n", "#123456", "b"),
    ("h", "src/legacy/Widget.js", "export const W = () => <div style={{ color: '#ff0000' }} />;\n", "#ff0000", "c"),
    ("i", "lib/card-sx.ts", "export const cardSx = { color: '#ff0000' };\n", "#ff0000", "c"),
    ("j", "src/Card.tsx", "export const A = () => <Box sx={{ color: 'crimson' }} />;\n", "crimson", "c"),
    ("k", "src/Card.tsx", "export const A = () => <Box sx={{ width: 300 }} />;\n", "300px", "c"),
    ("l", "src/x.css", ".x { color: red }\n", "red", "css"),
]


@pytest.mark.parametrize("variant, rel, text, literal, rule", MATCH_TABLE, ids=[v[0] for v in MATCH_TABLE])
def test_story_6_9b_match_rule_of_each_variant(variant: str, rel: str, text: str, literal: str, rule: str) -> None:
    assert (literal, rule) in _facts(rel, text)
    assert rule in MATCH_RULES


def test_story_6_9b_spacing_scale_numbers_and_non_css_keys_are_not_hits() -> None:
    assert _facts("a.tsx", "const A = () => <Box p=\"4\" />;\n") == []
    assert _facts("a.tsx", "const A = () => <Box p={4} />;\n") == []
    assert _facts("a.tsx", "const A = () => <Box sx={{ variant: 'red' }} />;\n") == []
    assert ("13px", "c") in _facts("a.tsx", "const A = () => <Box p=\"13px\" />;\n")
    # A bare number is px in a React `style` object, whatever the key.
    assert ("13px", "c") in _facts("a.tsx", "const A = () => <div style={{ padding: 13 }} />;\n")


def test_story_6_9b_positions_are_the_literal_start() -> None:
    swept = sweep_file("const A = () => <Box sx={{ color: '#ff0000' }} />;\n", "a.tsx", None, STRUCTURAL, None)
    assert [(f.line, f.column) for f in swept.facts] == [(1, 36)]


# --- AC 3: token use through colour functions ---------------------------------------------------------------------

@pytest.mark.parametrize("rel, text", [
    ("a.css", ".a { color: hsl(var(--primary)); }\n"),
    ("a.css", ".a { color: hsl(var(--muted-foreground) / 0.5); }\n"),
    ("a.css", ".a { color: color-mix(in oklch, var(--ds-semantic-color-text-primary) 50%, transparent); }\n"),
    ("a.tsx", "const s = { stroke: 'hsl(var(--primary))' };\n"),
    ("tailwind.config.js", "module.exports = { theme: { colors: { primary: 'hsl(var(--primary) / <alpha-value>)' } } };\n"),
], ids=["hsl", "hsl-alpha", "color-mix", "tsx-stroke", "tailwind-alpha-value"])
def test_story_6_9b_colour_functions_of_approved_tokens_are_token_use(rel: str, text: str) -> None:
    known = SIMULATED_TOKENS | {"--ds-semantic-color-text-primary"}
    assert _facts(rel, text), "the lexer keeps the function; the Check decides"
    assert _issues(rel, text, known) == []


def test_story_6_9b_unknown_custom_property_in_colour_function_is_a_hit() -> None:
    issues = _issues("lib/colors.ts", "export const c = 'hsl(var(--unknown-x))';\n")
    assert [(i["checkId"], i["matchRule"], i["ruleId"]) for i in issues] == [(SWEEP_CHECK_ID, "a", "FND-001")]


def test_story_6_9b_primitive_tokens_are_never_token_use() -> None:
    text = ".a { color: hsl(var(--ds-primitive-color-red-500)); }\n"
    assert len(_issues("a.css", text, frozenset({"--ds-primitive-color-red-500"}))) == 1


# --- AC 5: hidden values -------------------------------------------------------------------------------------------

def test_story_6_9b_empty_interpolation_is_evaluated() -> None:
    assert ("#ff0000", "c") in _facts("a.tsx", "const A = () => <Box sx={{ color: `#${''}ff0000` }} />;\n")


@pytest.mark.parametrize("rel, text", [
    ("a.tsx", "const BRAND = `#${hex}`;\nconst A = () => <Box sx={{ color: BRAND }} />;\n"),
    ("a.tsx", "const BRAND = `#${hex}`;\nconst A = () => <Box bg={BRAND} />;\n"),
    ("a.tsx", "const BRAND = `#${hex}`;\nconst A = () => <div css={{ color: BRAND }} />;\n"),
    ("lib/theme.ts", "const BRAND = `#${hex}`;\nexport const t = createTheme({ palette: { primary: { main: BRAND } } });\n"),
], ids=["sx", "bg", "css", "createTheme"])
def test_story_6_9b_dynamic_values_at_c_are_unanalyzed(rel: str, text: str) -> None:
    swept = sweep_file(text, rel, None, STRUCTURAL, None)
    assert swept.facts == [] and swept.unanalyzed >= 1


def test_story_6_9b_unparsable_ts_is_recovered() -> None:
    assert sweep_file("export const = {{ ;\n", "lib/broken.ts", None, STRUCTURAL, None).recovered


def test_story_6_9b_golden_tokens_on_fixed_sample_set() -> None:
    assert sweep_samples() == json.loads(GOLDEN.read_text(encoding="utf-8"))
    assert {Path(n).suffix for n in sweep_samples()} >= {".tsx", ".ts", ".js", ".css", ".scss", ".html", ".vue"}
    assert "tailwind.config.js" in sweep_samples()


# --- AC 6: prose and merged literals ---------------------------------------------------------------------------------

PROSE = ("const a = 'Issue #123';\nconst b = 'Tầng #2';\nconst c = 'Phòng #A12';\nconst d = 'chiều rộng 12px';\n"
         "const e = `#${hex}`;\n")


def test_story_6_9b_prose_strings_are_not_hits() -> None:
    assert _facts("lib/messages.ts", PROSE) == []
    tsx = PROSE + "export const M = () => <><a href=\"#fff\">Mở</a><span title=\"Issue #123\">Mã</span></>;\n"
    assert _facts("src/Messages.tsx", tsx) == []


def test_story_6_9b_literals_and_merged_concatenation_are_a_hits() -> None:
    text = "const RED = '#ff0000';\nconst X = '#ff' + '0000';\nconst B = '1px solid #ccc';\n"
    assert _facts("lib/colors.ts", text) == [("#ff0000", "a"), ("#ff0000", "a"), ("#ccc", "a")]
