"""Story 6.4 (FR-22; AD-9, AD-10, AD-11): Tailwind classes in `className` and class-merge calls, in `.tsx` and `.ts`.

Run fixtures are copies of the Reference consumer `enterprise` with the JSX/TSX adapter enabled (`test_verify_jsx_run`).
- AC 1: `cn('p-4', isOn && 'bg-[#123456]', { 'text-[11px]': big })` and `cva('rounded-[18px]', { variants: … })` give
  `class_token` facts with resolved declarations and one `FND-001` Issue per class; no expression is unanalyzed.
- AC 2: `adapterOptions.jsx.classMergeFunctions` adds `clsx`/`tw`; `[]` or `["tw"]` never removes `cn`/`cva`; a value
  that is not an array of function names is `ERROR` / exit 2 / `CONFIG_INVALID`.
- AC 3: `button.variants.ts` with `cva('bg-[#123456]')` gives an Issue on the `.ts` file (not File UI), counted in
  `tsFilesScanned`; `base`, `getVariant()`, `...rest` are `unanalyzedClassExpressions` (in `.ts` too): the file is
  `CLASS_EXPRESSION_UNANALYZED`, the run at most `PARTIAL`.
- AC 4: classes of `className` and of a class-merge call on one element share its `elementId`; `.ts` classes have none.
- AC 5: `grid-cols-[1fr_2fr]`, `content-['']` give no raw-value Issue.
- Owner decisions: `bg-red-500` (default palette) is a raw value (`FND-001`); Story 6.7: so is `p-4` (default spacing,
  `padding: 1rem`); `bg-primary` (no theme defines it) is `TAILWIND_CLASS_UNRESOLVED`: the Check is `NOT_RUN` for
  that file (`unresolvedTailwindClasses`), never `PASS`.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tests.test_verify_jsx_run import _project, _verify, enterprise  # noqa: F401  (module fixture)
from uxui_cli.verify import ClassTokenFact, jsx_facts, run_verify

CSS_CHECK = "css-design-values"
CLASS_CONTRAST = "class-contrast"  # Story 7.3b: reads `class_token` facts too
RAW_RULE = "FND-001"
TAILWIND_CLASS_UNRESOLVED = "TAILWIND_CLASS_UNRESOLVED"
CLASS_EXPRESSION_UNANALYZED = "CLASS_EXPRESSION_UNANALYZED"
AC1_TSX = ("export const A = ({ isOn, big }) => (\n"
           "  <div className={cn('p-4', isOn && 'bg-[#123456]', { 'text-[11px]': big })}>\n"
           "    <span className={cva('rounded-[18px]', { variants: { size: { sm: 'h-[13px]' } } })()} />\n"
           "  </div>\n);\n")
AC1_DECLARATIONS = {"bg-[#123456]": ("background-color", "#123456"), "text-[11px]": ("font-size", "11px"),
                    "rounded-[18px]": ("border-radius", "18px"), "h-[13px]": ("height", "13px")}
CLEAN_CN = "export const B = ({ on }) => <div className={cn('flex', on && 'items-center')} />;\n"
VARIANTS_TS = "export const button = cva('bg-[#123456]');\n"


def _tokens(text: str, file: str = "src/A.tsx", merge: tuple[str, ...] | None = None) -> list[ClassTokenFact]:
    source = jsx_facts(text, file) if merge is None else jsx_facts(text, file, merge)
    return [f for f in source.facts if isinstance(f, ClassTokenFact)]


def _issues(env: dict[str, Any], file: str) -> list[tuple[str, str]]:
    return [(i["property"], i["value"]) for i in env["issues"] if i["file"] == file and i["checkId"] == CSS_CHECK]


def _with_merge_functions(repo: Path, value: Any) -> None:
    config = repo / "design.config.json"
    cfg = json.loads(config.read_text(encoding="utf-8"))
    config.write_text(json.dumps({**cfg, "adapterOptions": {"jsx": {"classMergeFunctions": value}}}), encoding="utf-8")


# --- AC 1 -----------------------------------------------------------------------------------------------------

def test_story_6_4_class_merge_calls_give_resolved_class_tokens() -> None:
    source = jsx_facts(AC1_TSX, "src/A.tsx")
    resolved = {f.raw: f.declarations for f in source.facts if isinstance(f, ClassTokenFact) and f.declarations}
    assert resolved == {raw: (decl,) for raw, decl in AC1_DECLARATIONS.items()}
    assert [d.kind for d in source.diagnostics] == ["unresolved-class"]  # `p-4` only: no unanalyzed expression


def test_story_6_4_each_class_gives_a_raw_value_issue(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    env, code = _verify(_project(enterprise, tmp_path, {"src/A.tsx": AC1_TSX}))
    assert (env["status"], code) == ("FAIL", 1)
    # Story 6.7: `p-4` reads the Tailwind default spacing, a raw value
    assert sorted(_issues(env, "src/A.tsx")) == sorted([*AC1_DECLARATIONS.values(), ("padding", "1rem")])
    assert {i["ruleId"] for i in env["issues"]} == {RAW_RULE}
    assert env["unanalyzedClassExpressions"] == 0 and env["partialFiles"] == []


# --- AC 2 -----------------------------------------------------------------------------------------------------

def test_story_6_4_config_adds_class_merge_functions(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    repo = _project(enterprise, tmp_path, {"src/B.tsx": "export const B = () => clsx('bg-[#fff]') + tw('w-[7px]');\n"})
    _with_merge_functions(repo, ["tw"])
    env, _ = _verify(repo)
    assert sorted(_issues(env, "src/B.tsx")) == [("background-color", "#fff"), ("width", "7px")]


@pytest.mark.parametrize("declared", [[], ["tw"]], ids=["empty", "tw-only"])
def test_story_6_4_config_never_removes_default_class_merge_functions(
        enterprise: Path, tmp_path: Path, declared: list[str]) -> None:  # noqa: F811
    repo = _project(enterprise, tmp_path, {"src/A.tsx": AC1_TSX})
    _with_merge_functions(repo, declared)
    env, _ = _verify(repo)
    assert ("background-color", "#123456") in _issues(env, "src/A.tsx")
    assert ("border-radius", "18px") in _issues(env, "src/A.tsx")


@pytest.mark.parametrize("value", ["cn", [1], ["not a name"], ["tw", "tw"]], ids=["string", "number", "bad", "dup"])
def test_story_6_4_bad_class_merge_functions_is_config_invalid(
        enterprise: Path, tmp_path: Path, value: Any) -> None:  # noqa: F811
    repo = _project(enterprise, tmp_path, {"src/A.tsx": AC1_TSX})
    _with_merge_functions(repo, value)
    env, code = run_verify(repo)
    assert (env["status"], code, env["reasonCode"]) == ("ERROR", 2, "CONFIG_INVALID")


# --- AC 3 -----------------------------------------------------------------------------------------------------

def test_story_6_4_ts_variants_file_issue_counted_apart(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    repo = _project(enterprise, tmp_path, {"src/button.variants.ts": VARIANTS_TS})
    env, code = _verify(repo)
    assert (env["status"], code) == ("FAIL", 1)
    assert _issues(env, "src/button.variants.ts") == [("background-color", "#123456")]
    assert env["tsFilesScanned"] == 1 and env["uncoveredUiFileCount"] == 0


@pytest.mark.parametrize("file", ["src/A.tsx", "src/button.variants.ts"])
def test_story_6_4_non_static_class_merge_arguments_are_unanalyzed(
        enterprise: Path, tmp_path: Path, file: str) -> None:  # noqa: F811
    text = "export const v = ({ base, rest }) => cn(base, getVariant(), ...rest, 'flex');\n"
    env, code = _verify(_project(enterprise, tmp_path, {file: text}))
    assert (env["status"], code) == ("PARTIAL", 0)
    entry = {p["file"]: p for p in env["partialFiles"]}[file]
    assert (entry["reasonCode"], entry["unanalyzedClassExpressions"]) == (CLASS_EXPRESSION_UNANALYZED, 3)


# --- AC 4 -----------------------------------------------------------------------------------------------------

def test_story_6_4_alpha_variants_and_element_id() -> None:
    text = ("export const A = () => <b className=\"text-[#333333]/50 hover:bg-[#fff]\" "
            "data-x={cn('md:w-[13px] bg-primary/10')} />;\n"
            "export const C = () => <i className={cn('text-foreground/50')} />;\n")
    tokens = {t.raw: t for t in _tokens(text)}
    assert (tokens["text-[#333333]/50"].alpha, tokens["text-foreground/50"].alpha, tokens["bg-primary/10"].alpha) == (
        0.5, 0.5, 0.1)
    assert tokens["hover:bg-[#fff]"].variants == ("hover",) and tokens["md:w-[13px]"].variants == ("md",)
    assert tokens["text-[#333333]/50"].element_id == tokens["md:w-[13px]"].element_id == 1
    assert tokens["text-foreground/50"].element_id == 2
    assert [t.element_id for t in _tokens(VARIANTS_TS, "src/button.variants.ts")] == [None]


# --- AC 5 and owner decisions ---------------------------------------------------------------------------------

def test_story_6_4_arbitrary_non_design_classes_give_no_issue(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    text = "export const G = () => <div className=\"grid grid-cols-[1fr_2fr] content-['']\" />;\n"
    env, code = _verify(_project(enterprise, tmp_path, {"src/G.tsx": text}))
    assert (env["status"], code, env["issues"]) == ("PASS", 0, [])


def test_story_6_4_default_palette_class_is_raw(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    text = "export const R = () => <p className=\"bg-red-500\" />;\n"
    env, code = _verify(_project(enterprise, tmp_path, {"src/R.tsx": text}))
    assert (env["status"], code) == ("FAIL", 1)
    assert [i["ruleId"] for i in env["issues"]] == [RAW_RULE]


def test_story_6_4_unresolved_class_makes_the_check_not_run_for_that_file(
        enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    repo = _project(enterprise, tmp_path, {"src/P.tsx": "export const P = () => <p className=\"bg-primary\" />;\n",
                                           "src/B.tsx": CLEAN_CN})
    for release, exit_code in ((False, 0), (True, 3)):
        env, code = _verify(repo, release=release)
        assert (env["status"], code, env["issues"]) == ("PARTIAL", exit_code, [])
        assert env["reasonCodes"] == [TAILWIND_CLASS_UNRESOLVED]
        assert env["unresolvedTailwindClasses"] == [{"file": "src/P.tsx", "checkIds": [CSS_CHECK, CLASS_CONTRAST],
                                                     "reasonCode": TAILWIND_CLASS_UNRESOLVED,
                                                     "classes": ["bg-primary"]}]
        assert CSS_CHECK in env["checksRun"] and "src/P.tsx" in env["checkedFiles"]


def test_story_6_4_issues_of_a_file_with_an_unresolved_class_still_fail(
        enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    text = AC1_TSX.replace("'p-4'", "'bg-primary'")  # Story 6.7: `p-4` is resolved now
    env, code = _verify(_project(enterprise, tmp_path, {"src/A.tsx": text}))
    assert (env["status"], code) == ("FAIL", 1)
    assert TAILWIND_CLASS_UNRESOLVED in env["reasonCodes"]
