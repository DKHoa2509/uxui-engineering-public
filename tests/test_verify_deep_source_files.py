"""Audit 2026-12-22, items 26 and 30: one source file nested too deeply, or holding a very long expression, never
stops a verify run.

- Item 26: a file whose CSS nests more brackets than are read (a stylesheet, a `<style>`, a `style` attribute, a
  CSS-in-JS template, a class value, a Tailwind v4 sheet, a preprocessor file) is `NOT_RUN` / `SOURCE_FILE_REFUSED` or
  `PARTIAL`, by name; every other file keeps its Issues. Same in one process and in several, for `full`, `changed` and
  `staged`, and with a warm verify cache. A refused token source leaves its tokens unresolved.
- Item 30: a long `+`, `?:` or `||` chain is read like a short one; only real nesting is refused.
"""
from __future__ import annotations

import shutil
import time
from pathlib import Path
from typing import Any

import pytest

from tests.contrast_fixtures import TOKENS_CSS
from tests.scope_git_repos import commit_all, git
from tests.sweep_repos import set_config, sweep_repo, verify, write
from tests.test_verify_jsx_run import _verify, enterprise  # noqa: F401  (module fixture)
from tests.token_bridge_fixtures import bridged_project, full_bridge_doc, tsx
from uxui_cli.verify import ClassTokenFact, SourceFacts, css_facts, jsx_facts

REFUSED = "SOURCE_FILE_REFUSED"
POOL_THRESHOLD = "uxui_cli.verify.workers.pool.MIN_FILES_PER_WORKER"
DEEP = 600  # the audit's reproduction: past the interpreter's recursion limit
READ = 100  # `MAX_CSS_BRACKET_DEPTH`: still read
LONG = 3000  # operands of a chain; one stack frame per operand is past the recursion limit
LINEAR_SECONDS = 20.0  # far above a linear read of `LONG` operands (under a second), far below a quadratic one
BAD = ".bad { color: #ff0000; }\n"
OTHER = "src/other.css"


def parens(n: int, inner: str = "1") -> str:
    return "(" * n + inner + ")" * n


def deep_css(n: int = DEEP) -> str:
    return f".a {{ width: calc{parens(n)}; }}\n"


DEEP_FILES = {
    "stylesheet value": ("src/deep.css", deep_css()),
    "stylesheet blocks": ("src/deep.css", ".a { " * DEEP + "color: red;" + " }" * DEEP),
    "at-rule prelude": ("src/deep.css", f"@media {parens(DEEP, 'width: 1px')} {{ .a {{ color: red; }} }}"),
    "selector": ("src/deep.css", ":is(" * DEEP + ".a" + ")" * DEEP + " { color: red; }"),
    "tailwind theme": ("src/deep.css", f"@theme {{ --color-x: calc{parens(DEEP)}; }}"),
    "unclosed": ("src/deep.css", ".a { width: " + "(" * DEEP),
    "huge integer": ("src/deep.css", ".a { width: " + "9" * 5000 + "px; }"),
    "html style": ("src/deep.html", f"<!doctype html><html lang='en'><style>{deep_css()}</style></html>"),
    "html style attribute": ("src/deep.html", f"<html lang='en'><p style='width: calc{parens(DEEP)}'>x</p></html>"),
    "vue style": ("src/deep.vue", f"<template><p/></template>\n<style>{deep_css()}</style>\n"),
    "css-in-js": ("src/deep.tsx", f"export const A = styled.div`width: calc{parens(DEEP)};`;\n"),
    "style object": ("src/deep.tsx", f"export const A = () => <p style={{{{ width: 'calc{parens(DEEP)}' }}}} />;\n"),
    "style string": ("src/deep.tsx", f'export const A = () => <p style="width: calc{parens(DEEP)}" />;\n'),
    "class value": ("src/deep.tsx", tsx(f"w-[calc{parens(DEEP)}]")),
    "outside the App scope": ("lib/deep.ts", f"export const s = {{ width: 'calc{parens(DEEP)}' }};\n"),
}


def _named(env: dict[str, Any], key: str = "notRunFiles") -> dict[str, str]:
    return {f["file"]: f["reasonCode"] for f in env[key]}


def _issue_files(env: dict[str, Any]) -> set[str]:
    return {i["file"] for i in env["issues"]}


# --- item 26 --------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("case", DEEP_FILES)
def test_a_deep_file_is_refused_by_name_and_the_others_are_checked(enterprise: Path, tmp_path: Path,  # noqa: F811
                                                                   case: str) -> None:
    rel, text = DEEP_FILES[case]
    env, code = verify(sweep_repo(enterprise, tmp_path / "repo", {rel: text, OTHER: BAD}))
    assert (env["status"], code) == ("FAIL", 1)
    assert _named(env)[rel] == REFUSED and _issue_files(env) == {OTHER}
    (sources,) = [env["fileReasonCodeSources"][REFUSED]]
    assert sources["files"] == 1 and "raw-literal-sweep:safe-read" not in sources["bySource"]


def test_a_deep_file_alone_is_never_pass(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    env, _ = verify(sweep_repo(enterprise, tmp_path / "repo", {"src/deep.css": deep_css()}))
    assert env["status"] == "PARTIAL" and _named(env) == {"src/deep.css": REFUSED}


@pytest.mark.parametrize("text", [f"$a: {parens(DEEP)};\n.a {{ color: #ff0000; }}\n",
                                  ".a { " * DEEP + "color: #ff0000;" + " }" * DEEP])
def test_a_deep_preprocessor_file_never_stops_the_run(enterprise: Path, tmp_path: Path,  # noqa: F811
                                                      text: str) -> None:
    env, _ = verify(sweep_repo(enterprise, tmp_path / "repo", {"src/deep.scss": text, OTHER: BAD}))
    assert OTHER in _issue_files(env)
    assert "src/deep.scss" in {f["file"] for f in env["unsupportedFiles"]}  # File UI no adapter reads: never `PASS`


@pytest.mark.parametrize("text", [
    deep_css(READ - 1), f".a {{ width: 1px; }} /* {'(' * DEEP} */", f".a {{ content: \"{'(' * DEEP}\"; }}",
    ".a { width: calc(1px); }\n" * DEEP, f".a {{ background: url({'%28' * DEEP}); }}"])
def test_what_is_read_is_not_refused(text: str) -> None:
    source = css_facts(text, "a.css")
    assert source.facts and not source.diagnostics


def test_deepest_values_are_read_by_every_reader(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    """The limit itself fits the recursion limit in each reader, `READ` brackets counted from the text it parses."""
    value = "calc" + parens(READ - 1)
    files = {"src/a.css": deep_css(READ - 2),
             "src/a.html": f"<html lang='en'><style>{deep_css(READ - 1)}</style></html>",
             "src/a.tsx": f"export const A = styled.div`width: {value};`;\n" + tsx(f"w-[{value}]").replace("A", "B")
             + f"export const C = () => <p style={{{{ width: '{value}' }}}} />;\n"}
    env, _ = verify(sweep_repo(enterprise, tmp_path / "repo", files))
    assert env["notRunFiles"] == [] and _issue_files(env) <= set(files)


def test_workers_and_cache_give_the_same_refusal(enterprise: Path, tmp_path: Path,  # noqa: F811
                                                 monkeypatch: pytest.MonkeyPatch) -> None:
    files = {"src/deep.css": deep_css(), "src/deep.tsx": DEEP_FILES["css-in-js"][1], OTHER: BAD,
             "src/chain.ts": f"export const x = [{'[' * DEEP}'#ff0000'{']' * DEEP}];\n"}
    repo = sweep_repo(enterprise, tmp_path / "repo", files, verify={"workers": 1})
    cold, _ = verify(repo)
    warm, _ = verify(repo)
    monkeypatch.setattr(POOL_THRESHOLD, 1)
    set_config(repo, verify={"workers": 2})
    pool, _ = verify(repo)
    for env in (cold, warm, pool):
        deep = {f: c for f, c in _named(env).items() if "deep" in f}
        assert deep == {"src/deep.css": REFUSED, "src/deep.tsx": REFUSED}
        assert env["issues"] == cold["issues"] and OTHER in _issue_files(env)


@pytest.mark.parametrize("scope", ["changed", "staged"])
def test_narrow_scopes_name_the_deep_file(enterprise: Path, tmp_path: Path, scope: str) -> None:  # noqa: F811
    repo = sweep_repo(enterprise, tmp_path / "repo")
    git(repo, "init", "-q")
    commit_all(repo)
    write(repo, {"src/deep.css": deep_css(), OTHER: BAD})
    git(repo, "add", "-A")
    env, _ = verify(repo, scope=scope)
    assert _named(env) == {"src/deep.css": REFUSED} and _issue_files(env) == {OTHER}


def test_a_deep_token_source_leaves_its_tokens_unresolved(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    repo = bridged_project(enterprise, tmp_path, {"src/other.tsx": tsx("bg-[#ff0000]")}, full_bridge_doc())
    ok, _ = _verify(repo)
    assert ok["contrastPairsEvaluated"] > 0
    css = repo / TOKENS_CSS
    css.write_text(css.read_text(encoding="utf-8") + deep_css(), encoding="utf-8")
    env, _ = _verify(repo)
    assert _named(env)[TOKENS_CSS] == REFUSED and "src/other.tsx" in _issue_files(env)
    assert env["contrastPairsEvaluated"] == 0 and env["contrastPairsNotEvaluated"] > 0
    reasons = {t["reason"] for s in env["tokenContrast"] for t in s["unresolvedTokens"]}
    assert len(reasons) == 1 and TOKENS_CSS in reasons.pop()


@pytest.mark.parametrize(("text", "status"), [
    (DEEP_FILES["style string"][1], "ERROR"), (f"const s = {{ width: 'calc{parens(DEEP)}' }};\n", "N/A")])
def test_no_ui_still_sees_jsx_in_a_deep_file(enterprise: Path, tmp_path: Path, text: str,  # noqa: F811
                                             status: str) -> None:
    repo = sweep_repo(enterprise, tmp_path / "repo", platform="no-ui", profiles=[], sourceRoots=[], adapters=[],
                      accessibility={"target": "not-applicable", "scope": ["no-ui-backend-only"]})
    shutil.rmtree(repo / "src")
    write(repo, {"lib/server.js": text})
    env, _ = verify(repo)
    assert env["status"] == status, env


# --- item 30 --------------------------------------------------------------------------------------------------

def _classes(source: SourceFacts) -> list[str]:
    return [f.raw for f in source.facts if isinstance(f, ClassTokenFact)]


def _names(prefix: str = "") -> list[str]:
    return [f"{prefix}x{i}" for i in range(LONG)]


@pytest.mark.parametrize(("make", "dynamic"), [
    (lambda names: " + ".join(f"'{n} '" for n in names), 0),
    (lambda names: "".join(f"c ? '{n}' : " for n in names[:-1]) + f"'{names[-1]}'", 0),
    (lambda names: " || ".join(f"'{n}'" for n in names), 0),
    (lambda names: " + ".join(f"'{n} '" for n in names) + " + dynamic", 1),
], ids=["concatenation", "ternary", "logical", "dynamic end"])
@pytest.mark.parametrize("call", ["{}", "cn({})"])
def test_a_long_class_chain_is_read_in_order(make: Any, dynamic: int, call: str) -> None:
    names = _names()
    started = time.monotonic()
    source = jsx_facts(f"export const A = () => <p className={{{call.format(make(names))}}} />;\n", "a.tsx")
    assert _classes(source) == names
    assert len(source.diagnostics_of("unanalyzed-expression")) == dynamic
    assert time.monotonic() - started < LINEAR_SECONDS


@pytest.mark.parametrize(("expression", "literals", "partial"), [
    (" + ".join(["''"] * LONG + ["'#ff0000'"]), ["#ff0000"], 0),
    ("c ? '#ff0000' : " * LONG + "'#00ff00'", ["#ff0000"] * LONG + ["#00ff00"], 0),
    (" || ".join(["'#ff0000'"] * LONG), ["#ff0000"] * LONG, 1),  # one unanalyzed place, as with two operands
], ids=["concatenation", "ternary", "logical"])
def test_a_long_chain_of_values_is_swept_like_a_short_one(enterprise: Path, tmp_path: Path,  # noqa: F811
                                                          expression: str, literals: list[str], partial: int) -> None:
    started = time.monotonic()
    files = {"src/a.ts": f"export const s = {{ color: {expression} }};\n"}
    env, _ = verify(sweep_repo(enterprise, tmp_path / "repo", files))
    assert [i["literal"] for i in env["issues"] if i["file"] == "src/a.ts"] == literals
    assert env["notRunFiles"] == [] and env["unanalyzedClassExpressions"] == partial
    assert time.monotonic() - started < LINEAR_SECONDS


@pytest.mark.parametrize("expression", [
    parens(DEEP, "'p-4'"), "cn(" * DEEP + "'p-4'" + ")" * DEEP, "cn(" + "[" * DEEP + "'p-4'" + "]" * DEEP + ")",
    "`${" * DEEP + "'p-4'" + "}`" * DEEP], ids=["parentheses", "calls", "arrays", "templates"])
def test_code_nested_too_deeply_is_never_a_clean_file(enterprise: Path, tmp_path: Path,  # noqa: F811
                                                      expression: str) -> None:
    files = {"src/deep.tsx": f"export const A = () => <p className={{{expression}}} />;\n", OTHER: BAD}
    env, _ = verify(sweep_repo(enterprise, tmp_path / "repo", files))
    assert _issue_files(env) == {OTHER}
    assert "src/deep.tsx" in {**_named(env), **_named(env, "partialFiles")}
