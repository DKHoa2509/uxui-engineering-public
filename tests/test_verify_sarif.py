"""Story 3.7 (FR-12; AD-5, AD-12): `uxui verify --format sarif` and the one Issue fingerprint function.

Staged Reference consumer `enterprise`, run in process through `uxui_cli.main`. Every SARIF document is validated
against the OASIS SARIF 2.1.0 schema kept in `tests/schemas/` (never downloaded).
"""
from __future__ import annotations

import hashlib
import json
import shutil
import unicodedata
from pathlib import Path
from typing import Any
from urllib.parse import unquote

import jsonschema
import pytest

from tests.exception_fixtures import live_expires  # Story 6.9: at most 365 days ahead
from tests.regression import build_fixtures
from uxui_cli.kernel import verify_envelope_errors
from uxui_cli.main import main
from uxui_cli.verify import FINGERPRINT_KEY, css_facts, issue_fingerprint

ROOT = Path(__file__).resolve().parents[1]
SARIF_SCHEMA = json.loads((ROOT / "tests" / "schemas" / "sarif-schema-2.1.0.json").read_text(encoding="utf-8"))
RAW_COLOR_CSS = "\n.s37-invalid { color:#abc; }\n"
MISSING_ALT_HTML = '<img src="app.css">'
EXCEPTION_CSS = "\n.test-exception { padding:13px; }\n"
EXCEPTION_ENTRY = {"id": "EX-TEST", "ruleId": "FND-001", "file": "src/app.css", "property": "padding", "value": "13px",
                   "reason": "Fixture", "owner": "A", "reviewer": "B", "expires": live_expires(), "mitigation": "Fixture"}
RUN_FIELDS = ("status", "reasonCode", "conformanceGaps")


@pytest.fixture(scope="module")
def enterprise(tmp_path_factory: pytest.TempPathFactory) -> Path:
    _dist, fixtures = build_fixtures(ROOT, tmp_path_factory.mktemp("s37"))
    return fixtures / "enterprise"


def _copy(src: Path, dest: Path) -> Path:
    shutil.copytree(src, dest)
    return dest


def _append(path: Path, text: str) -> None:
    path.write_text(path.read_text(encoding="utf-8") + text, encoding="utf-8")


def _with_two_issues(repo: Path) -> Path:
    _append(repo / "src" / "app.css", RAW_COLOR_CSS)
    html = repo / "src" / "index.html"
    html.write_text(html.read_text(encoding="utf-8").replace("</body>", MISSING_ALT_HTML + "</body>", 1), encoding="utf-8")
    return repo


def _json(capsys: pytest.CaptureFixture[str], repo: Path) -> tuple[int, dict[str, Any]]:
    code = main(["verify", "--project", str(repo), "--json"])
    env: dict[str, Any] = json.loads(capsys.readouterr().out)
    return code, env


def _sarif(capsys: pytest.CaptureFixture[str], repo: Path, *argv: str) -> tuple[int, dict[str, Any]]:
    code = main(["verify", "--project", str(repo), "--format", "sarif", *argv])
    out = capsys.readouterr().out
    doc: dict[str, Any] = json.loads(out)  # stdout holds exactly one document
    jsonschema.Draft4Validator(SARIF_SCHEMA).validate(doc)
    assert doc["version"] == "2.1.0" and len(doc["runs"]) == 1
    return code, doc


def _uri(location: dict[str, Any]) -> str:
    return unquote(location["physicalLocation"]["artifactLocation"]["uri"])


# --- AC 1: SARIF of the Reference consumer with two Issues -----------------------------------------------------------


def test_story_3_7_sarif_of_two_issues_is_valid_and_exits_like_json(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _with_two_issues(_copy(enterprise, tmp_path / "two"))
    json_code, env = _json(capsys, repo)
    assert env["status"] == "FAIL" and len(env["issues"]) == 2, env["issues"]
    assert verify_envelope_errors(env) == []  # Issue items: checkId, snippet, fingerprint (kernel schema)
    code, doc = _sarif(capsys, repo)
    assert code == json_code == 1
    run = doc["runs"][0]
    assert run["invocations"][0]["exitCode"] == code
    assert len(run["results"]) == 2
    for issue, result in zip(env["issues"], run["results"], strict=True):
        assert result["ruleId"] == issue["ruleId"]
        (location,) = result["locations"]
        uri = _uri(location)
        assert uri == issue["file"] and not uri.startswith("/") and "\\" not in uri
        assert location["physicalLocation"]["artifactLocation"]["uriBaseId"] == "%SRCROOT%"
        assert result["partialFingerprints"] == {"uxuiFingerprint/v1": issue["fingerprint"]}
    assert FINGERPRINT_KEY == "uxuiFingerprint/v1"
    assert {r["id"] for r in run["tool"]["driver"]["rules"]} == {"FND-001", "A11Y-005"}


def test_story_3_7_format_json_is_the_envelope(enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _copy(enterprise, tmp_path / "fmt")
    code = main(["verify", "--project", str(repo), "--format", "json"])
    env = json.loads(capsys.readouterr().out)
    assert (code, env["status"], env["exitCode"]) == (0, "PASS", 0)


def test_story_3_7_sarif_of_an_error_envelope(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, doc = _sarif(capsys, tmp_path)  # no design.config.json: MISSING_CONFIG, ERROR, exit 2
    invocation = doc["runs"][0]["invocations"][0]
    assert code == 2 and invocation["executionSuccessful"] is False and invocation["exitCode"] == 2
    assert (invocation["properties"]["status"], invocation["properties"]["reasonCode"]) == ("ERROR", "MISSING_CONFIG")
    assert invocation["toolExecutionNotifications"][0]["descriptor"] == {"id": "MISSING_CONFIG"}
    assert doc["runs"][0]["results"] == []


# --- AC 2: line shifts do not change the fingerprint ----------------------------------------------------------------


def test_story_3_7_fingerprint_survives_ten_blank_lines_above(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _copy(enterprise, tmp_path / "shift")
    css = repo / "src" / "app.css"
    _append(css, RAW_COLOR_CSS)
    _code, before = _json(capsys, repo)
    text = css.read_text(encoding="utf-8")
    css.write_text(text.replace(".s37-invalid", "\n" * 10 + ".s37-invalid", 1), encoding="utf-8")
    _code, after = _json(capsys, repo)
    (i1,), (i2,) = before["issues"], after["issues"]
    assert i2["line"] == i1["line"] + 10
    assert i2["fingerprint"] == i1["fingerprint"]


# --- AC 3: one function, Windows/NFD path == POSIX/NFC path ---------------------------------------------------------


def test_story_3_7_fingerprint_of_windows_nfd_path_equals_posix_nfc() -> None:
    nfd = unicodedata.normalize("NFD", "src\\thành-phần.css")
    nfc = unicodedata.normalize("NFC", "src/thành-phần.css")
    assert nfd != nfc.replace("/", "\\")  # the two inputs really differ
    snippet = "color: #abc"
    windows = issue_fingerprint("FND-001", "css-design-values", nfd, snippet, 1)
    posix = issue_fingerprint("FND-001", "css-design-values", nfc, snippet, 1)
    encoded = json.dumps(["FND-001", "css-design-values", nfc, snippet, 1], ensure_ascii=False, separators=(",", ":"))
    assert windows == posix == hashlib.sha256(encoded.encode("utf-8")).hexdigest()
    assert len(posix) == 64 and posix == posix.lower()


# --- AC 4: identical snippets differ by occurrence; the adapter gives the snippet ----------------------------------


def test_story_3_7_identical_snippets_get_distinct_fingerprints(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _copy(enterprise, tmp_path / "dup")
    _append(repo / "src" / "app.css", "\n.s37-a { color:#abc; }\n.s37-b { color:#abc; }\n")
    html = repo / "src" / "index.html"
    html.write_text(html.read_text(encoding="utf-8").replace("</body>", '<b id="main">x</b><b id="main">y</b></body>', 1),
                    encoding="utf-8")
    _code, env = _json(capsys, repo)
    by_file: dict[str, list[dict[str, Any]]] = {}
    for issue in env["issues"]:
        by_file.setdefault(issue["file"], []).append(issue)
    for rel, snippet in (("src/app.css", "color: #abc"), ("src/index.html", '<b id="main">')):
        same = [i for i in by_file[rel] if i["snippet"] == snippet]
        assert len(same) == 2, by_file[rel]
        assert same[0]["fingerprint"] != same[1]["fingerprint"]
        assert {i["ruleId"] for i in same} == {same[0]["ruleId"]} and (same[0]["line"], same[0]["column"]) < (same[1]["line"], same[1]["column"])


def test_story_3_7_snippet_and_position_come_from_the_source_adapter() -> None:
    text = ".a {\n  color:   #abc;\n}\n"
    (fact,) = css_facts(text, "a.css").facts
    assert (fact.snippet, fact.line) == ("color: #abc", 2)


# --- AC 5: zero results still say what the run was (AD-5) -----------------------------------------------------------


def _all_unsupported(repo: Path) -> Path:
    for f in (repo / "src").iterdir():
        f.unlink()
    (repo / "src" / "App.vue").write_text("<template><p>x</p></template>\n", encoding="utf-8")
    # Story 6.3: `.tsx` is read by the JSX adapter; a `.svelte` file is still unsupported.
    (repo / "src" / "thành-phần.svelte").write_text("<p>x</p>\n", encoding="utf-8")
    return repo


def _with_exception(repo: Path) -> Path:
    _append(repo / "src" / "app.css", EXCEPTION_CSS)
    cfg = json.loads((repo / "design.config.json").read_text(encoding="utf-8"))
    (repo / cfg["exceptionRegisterRef"]).write_text(json.dumps([EXCEPTION_ENTRY], indent=2) + "\n", encoding="utf-8")
    return repo


@pytest.mark.parametrize(("case", "status"), [("clean", "PASS"), ("unsupported", "NOT_RUN"),
                                              ("exception", "NO_NEW_ISSUES")])
def test_story_3_7_sarif_without_results_carries_status_reason_and_gaps(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], case: str, status: str) -> None:
    repo = _copy(enterprise, tmp_path / case)
    if case == "unsupported":
        _all_unsupported(repo)
    elif case == "exception":
        _with_exception(repo)
    json_code, env = _json(capsys, repo)
    assert env["status"] == status and env["issues"] == []
    code, doc = _sarif(capsys, repo)
    run = doc["runs"][0]
    invocation = run["invocations"][0]
    assert code == json_code and run["results"] == []
    assert {k: invocation["properties"][k] for k in RUN_FIELDS} == {k: env[k] for k in RUN_FIELDS}
    if case == "exception":
        assert env["conformanceGaps"] == [{"code": "EXCEPTIONS_ACTIVE", "count": 1, "detail": "EX-TEST"}]
    notes = invocation["toolExecutionNotifications"]
    unsupported = [(u["file"], u["reasonCode"]) for u in env["unsupportedFiles"]]
    assert [(_uri(n["locations"][0]), n["properties"]["reasonCode"]) for n in notes if n.get("locations")] == unsupported
    if case == "unsupported":
        assert sorted(f for f, _ in unsupported) == ["src/App.vue", "src/thành-phần.svelte"]
        assert {c for _, c in unsupported} == {"UNSUPPORTED_SOURCE_FILE"}
        assert invocation["executionSuccessful"] is False
    else:
        assert invocation["executionSuccessful"] is True


def test_story_3_7_no_check_builds_a_snippet() -> None:
    """Every Issue `snippet` written in `verify` is a fact's `.snippet` (CSS/HTML Source adapter); the one exception is
    the run-level strict-tier Issue, whose fact is the config declaration (`STRICT_TIER_SNIPPET`), (Story 6.9) the
    run-level Issue of an expired exception register entry (`exception: <id>`) and Story 7.3a's `token-contrast` pair
    (`pair_snippet`: App scope, theme and the two roles, AC 1; a pair has no source fact)."""
    import ast

    allowed_names = {"STRICT_TIER_SNIPPET", "expired_snippet", "pair_snippet"}  # Story 6.9: an expired register entry
    found = 0
    for path in sorted((ROOT / "uxui_cli" / "verify").rglob("*.py")):  # Story 6.1: checks/, adapters/ too
        if path.name == "facts_schema.py":  # Story 6.1: the JSON Schema of facts declares the field, builds no Issue
            continue
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if not isinstance(node, ast.Dict):
                continue
            for key, value in zip(node.keys, node.values, strict=True):
                named = isinstance(key, ast.Name) and key.id == "SNIPPET_FIELD"
                literal = isinstance(key, ast.Constant) and key.value == "snippet"
                if not (named or literal):
                    continue
                found += 1
                ok = (isinstance(value, ast.Attribute) and value.attr == "snippet") or (
                    isinstance(value, ast.Name) and value.id in allowed_names)
                assert ok, f"{path.name}:{node.lineno} builds a snippet"
    assert found >= 3  # CSS Check, HTML Check, strict tier
