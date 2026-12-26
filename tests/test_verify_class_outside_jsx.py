"""Classes given outside a JSX attribute: element factories, `.attrs()`, the DOM; variant configs; long callees.

- `createElement`/`cloneElement` props, `styled.x.attrs({…})`, `el.className = …`, `classList.add/toggle/replace`:
  static classes are `class_token` facts, a class that is not static is `unanalyzed-expression`, as in JSX.
- An object of variants (`tv({ base, variants })`, `cva({ base })`) is read by its values; the names of the variants
  chosen (`defaultVariants`, the conditions of `compoundVariants`) are no classes.
- Reading the callee of every call of a file costs what the file is long, not its square.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from tests.test_verify_jsx_run import _project, _verify, enterprise  # noqa: F401  (module fixture)
from uxui_cli.config import DEFAULT_CLASS_MERGE_FUNCTIONS
from uxui_cli.verify import UNANALYZED_EXPRESSION, ClassTokenFact, jsx_facts

SOURCE_TEXT = "uxui_cli.verify.adapters.jsx_parse.SourceText.text"

TV = (*DEFAULT_CLASS_MERGE_FUNCTIONS, "tv", "tw.merge", "make")


def _read(text: str, file: str = "src/a.tsx") -> tuple[list[str], int]:
    source = jsx_facts(text, file, TV)
    return ([f.raw for f in source.facts if isinstance(f, ClassTokenFact)],
            len(source.diagnostics_of(UNANALYZED_EXPRESSION)))


@pytest.mark.parametrize(("text", "classes", "unanalyzed"), [
    ("React.createElement('div', { className: 'bg-red-500 p-4' });", ["bg-red-500", "p-4"], 0),
    ("createElement(Box, { class: on ? 'flex' : 'grid' }, 'x');", ["flex", "grid"], 0),
    ("React.cloneElement(child, { className: cn('flex', on && 'grid') });", ["flex", "grid"], 0),
    ("createElement('div', { className: cls });", [], 1),
    ("createElement('div', { className });", [], 1),
    ("createElement('div', { ...props, className: 'flex' });", ["flex"], 1),
    ("createElement(Box, props);", [], 1),
    ("createElement(Box, { iconClassName: 'flex' });", ["flex"], 0),
    ("createElement(Box, { iconClassName: name });", [], 1),
    ("createElement(Box, { onClick() {}, id, title: 'flex' });", [], 0),
    ("createElement('div', null, 'x');", [], 0),
    ("document.createElement('div');", [], 0),
    ("styled.div.attrs({ className: 'bg-red-500' })`margin: 0;`;", ["bg-red-500"], 0),
    ("styled(Box).attrs((p) => ({ className: 'flex', size: p.size }))``;", ["flex"], 0),
    ("styled.div.attrs({ type: 'button' })``;", [], 0),
    ("styled.div.attrs((p) => { return make2(p); })``;", [], 1),
    ("el.className = 'bg-red-500';", ["bg-red-500"], 0),
    ("el.className += on ? ' flex' : '';", ["flex"], 0),
    ("el.className = cls;", [], 1),
    ("if (el.className === 'flex') go(el.className);", [], 0),
    ("el.classList.add('bg-red-500', 'flex');", ["bg-red-500", "flex"], 0),
    ("el?.classList.toggle('flex', isOn);", ["flex"], 0),
    ("el.classList.replace('flex', 'grid');", ["grid"], 0),
    ("el.classList.remove(cls); el.classList.contains(cls);", [], 0),
    ("el.classList.add(...names);", [], 1),
    ("set.add(name); el.id = name;", [], 0),
])
@pytest.mark.parametrize("file", ["src/a.tsx", "src/a.ts"])
def test_class_outside_a_jsx_attribute_is_read_or_counted(text: str, classes: list[str], unanalyzed: int,
                                                          file: str) -> None:
    assert _read(text, file) == (classes, unanalyzed)


def test_ts_files_giving_classes_are_not_prefiltered(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    env, _ = _verify(_project(enterprise, tmp_path, {
        "src/dom.ts": "export const f = (el: Element) => el.classList.add('bg-red-500');\n",
        "src/make.ts": "export const g = () => createElement('p', { class: 'bg-red-500' });\n",
        "src/name.ts": "export const h = (el: Element, c: string) => { el.className = c; };\n",
        "src/plain.ts": "export const a = 1;\n"}))
    assert {i["file"] for i in env["issues"]} == {"src/dom.ts", "src/make.ts"}
    assert [p["file"] for p in env["partialFiles"]] == ["src/name.ts"]
    assert (env["tsFilesScanned"], env["tsFilesPrefiltered"]) == (3, 1)


# --- variant configs ------------------------------------------------------------------------------------------

@pytest.mark.parametrize("name", ["tv", "cva", "make"])
def test_object_of_variants_is_read_by_its_values(name: str) -> None:
    text = (f"{name}({{ base: 'bg-red-500 p-4', slots: {{ icon: ['flex', on && 'grid'] }},"
            " variants: { size: { sm: 'p-2', lg: { icon: 'p-8' } } } });")
    assert _read(text) == (["bg-red-500", "p-4", "flex", "grid", "p-2", "p-8"], 0)


@pytest.mark.parametrize(("text", "classes", "unanalyzed"), [
    ("tv({ base: styles });", [], 1), ("cva({ base: styles });", [], 1), ("tv({ ...shared });", [], 1),
    ("tv({ base: 'flex' }, { twMerge: false });", ["flex"], 0),
    ("clsx({ base: isBase, variants: hasVariants, 'p-4': on });", ["base", "variants", "p-4"], 0),
    ("cn({ flex: on }, 'grid');", ["flex", "grid"], 0),
])
def test_object_that_is_no_static_variants_config(text: str, classes: list[str], unanalyzed: int) -> None:
    source = jsx_facts(text, "src/a.tsx", TV)
    raws = [f.raw for f in source.facts if isinstance(f, ClassTokenFact) and f.raw != "twMerge"]
    assert (raws, len(source.diagnostics_of(UNANALYZED_EXPRESSION))) == (classes, unanalyzed)


@pytest.mark.parametrize("call", ["cva('flex', {CONFIG})", "tv({CONFIG})"])
def test_chosen_variant_names_are_no_classes(call: str) -> None:
    config = ("{ variants: { v: { shadow: 'grid' } }, defaultVariants: { v: 'rounded', t: 'text', s: chosen },"
              " compoundVariants: [{ v: 'shadow', t: ['border'], u: chosen, class: 'hidden' },"
              " { v: 'text', className: ['block', { icon: 'inline' }] }] }")
    classes, unanalyzed = _read(call.replace("{CONFIG}", config))
    assert [c for c in classes if c != "flex"] == ["grid", "hidden", "block", "icon"] and unanalyzed == 0


@pytest.mark.parametrize("compound", ["shared", "[...shared]", "[{ ...shared }]", "[{ v: 'x', class: cls }]"])
def test_compound_variants_not_static_are_counted(compound: str) -> None:
    assert _read(f"cva('flex', {{ compoundVariants: {compound} }});") == (["flex"], 1)


# --- cost of the callees --------------------------------------------------------------------------------------

@pytest.mark.parametrize("name", ["cn", "tw.merge", "tw\n  .merge"])
def test_merge_function_names_are_matched_as_before(name: str) -> None:
    assert _read(f"{name}('flex');") == (["flex"], 0)
    assert _read(f"(function () {{ return {name}('flex'); }})();") == (["flex"], 0)


@pytest.mark.parametrize("name", ["x.cn", "tw?.merge", "cn.x", "tw", "a.tw.merge"])
def test_other_callees_are_no_merge_function(name: str) -> None:
    assert _read(f"{name}('flex');") == ([], 0)


SHAPES = {"iife": lambda n: "(function () {" + "cn('flex');" * n + "})();",
          "chain": lambda n: "z" + ".object(1)" * n + ";"}


@pytest.mark.parametrize("shape", sorted(SHAPES))
def test_reading_callees_grows_with_the_file(shape: str, monkeypatch: pytest.MonkeyPatch) -> None:
    spent = [0]

    def text(self: Any, node: Any) -> str:
        spent[0] += node.end_byte - node.start_byte + 1
        return str(self.bytes[node.start_byte:node.end_byte].decode("utf-8", "replace"))

    monkeypatch.setattr(SOURCE_TEXT, text)
    costs = []
    for n in (200, 800):
        spent[0] = 0
        jsx_facts(SHAPES[shape](n), "src/a.tsx")
        costs.append(spent[0])
    assert costs[1] < costs[0] * 6  # four times the text: linear is 4, quadratic 16
