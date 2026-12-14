"""Story 6.9b (FR-22, FR-23; AD-5, AD-10, AD-11, AD-12): `raw-literal-sweep` in `uxui verify` runs.

- AC 2: each variant (a)-(l) gives `FAIL` (exit 1, also `--release`) with one `FND-001` Issue at the literal's file,
  line and start column, of the specialized Check when it reported there, else of `raw-literal-sweep`; never `PASS`.
  (h) carries `SCOPE_EXCLUDED` when the excluded directory has File UI.
- AC 3: inside `sourceRoots` a literal gets only the specialized Check's Issue (also `bg-[#123456]`, whose class
  Issue sits at the class); the copy outside `sourceRoots` gets a sweep Issue per literal.
- AC 5: dynamic values give `PARTIAL` / `CLASS_EXPRESSION_UNANALYZED`; `` `#${''}ff0000` `` gives `FAIL`; an
  unparsable `.ts` gives `PARSE_ERROR_RECOVERED`; `platform: no-ui` with JSX in `.js` is `CONFIG_INVALID` (exit 2),
  with only `main.py` `N/A`.
- AC 6: prose fixtures `PASS`; a UI project with only a clean `lib/messages.ts` is `NOT_RUN` / `NO_SUPPORTED_FILES`,
  a raw colour there `FAIL`. Envelope `sweptFileCount` and `checksRun`.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from tests.app_scope_repos import enterprise_fixture
from tests.sweep_repos import RAW_RULE, SWEEP, gap_codes, set_config, sweep_issues, sweep_repo, verify, write

CSS_CHECK = "css-design-values"
SPECIALIZED_OR_SWEEP = {CSS_CHECK, SWEEP}


@pytest.fixture(scope="module")
def enterprise(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return enterprise_fixture(tmp_path_factory)


VARIANTS = [
    ("a", "src/Card.tsx", "export const A = () => <Box sx={{ color: '#ff0000' }} />;\n", "#ff0000", {}),
    ("b", "src/Card.tsx", "export const A = () => <Box bg=\"#f00\" p=\"13px\" />;\n", "#f00", {}),
    ("c", "src/Card.tsx", "export const A = () => <div css={{ color: '#f00' }} />;\n", "#f00", {}),
    ("d", "src/Card.tsx", "export const A = () => <stop stopColor=\"#f00\" />;\n", "#f00", {}),
    ("e", "src/Card.tsx", "export const A = () => <style>{`.x{color:#f00}`}</style>;\n", "#f00", {}),
    ("f", "src/Button.styles.ts", "export const Wrapper = styled.div`\n  color: #ff0000;\n`;\n", "#ff0000", {}),
    ("g", "packages/variants/button.ts", "export const b = cva('bg-[#123456]');\n", "#123456", {}),
    ("h", "src/legacy/Widget.js", "export const W = () => <div style={{ color: '#ff0000' }} />;\n", "#ff0000",
     {"excludeGlobs": ["src/legacy/**"]}),
    ("i", "lib/card-sx.ts", "export const cardSx = { color: '#ff0000' };\n", "#ff0000", {}),
    ("j", "src/Card.tsx", "export const A = () => <Box sx={{ color: 'crimson' }} />;\n", "crimson", {}),
    ("k", "src/Card.tsx", "export const A = () => <Box sx={{ width: 300 }} />;\n", "300", {}),
    ("l", "src/x.css", ".x { color: red }\n", "red", {}),
]


def _place(text: str, literal: str) -> tuple[int, int]:
    for number, line in enumerate(text.splitlines(), start=1):
        if literal in line:
            return number, line.index(literal) + 1
    raise AssertionError(literal)


@pytest.mark.parametrize("release", [False, True], ids=["full", "release"])
@pytest.mark.parametrize("variant, rel, text, literal, cfg", VARIANTS, ids=[v[0] for v in VARIANTS])
def test_story_6_9b_each_variant_fails_with_one_issue_at_the_literal(
        enterprise: Path, tmp_path: Path, variant: str, rel: str, text: str, literal: str, cfg: dict[str, object],
        release: bool) -> None:
    repo = sweep_repo(enterprise, tmp_path / "repo", {rel: text}, release=release, **cfg)
    env, code = verify(repo, release=release)
    assert (env["status"], code) == ("FAIL", 1)
    line, column = _place(text, literal)
    here = [i for i in env["issues"] if (i.get("file"), i.get("line"), i.get("column")) == (rel, line, column)]
    assert len(here) == 1, env["issues"]
    assert here[0]["ruleId"] == RAW_RULE and here[0]["checkId"] in SPECIALIZED_OR_SWEEP
    if here[0]["checkId"] == SWEEP:
        assert here[0]["matchRule"] in {"a", "b", "c", "d", "css"}
    if variant == "h":
        assert env["sweptFileCount"][".js"] >= 1


def test_story_6_9b_excluded_directory_with_file_ui_keeps_scope_excluded(enterprise: Path, tmp_path: Path) -> None:
    files = {"src/legacy/Widget.js": VARIANTS[7][2], "src/legacy/old.css": ".o { margin: 0; }\n"}
    repo = sweep_repo(enterprise, tmp_path / "repo", files, excludeGlobs=["src/legacy/**"])
    env, _ = verify(repo)
    assert env["status"] == "FAIL" and "SCOPE_EXCLUDED" in gap_codes(env)
    assert [(i["file"], i["appScope"]) for i in sweep_issues(env)] == [("src/legacy/Widget.js", None)]


TSX = "export const A = () => <div style={{ color: '#123456' }} className=\"bg-[#123456]\" />;\n"


def test_story_6_9b_specialized_issue_is_not_repeated_and_copy_outside_is_swept(enterprise: Path,
                                                                                 tmp_path: Path) -> None:
    repo = sweep_repo(enterprise, tmp_path / "repo", {"src/A.tsx": TSX, "lib/A.tsx": TSX})
    env, _ = verify(repo)
    inside = [i for i in env["issues"] if i["file"] == "src/A.tsx" and i.get("literal") == "#123456"]
    assert len(inside) == 2 and {i["checkId"] for i in inside} == {CSS_CHECK}
    outside = [i for i in env["issues"] if i["file"] == "lib/A.tsx"]
    assert [(i["checkId"], i["column"]) for i in outside] == [(SWEEP, TSX.index("#123456") + 1),
                                                              (SWEEP, TSX.rindex("#123456") + 1)]


# --- AC 5 ------------------------------------------------------------------------------------------------------------

HIDDEN = [
    ("src/A.tsx", "const BRAND = `#${hex}`;\nexport const A = () => <Box sx={{ color: BRAND }} />;\n", {}),
    ("src/A.tsx", "const BRAND = `#${hex}`;\nexport const A = () => <Box bg={BRAND} />;\n", {}),
    ("src/A.tsx", "const BRAND = `#${hex}`;\nexport const A = () => <div css={{ color: BRAND }} />;\n", {}),
    ("lib/theme.ts", "const BRAND = `#${hex}`;\nexport const t = createTheme({ palette: { primary: { main: BRAND } } });\n",
     {}),
    ("src/legacy/Widget.js", "export const W = ({ hex }) => <div className={`bg-[#${hex}]`} />;\n",
     {"excludeGlobs": ["src/legacy/**"]}),
]


@pytest.mark.parametrize("release", [False, True], ids=["full", "release"])
@pytest.mark.parametrize("rel, text, cfg", HIDDEN, ids=["sx", "bg", "css", "createTheme", "legacy-class"])
def test_story_6_9b_dynamic_values_are_partial_never_pass(enterprise: Path, tmp_path: Path, rel: str, text: str,
                                                          cfg: dict[str, object], release: bool) -> None:
    repo = sweep_repo(enterprise, tmp_path / "repo", {rel: text}, release=release, **cfg)
    env, code = verify(repo, release=release)
    assert env["status"] == "PARTIAL" and env["issues"] == []
    assert "CLASS_EXPRESSION_UNANALYZED" in env["reasonCodes"] and env["unanalyzedClassExpressions"] >= 1
    assert code == (3 if release else 0)


def test_story_6_9b_empty_interpolation_fails(enterprise: Path, tmp_path: Path) -> None:
    text = "export const A = () => <Box sx={{ color: `#${''}ff0000` }} />;\n"
    env, code = verify(sweep_repo(enterprise, tmp_path / "repo", {"src/A.tsx": text}))
    assert (env["status"], code) == ("FAIL", 1) and sweep_issues(env)[0]["literal"] == "#ff0000"


def test_story_6_9b_unparsable_ts_is_partially_checked(enterprise: Path, tmp_path: Path) -> None:
    env, _ = verify(sweep_repo(enterprise, tmp_path / "repo", {"lib/broken.ts": "export const = {{ ;\n"}))
    assert env["status"] == "PARTIAL" and "PARSE_ERROR_RECOVERED" in env["reasonCodes"]
    assert env["partiallyCheckedFiles"] == 1 and env["partialFiles"][0]["file"] == "lib/broken.ts"


NO_UI = {"platform": "no-ui", "profiles": [], "sourceRoots": [], "adapters": [],
         "accessibility": {"target": "not-applicable", "scope": ["no-ui-backend-only"]}}


def test_story_6_9b_no_ui_project_with_jsx_in_js_is_config_invalid(enterprise: Path, tmp_path: Path) -> None:
    repo = sweep_repo(enterprise, tmp_path / "repo")
    set_config(repo, **NO_UI)
    for rel in ("src/app.css", "src/app.js", "src/index.html"):
        (repo / rel).unlink()
    write(repo, {"src/widget.js": "export const W = () => <div />;\n"})
    env, code = verify(repo)
    assert (env["status"], code, env["reasonCode"]) == ("ERROR", 2, "CONFIG_INVALID")
    (repo / "src" / "widget.js").unlink()
    write(repo, {"main.py": "print('x')\n"})
    env, code = verify(repo)
    assert (env["status"], code) == ("N/A", 0)


# --- AC 6 ------------------------------------------------------------------------------------------------------------

PROSE = ("const a = 'Issue #123';\nconst b = 'Tầng #2';\nconst c = 'Phòng #A12';\nconst d = 'chiều rộng 12px';\n"
         "const e = `#${hex}`;\n")
MESSAGES_TSX = PROSE + "export const M = () => <><a href=\"#fff\">Mở</a><span title=\"Issue #123\">Mã</span></>;\n"


@pytest.mark.parametrize("rel, text", [("lib/messages.ts", PROSE), ("src/Messages.tsx", MESSAGES_TSX)],
                         ids=["ts", "tsx"])
def test_story_6_9b_prose_fixtures_pass(enterprise: Path, tmp_path: Path, rel: str, text: str) -> None:
    env, code = verify(sweep_repo(enterprise, tmp_path / "repo", {rel: text}))
    assert (env["status"], code, env["issues"]) == ("PASS", 0, [])
    assert SWEEP in env["checksRun"] and env["sweptFileCount"][Path(rel).suffix] == 1


def test_story_6_9b_positive_literals_fail_with_match_rule_a(enterprise: Path, tmp_path: Path) -> None:
    text = "export const RED = '#ff0000';\nexport const X = '#ff' + '0000';\nexport const B = '1px solid #ccc';\n"
    env, _ = verify(sweep_repo(enterprise, tmp_path / "repo", {"lib/colors.ts": text}))
    assert [(i["line"], i["literal"], i["matchRule"]) for i in sweep_issues(env)] == [
        (1, "#ff0000", "a"), (2, "#ff0000", "a"), (3, "#ccc", "a")]


def test_story_6_9b_ui_project_with_only_a_ts_file(enterprise: Path, tmp_path: Path) -> None:
    repo = sweep_repo(enterprise, tmp_path / "repo", {"lib/messages.ts": PROSE})
    for rel in ("src/app.css", "src/app.js", "src/index.html"):
        (repo / rel).unlink()
    env, code = verify(repo)
    assert (env["status"], env["reasonCode"]) == ("NOT_RUN", "NO_SUPPORTED_FILES")
    write(repo, {"lib/messages.ts": PROSE + "export const RED = '#ff0000';\n"})
    env, code = verify(repo)
    assert (env["status"], code) == ("FAIL", 1) and len(sweep_issues(env)) == 1


def test_story_6_9b_disabled_sweep_is_a_gap_not_a_pass(enterprise: Path, tmp_path: Path) -> None:
    repo = sweep_repo(enterprise, tmp_path / "repo", {"lib/colors.ts": "export const RED = '#ff0000';\n"})
    set_config(repo, checks={SWEEP: {"enabled": False, "reason": "migration", "replacedBy": "manual review"}})
    env, _ = verify(repo)
    assert env["status"] != "PASS" and "CHECKS_DISABLED" in gap_codes(env)
