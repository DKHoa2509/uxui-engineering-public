"""E2E-01 and E2E-02 regression (Story 6.2; FR-21; AD-5): one unsupported file or a CSS-only project still gets checked.

`baseline-cli` proof: only `tests.ledger` helpers and alpha.1 commands and flags (`init --project --artifact --sha256
--apply --json`, `verify --project --json`). The Release artifact is an alpha.1-format ZIP of the consumer content of
the Framework under test (as in `test_verify_changed_scope_baseline.py`).

alpha.1 stopped the whole run as `NOT RUN` when one file under `sourceRoots` had a suffix it could not read (a `.vue`
next to a CSS file with a raw color), and refused a `--scope full` run that had CSS but no HTML file, so neither
project ever reported the CSS Issue. After Story 6.2 both runs are `FAIL` (exit 1) with the CSS Issue.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from tests.ledger.cli import run_cli
from tests.ledger.constants import finding_marker
from tests.ledger.fake_release import build_fake_consumer_zip
from tests.test_verify_changed_scope_baseline import APP_CSS, INDEX_HTML, VERSION, _envelope, _release_source

RAW_COLOR_CSS = ".bad{color:#ff0000}\n"
VUE_REL = "src/Page.vue"
TSX_REL = "src/Page.tsx"
UNREAD_TEXT = {VUE_REL: "<template><p>Page</p></template>\n", TSX_REL: "export const Page = () => <main />;\n"}


def _installed(tmp_path: Path, files: dict[str, str]) -> tuple[Path, Path]:
    artifact, digest = build_fake_consumer_zip(tmp_path / "dist", VERSION, source=_release_source(tmp_path / "release-src"))
    project = tmp_path / "web-app"
    for rel, text in files.items():
        (project / rel).parent.mkdir(parents=True, exist_ok=True)
        (project / rel).write_text(text, encoding="utf-8", newline="\n")
    init = run_cli("init", "--project", project, "--artifact", artifact, "--sha256", digest, "--apply", "--json")
    assert init.returncode == 0, init.stdout + init.stderr
    return project, artifact


def _verify(project: Path, artifact: Path) -> tuple[tuple[Any, int, list[tuple[Any, Any]]], dict[str, Any]]:
    # Story 3.3 (AD-4): the fake release is trusted the way the release step trusts a real one (runner catalog).
    proc = run_cli("verify", "--project", project, "--json", trust_zips=(artifact,))
    env = _envelope(proc)
    issues = [(i.get("ruleId"), i.get("file")) for i in env.get("issues", [])]
    return (env.get("status"), proc.returncode, issues), env


@pytest.mark.parametrize("rel", [VUE_REL, TSX_REL])
def test_e2e_01_unsupported_file_next_to_failing_css_is_not_not_run(tmp_path: Path, rel: str) -> None:
    project, artifact = _installed(tmp_path, {"src/index.html": INDEX_HTML, "src/app.css": APP_CSS + RAW_COLOR_CSS,
                                              rel: UNREAD_TEXT[rel]})
    observed, env = _verify(project, artifact)
    assert observed == ("FAIL", 1, [("FND-001", "src/app.css")]), f"{finding_marker('E2E-01')} {observed} {env}"
    if rel == VUE_REL:  # `init` seeds the JSX/TSX Source adapter for a `.tsx` file (Story 5.3), none for `.vue`
        listed = [u.get("file") for u in env.get("unsupportedFiles", [])]
        assert listed == [VUE_REL], f"{finding_marker('E2E-01')} {listed} {env}"


def test_e2e_02_css_only_project_is_checked_without_html(tmp_path: Path) -> None:
    project, artifact = _installed(tmp_path, {"src/app.css": APP_CSS + RAW_COLOR_CSS})
    observed, env = _verify(project, artifact)
    assert observed == ("FAIL", 1, [("FND-001", "src/app.css")]), f"{finding_marker('E2E-02')} {observed} {env}"


A11Y_TSX = "export const Page = ({ go }) => <main><img src=\"a.png\" /><div onClick={go}>x</div></main>;\n"


def test_e2e_01_tsx_accessibility_issues_are_reported(tmp_path: Path) -> None:
    """Story 6.5 (FR-22): the JSX elements of a `.tsx` are checked: `<img>` without `alt` and a click handler on a
    `div` are `A11Y-005` Issues of that file (alpha.1 stopped the run as `NOT RUN` on the `.tsx`)."""
    project, artifact = _installed(tmp_path, {"src/index.html": INDEX_HTML, "src/app.css": APP_CSS, TSX_REL: A11Y_TSX})
    observed, env = _verify(project, artifact)
    assert observed == ("FAIL", 1, [("A11Y-005", TSX_REL), ("A11Y-005", TSX_REL)]), \
        f"{finding_marker('E2E-01')} {observed} {env}"
    checks = sorted(i.get("checkId") for i in env.get("issues", []))
    assert checks == ["click-non-interactive", "img-alt"], f"{finding_marker('E2E-01')} {checks} {env}"
