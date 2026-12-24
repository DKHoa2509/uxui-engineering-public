"""Story 7.3b (FR-57; AD-5, AD-9, AD-10, AD-12, AD-14): `class-contrast` and `declaration-contrast`.

Fixtures copy the Reference consumer `enterprise` (`tests/token_bridge_fixtures.py`, App scope `web` = `src`); the
bridged fixtures use the «đủ vai trò» bridge (values copied from the Framework per theme, so `--foreground` is
`semantic.color.text.primary` and `--background` `semantic.color.bg.page`) and a shadcn-style Tailwind config. Expected
ratios are recomputed here from the Framework values (`tests/contrast_fixtures.py`), compositing as WCAG does. This
module's name starts with `test_verify`, so `exec_guard` blocks every process but `git`.
"""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import pytest

from tests.contrast_fixtures import TOKEN_DIR, framework_values
from tests.test_verify_jsx_run import _verify, enterprise  # noqa: F401  (module fixture)
from tests.token_bridge_fixtures import bridge_doc, bridged_project, full_bridge_doc
from uxui_cli.config import CONTRAST_MINIMUM_FLOOR
from uxui_cli.kernel import Level, ReasonCode, Status
from uxui_cli.tokens import Rgba, blend, contrast_ratio, export_files, token_set_from_dir
from uxui_cli.verify import MAX_COLOR_VALUE_LENGTH, DeclarationFact, rule_places
from uxui_cli.verify import CLASS_CONTRAST_CHECK_ID, DECLARATION_CONTRAST_CHECK_ID, TOKEN_CONTRAST_CHECK_ID

SHADCN_TAILWIND = ("module.exports = {\n  theme: { extend: { colors: {\n"
                   "    foreground: 'hsl(var(--foreground) / <alpha-value>)',\n"
                   "    background: 'hsl(var(--background) / <alpha-value>)',\n"
                   "    primary: 'hsl(var(--primary) / <alpha-value>)',\n"
                   "    muted: { DEFAULT: 'hsl(var(--muted) / <alpha-value>)',"
                   " foreground: 'hsl(var(--muted-foreground) / <alpha-value>)' },\n  } } },\n};\n")
TEXT, PAGE, MUTED_TEXT, MUTED_BG = ("semantic.color.text.primary", "semantic.color.bg.page", "semantic.color.text.muted",
                                    "semantic.color.bg.subtle")
PRIMARY = "semantic.color.action.primary.bg"
HALF, EIGHTY = 0.5, 0.8
THEME_NAMES = ("dark", "light")
APP_CSS = "src/app.css"
UNRESOLVED, CONFIG_INVALID = "TOKEN_UNRESOLVED", "CONFIG_INVALID"


def _tsx(*elements: str) -> str:
    return "export const A = () => (\n  <>\n" + "".join(f"    {e}\n" for e in elements) + "  </>\n);\n"


def _rgba(role: str, theme: str, alpha: float = 1.0) -> Rgba:
    r, g, b = framework_values(theme)[role]["components"]
    return Rgba(r, g, b, alpha)


def _ratio(fg: str, bg: str | None, theme: str, fg_alpha: float = 1.0, bg_alpha: float = 1.0) -> float:
    page = _rgba(PAGE, theme)
    under = page if bg is None else _rgba(bg, theme, bg_alpha)
    under = blend(under, page) if under.a < 1 else under
    return contrast_ratio(_rgba(fg, theme, fg_alpha), under)


def _low(fg: str, bg: str | None, fg_alpha: float = 1.0, bg_alpha: float = 1.0) -> dict[str, float]:
    ratios = {t: _ratio(fg, bg, t, fg_alpha, bg_alpha) for t in THEME_NAMES}
    return {t: r for t, r in ratios.items() if r < CONTRAST_MINIMUM_FLOOR}


def _of(env: dict[str, Any], check_id: str) -> list[dict[str, Any]]:
    return [i for i in env["issues"] if i["checkId"] == check_id]


def _bridged(enterprise: Path, tmp_path: Path, files: dict[str, str]) -> Path:  # noqa: F811
    return bridged_project(enterprise, tmp_path, {"tailwind.config.js": SHADCN_TAILWIND, **files}, full_bridge_doc())


# --- AC 1 -----------------------------------------------------------------------------------------------------

def test_story_7_3b_class_alpha_is_composited_onto_the_element_background(enterprise: Path, tmp_path: Path
                                                                         ) -> None:  # noqa: F811
    low = _low(TEXT, PAGE, fg_alpha=HALF)
    assert low, "fixture: text.primary at 50% on bg.page must fail in some theme"
    repo = _bridged(enterprise, tmp_path, {"src/a.tsx": _tsx('<p className="text-foreground/50 bg-background">x</p>')})
    env, code = _verify(repo)
    [issue] = _of(env, CLASS_CONTRAST_CHECK_ID)
    assert (issue["ruleId"], issue["appScope"], issue["file"], issue["themes"]) == ("A11Y-001", "web", "src/a.tsx",
                                                                                   sorted(low))
    assert issue["ratio"] == round(min(low.values()), 2) and issue["snippet"] == "text-foreground/50"
    assert "text-foreground/50" in issue["message"] and "bg-background" in issue["message"]
    assert env["contrastIssueCount"] == len(_of(env, CLASS_CONTRAST_CHECK_ID)) + len(_of(env, TOKEN_CONTRAST_CHECK_ID))
    assert env["status"] == Status.FAIL.value and code == 1


# --- AC 2 -----------------------------------------------------------------------------------------------------

def test_story_7_3b_only_classes_of_one_element_pair(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    nested = '<div className="bg-primary"><span className="text-foreground/50">x</span></div>'
    muted = '<p className="text-muted-foreground bg-background/80">y</p>'
    tinted = '<p className="text-foreground bg-primary/80">z</p>'
    repo = _bridged(enterprise, tmp_path, {"src/a.tsx": _tsx(nested, muted, tinted)})
    env, _ = _verify(repo)
    found = {i["snippet"]: i for i in _of(env, CLASS_CONTRAST_CHECK_ID)}
    assert set(found) == {"text-foreground/50", "text-foreground"}  # `muted` passes; `bg-primary` is no foreground
    span_low = _low(TEXT, PRIMARY, fg_alpha=HALF)  # alpha.11: on the parent's bg-primary, no longer on bg.page
    span = found["text-foreground/50"]
    assert (span["background"], span["themes"], span["ratio"]) == ("bg-primary (line 3)", sorted(span_low),
                                                                    round(min(span_low.values()), 2))
    # bg-primary/80 is composited onto bg.page first (opaque bg-primary would fail both themes).
    tinted_low = _low(TEXT, PRIMARY, bg_alpha=EIGHTY)
    assert tinted_low.keys() != _low(TEXT, PRIMARY).keys()
    assert (found["text-foreground"]["themes"], found["text-foreground"]["ratio"]) == (
        sorted(tinted_low), round(min(tinted_low.values()), 2))
    assert _low(MUTED_TEXT, PAGE, bg_alpha=EIGHTY) == {}


# --- AC 3 -----------------------------------------------------------------------------------------------------

def test_story_7_3b_declarations_of_one_rule_pair(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    css = (".note { color: hsl(var(--muted-foreground) / 0.5); background-color: hsl(var(--muted)); }\n"
           ".hint { color: hsl(var(--muted-foreground)); }\n.raw { color: #777; background-color: #888; }\n")
    repo = _bridged(enterprise, tmp_path, {APP_CSS: css, "src/a.tsx": _tsx("<p>x</p>")})
    env, _ = _verify(repo)
    found = {i["line"]: i for i in _of(env, DECLARATION_CONTRAST_CHECK_ID)}
    note_low = _low(MUTED_TEXT, MUTED_BG, fg_alpha=HALF)  # 0.5 composited onto the rule's own background
    assert set(found) == {1} and _low(MUTED_TEXT, None) == {}  # `.hint` (on bg.page) passes; `.raw` is `FND-001`'s
    assert (found[1]["file"], found[1]["themes"], found[1]["ratio"]) == (APP_CSS, sorted(note_low),
                                                                         round(min(note_low.values()), 2))
    assert "muted-foreground" in found[1]["snippet"] and found[1]["background"].startswith("background-color")
    assert DECLARATION_CONTRAST_CHECK_ID in env["checksRun"]


# --- AC 4 -----------------------------------------------------------------------------------------------------

def test_story_7_3b_unresolved_color_class_is_not_evaluated(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    repo = _bridged(enterprise, tmp_path, {"src/a.tsx": _tsx('<p className="text-brand-ink">x</p>')})
    env, _ = _verify(repo)
    assert env["classContrastNotEvaluated"] == 1 and _of(env, CLASS_CONTRAST_CHECK_ID) == []
    assert UNRESOLVED in env["reasonCodes"] and env["status"] == Status.PARTIAL.value
    reason = ReasonCode[UNRESOLVED]  # a `check` level code: the Check is NOT_RUN, the run at most PARTIAL
    assert (reason.level, reason.status, reason.exit_code) == (Level.CHECK, Status.NOT_RUN, None)


def test_story_7_3b_minimum_raises_the_threshold(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    files = {"src/a.tsx": _tsx('<p className="text-foreground bg-background">x</p>')}
    repo = _bridged(enterprise, tmp_path, files)
    env, _ = _verify(repo)
    assert _of(env, CLASS_CONTRAST_CHECK_ID) == []
    worst = min(_ratio(TEXT, PAGE, t) for t in THEME_NAMES)
    path = repo / "design.config.json"
    cfg = json.loads(path.read_text(encoding="utf-8"))
    cfg["checks"] = {CLASS_CONTRAST_CHECK_ID: {"minimum": 21}}
    path.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    env, _ = _verify(repo)
    [issue] = _of(env, CLASS_CONTRAST_CHECK_ID)
    assert issue["minimum"] == 21 and issue["ratio"] == round(worst, 2)
    cfg["checks"] = {CLASS_CONTRAST_CHECK_ID: {"minimum": 3}}
    path.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    env, code = _verify(repo)
    assert (env["status"], code, env["reasonCode"]) == (Status.ERROR.value, 2, CONFIG_INVALID)


# --- AC 5 -----------------------------------------------------------------------------------------------------

def test_story_7_3b_equal_class_strings_get_distinct_stable_fingerprints(enterprise: Path, tmp_path: Path
                                                                        ) -> None:  # noqa: F811
    el = '<p className="text-foreground/50 bg-background">x</p>'
    repo = _bridged(enterprise, tmp_path, {"src/a.tsx": _tsx(el, el), "src/b.tsx": _tsx(el)})
    env, _ = _verify(repo)
    issues = _of(env, CLASS_CONTRAST_CHECK_ID)
    a = [i["fingerprint"] for i in issues if i["file"] == "src/a.tsx"]
    b = [i["fingerprint"] for i in issues if i["file"] == "src/b.tsx"]
    assert len(a) == 2 and len(set(a)) == 2 and len(b) == 1 and b[0] not in a
    (repo / "src/a.tsx").write_text("\n" * 10 + _tsx(el, el), encoding="utf-8")
    env, _ = _verify(repo)
    assert [i["fingerprint"] for i in _of(env, CLASS_CONTRAST_CHECK_ID) if i["file"] == "src/a.tsx"] == a


# --- AC 6 -----------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("modifier", ["/50", ""])
def test_story_7_3b_framework_tokens_only_repo(enterprise: Path, tmp_path: Path, modifier: str) -> None:  # noqa: F811
    preset = export_files(token_set_from_dir(TOKEN_DIR), "tailwind-v3", "src")
    [(preset_rel, preset_text)] = preset.items()
    config = f"module.exports = {{ presets: [require('./{preset_rel}')] }};\n"
    el = f'<p className="text-text-primary{modifier} bg-bg-page">x</p>'
    files = {preset_rel: preset_text, "tailwind.config.js": config, "src/a.tsx": _tsx(el)}
    repo = bridged_project(enterprise, tmp_path, files, bridge_doc())
    env, code = _verify(repo)
    assert CLASS_CONTRAST_CHECK_ID in env["checksRun"] and DECLARATION_CONTRAST_CHECK_ID in env["checksRun"]
    assert env["checksNotApplicable"] == [{"checkId": TOKEN_CONTRAST_CHECK_ID, "reason": "token-bridge-not-in-use"}]
    if modifier:
        [issue] = _of(env, CLASS_CONTRAST_CHECK_ID)
        assert (issue["ruleId"], env["status"], code) == ("A11Y-001", Status.FAIL.value, 1)
    else:
        assert _of(env, CLASS_CONTRAST_CHECK_ID) == [] and env["contrastIssueCount"] == 0
        assert (env["status"], code) == (Status.PASS.value, 0), env["issues"]


# --- Follow-up: bounded matching of color values -------------------------------------------------------------

DECLARATION_KIND = "declaration"
PATHOLOGICAL_SECONDS = 1.0  # a linear match of these values takes milliseconds; backtracking would take far longer


def _decl(prop: str, value: str) -> DeclarationFact:
    return DeclarationFact(DECLARATION_KIND, APP_CSS, 1, 1, f"{prop}: {value}", property=prop, value=value, context=(".a",))


@pytest.mark.parametrize("value", [
    "var(--x) / " + "1" * (MAX_COLOR_VALUE_LENGTH - 12) + "x",  # under the cap: a long digit run that does not match
    "var(--x) / " + "1" * 100_000 + "x",  # over the cap: not matched at all
    "var(--x)" + " " * 100_000 + "x",
])
def test_story_7_3b_pathological_color_values_end_fast(value: str) -> None:
    start = time.monotonic()
    [place] = rule_places([_decl("color", value), _decl("background-color", "var(--y)")])
    assert time.monotonic() - start < PATHOLOGICAL_SECONDS
    assert place.fg is None and (place.unknown or place.raw)


def test_story_7_3b_color_value_over_the_cap_is_not_evaluated(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    long_alpha = "0." + "5" * MAX_COLOR_VALUE_LENGTH
    css = f".note {{ color: hsl(var(--muted-foreground) / {long_alpha}); }}\n"
    env, _ = _verify(_bridged(enterprise, tmp_path, {APP_CSS: css, "src/a.tsx": _tsx("<p>x</p>")}))
    assert env["classContrastNotEvaluated"] == 1 and _of(env, DECLARATION_CONTRAST_CHECK_ID) == []
    assert UNRESOLVED in env["reasonCodes"] and env["status"] != Status.PASS.value
