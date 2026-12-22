"""Story 6.9b follow-up (AD-11; security review, ReDoS): the regex-based sweep lexers run in linear time.

- CSS preprocessor lines (`name: value`, mixin calls, `/* … */` comments) and markup start tags (attributes) are read
  without a backtracking blow-up: a pathological line under the cap is lexed within a time bound, and the result of an
  ordinary line is unchanged (value without its `;`, attribute values).
- A file holding a line over `SWEEP_MAX_LINE_CHARS` in a regex-lexed suffix is never lexed: `NOT_RUN` /
  `SOURCE_FILE_REFUSED`, so the run is not `PASS`. A tinycss2-read `.css` file with a long line is still swept.
"""
from __future__ import annotations

import time
from pathlib import Path

import pytest

from tests.app_scope_repos import enterprise_fixture
from tests.sweep_repos import sweep_issues, sweep_repo, verify
from uxui_cli.verify import SWEEP_MAX_LINE_CHARS, css_sweep, markup_sweep

# Seconds a pathological line of `PATHOLOGICAL` characters may take (the quadratic patterns took minutes; a linear
# scan takes milliseconds, the bound leaves room for a slow CI machine).
TIME_BOUND_SECONDS = 2.0
PATHOLOGICAL = SWEEP_MAX_LINE_CHARS - 100  # under the cap: the lexer itself must be fast
REFUSED = "SOURCE_FILE_REFUSED"
NO_STRUCTURAL: frozenset[tuple[float, str]] = frozenset()


@pytest.fixture(scope="module")
def enterprise(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return enterprise_fixture(tmp_path_factory)


def _timed(run: object) -> float:
    start = time.perf_counter()
    assert callable(run)
    run()
    return time.perf_counter() - start


@pytest.mark.parametrize("line", [
    "a:" + " " * PATHOLOGICAL + "x",
    "a: b" + " " * PATHOLOGICAL + ";x",
    "@include m(" + ") " * (PATHOLOGICAL // 2) + "x",
    "/*" * (PATHOLOGICAL // 2),
    "a: " + "/* " * (PATHOLOGICAL // 3),
], ids=["declaration-spaces", "declaration-semicolon", "mixin-parens", "open-comments", "value-comments"])
def test_css_preprocessor_lines_lex_in_linear_time(line: str) -> None:
    assert _timed(lambda: css_sweep(line + "\n", ".scss", NO_STRUCTURAL)) < TIME_BOUND_SECONDS


@pytest.mark.parametrize("tag", [
    "<a " + "b" * PATHOLOGICAL + ">",
    "<a " + "b=" * (PATHOLOGICAL // 2) + ">",
    '<a b="' + "c" * PATHOLOGICAL + ">",
], ids=["name-run", "equals-run", "unclosed-quote"])
def test_markup_start_tags_lex_in_linear_time(tag: str) -> None:
    assert _timed(lambda: markup_sweep(tag + "\n", ".html", NO_STRUCTURAL)) < TIME_BOUND_SECONDS


def test_ordinary_lines_keep_their_literals() -> None:
    scss = css_sweep("$brand:  #ff0000 ;\n.x { color: #00ff00; }\n@include m(#0000ff);\n", ".scss", NO_STRUCTURAL)
    assert [(h.line, h.column, h.literal) for h in scss.hits] == [
        (1, 10, "#ff0000"), (2, 13, "#00ff00"), (3, 12, "#0000ff")]
    html = markup_sweep('<div bgcolor="#123456" data-x=a=b class="p-[13px]">\n', ".html", NO_STRUCTURAL)
    assert [(h.line, h.column, h.literal) for h in html.hits] == [(1, 15, "#123456"), (1, 45, "13px")]


@pytest.mark.parametrize("rel, text", [
    ("src/long.scss", "$x: " + "a" * (SWEEP_MAX_LINE_CHARS + 1) + ";\n"),
    ("src/long.html", "<p>" + "a" * (SWEEP_MAX_LINE_CHARS + 1) + "</p>\n"),
])
def test_line_over_the_cap_is_not_run_never_clean(enterprise: Path, tmp_path: Path, rel: str, text: str) -> None:
    env, _ = verify(sweep_repo(enterprise, tmp_path / "repo", {rel: text}))
    assert {"file": rel, "status": "NOT_RUN", "reasonCode": REFUSED} in env["notRunFiles"]
    assert env["status"] != "PASS" and not [i for i in sweep_issues(env) if i["file"] == rel]


def test_long_line_in_a_tinycss_file_is_still_swept(enterprise: Path, tmp_path: Path) -> None:
    text = ".a { color: #ff0000; }" + " " * (SWEEP_MAX_LINE_CHARS + 1) + "\n"
    env, _ = verify(sweep_repo(enterprise, tmp_path / "repo", {"src/min.css": text}))
    assert not [e for e in env["notRunFiles"] if e["file"] == "src/min.css"]
    assert [i["line"] for i in env["issues"] if i["file"] == "src/min.css"] == [1]  # one Issue (dedupe, Story 6.9b)
