"""Audit 2026-12-22 item 22 (FR-51, FR-57; AD-5, AD-14): what the CSS adapter could not read of a `tokenSources` file no
App scope owns keeps `token-contrast` from being decided: another Check never sees that file."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from tests.contrast_fixtures import TOKENS_CSS
from tests.test_verify_jsx_run import _verify, enterprise  # noqa: F401  (module fixture)
from tests.token_bridge_fixtures import bridged_project, full_bridge_doc
from uxui_cli.verify import TOKEN_CONTRAST_CHECK_ID

PACKAGE_CSS = "packages/ui/t.css"
CAUSE = "token-source-partly-read"
FILES = {"src/a.tsx": "export const A = () => <div />;\n"}


def _run(enterprise: Path, tmp_path: Path, css: str) -> tuple[dict[str, Any], int]:  # noqa: F811
    doc = full_bridge_doc(tokenSources=[PACKAGE_CSS])
    return _verify(bridged_project(enterprise, tmp_path, {**FILES, PACKAGE_CSS: css}, doc))


@pytest.mark.parametrize(("css", "line"), [
    ("\n@variant dark { :root { --foreground: #000000; } }\n", 2),
    (":root { --x: 1px }\n@plugin \"theme\" {\n --foreground: #000;\n}\n", 2),
    ("@import url(https://cdn.example.com/tokens.css);\n", 1),
    (".a { color } }\n:root { --foreground #000; }\n", 1),
    (":root { " + ".a { " * 40 + "--foreground: #000;" + " }" * 40 + " }\n", 1),
])
def test_an_unread_part_makes_token_contrast_not_run(enterprise: Path, tmp_path: Path, css: str,  # noqa: F811
                                                     line: int) -> None:
    env, code = _run(enterprise, tmp_path, css)
    assert (env["status"], code) == ("PARTIAL", 0) and "TOKEN_UNRESOLVED" in env["reasonCodes"]
    items = [i for i in env["contrastDiagnostics"]["items"] if i["cause"] == CAUSE]
    assert items and {(i["checkId"], i["file"], i["appScope"]) for i in items} == {
        (TOKEN_CONTRAST_CHECK_ID, PACKAGE_CSS, "web")}
    assert items[0]["line"] == line and all(i["reasonCode"] == "TOKEN_UNRESOLVED" for i in items)


@pytest.mark.parametrize("css", [
    ":root { --unused: 1px; }\n",
    "@custom-variant dark (&:is(.dark *));\n@plugin \"x\";\n:root { --unused: 1px; }\n",  # nothing a token could be in
    "@font-feature-values Font One { @styleset { nice: 12; } }\n",
    "@media (min-width: calc(1rem + 1px)) { .a { opacity: 1; } }\n.a { @apply bg-nowhere; margin: theme(x); }\n",
    '@charset "utf-8";\n@import "./other.css";\n',
])
def test_what_holds_no_token_changes_nothing(enterprise: Path, tmp_path: Path, css: str) -> None:  # noqa: F811
    env, code = _run(enterprise, tmp_path, css)
    assert (env["status"], code, env["contrastDiagnostics"]["total"]) == ("NO_NEW_ISSUES", 0, 0), env["reasonCodes"]


def test_an_undeclared_selector_in_a_nested_media_is_still_named(enterprise: Path, tmp_path: Path  # noqa: F811
                                                                 ) -> None:
    env, _ = _run(enterprise, tmp_path, ":root { @media (min-width: 1px) { --foreground: #ffffff; } }\n")
    assert env["status"] == "PARTIAL" and "TOKEN_THEME_UNDECLARED" in env["reasonCodes"]


def test_a_source_no_app_scope_reads_does_not_matter(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    doc = full_bridge_doc(scopes=[{"name": "web", "mappings": {}}])
    assert doc["tokenSources"] == [TOKENS_CSS]
    env, _ = _verify(bridged_project(enterprise, tmp_path, {**FILES, PACKAGE_CSS: "@variant d { --foreground: #000; }\n"},
                                     doc))
    assert env["contrastDiagnostics"]["total"] == 0
