"""alpha.13 items 3c and 3d: the summary and the pages of a verify Envelope, and what a refused `--release` tells to change.

- the summary of a 600-file project is under 12 KB, whatever its Issues, paths and messages; what is left out is counted;
- `--format summary`, `--part`, MCP `part`/`page` are views of one run: same status, same exit code, nothing lost over the pages;
- `verify --json` keeps the whole Envelope; `releaseBlockers` names the config key per conformance gap.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tests.app_scope_repos import app_scope_repo, enterprise_fixture, read_config, release_repo, verify, write_config
from uxui_cli.config import convert_config
from uxui_cli.frameworkdata import bundled_trust_catalog
from uxui_cli.kernel import dump_json
from uxui_cli.main import main
from uxui_cli.mcp import UxuiMcpServer
from uxui_cli.verify import FULL_PART, SUMMARY_PART, VERIFY_PARTS, envelope_part

FILES = 600
ISSUES = 20  # shown by the summary
PAGE = 50
MAX_BYTES = 12_000


@pytest.fixture(scope="module")
def enterprise(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return enterprise_fixture(tmp_path_factory)


@pytest.fixture(scope="module")
def large(enterprise: Path, tmp_path_factory: pytest.TempPathFactory) -> Path:
    """600 File UI: raw colors in CSS, classes that cannot be read in TSX, pages without a landmark, Vue and PHP files."""
    repo = release_repo(enterprise, tmp_path_factory.mktemp("large") / "r")
    texts = {".css": ".p { color: #ff0000; padding: 13px }\n.p:hover { background: #123456 }\n",
             ".tsx": "export const A = (p: any) => <div className={p.c} style={{ color: '#123456' }}>x</div>;\n",
             ".jsx": "export const B = () => <button className=\"p-[13px]\">Save</button>;\n",
             ".html": "<!doctype html><title>x</title><img src=a><div onclick=\"x()\">a</div>\n",
             ".vue": "<template><p>x</p></template>\n", ".php": "<?php ?><p>x</p>\n"}
    for i in range(FILES):
        suffix = list(texts)[i % len(texts)]
        path = repo / "src" / f"feature-{i % 40:02d}" / "components" / f"part-{i:03d}{suffix}"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(texts[suffix], encoding="utf-8")
    write_config(repo, {**convert_config(read_config(repo))[0], "adapters": ["css-html", "jsx"]})
    return repo


def _cli(capsys: pytest.CaptureFixture[str], repo: Path, *argv: str) -> tuple[int, str]:
    code = main(["verify", "--project", str(repo), *argv])
    return code, capsys.readouterr().out


def test_the_summary_of_600_files_is_under_12_kb_and_counts_what_it_leaves_out(
        large: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, env = verify(capsys, large)
    asked, text = _cli(capsys, large, "--format", "summary")
    out = json.loads(text)
    assert len(text.encode()) < MAX_BYTES and len(dump_json(env).encode()) > 20 * MAX_BYTES
    assert (asked, out["exitCode"], out["status"], out["reasonCodes"]) == (code, code, env["status"], env["reasonCodes"])
    assert (code, env["status"], out["checkedFileCount"]) == (1, "FAIL", len(env["checkedFiles"]))
    assert out["issueCount"] == len(env["issues"]) == sum(out["issuesByCheck"].values())
    assert [(i["file"], i["line"], i["ruleId"]) for i in out["issues"]] == [
        (i["file"], i["line"], i["ruleId"]) for i in env["issues"][:ISSUES]]
    assert out["partialFiles"]["byReason"] == {"CLASS_EXPRESSION_UNANALYZED": 100}
    assert out["unsupportedFiles"]["bySuffix"] == {".php": 100, ".vue": 100}
    assert out["notes"]["hoverOutsideMedia"] == 100
    cut = out["cut"]
    assert (cut["issues"], cut["partialFiles"], cut["unsupportedFiles"]) == (len(env["issues"]) - ISSUES, 100, 200)
    assert len(out["issuesByFolder"]) + cut["issueFolders"] == len({Path(i["file"]).parent for i in env["issues"]})


def test_mcp_gives_the_summary_by_default_and_every_issue_over_the_pages(
        large: Path, capsys: pytest.CaptureFixture[str]) -> None:
    server = UxuiMcpServer(large, trust_catalog=bundled_trust_catalog())  # as `uxui mcp serve` starts it
    _code, env = verify(capsys, large)
    summary, is_error = server._call_tool("uxui_verify", {})
    assert is_error is False and summary == envelope_part(env, SUMMARY_PART)
    first, _ = server._call_tool("uxui_verify", {"part": "issues"})
    second, _ = server._call_tool("uxui_verify", {"part": "issues", "page": 2})
    assert first["items"] + second["items"] == env["issues"][:2 * PAGE]
    assert (first["total"], first["listDigest"]) == (len(env["issues"]), second["listDigest"])
    pages = [envelope_part(env, "issues", n) for n in range(1, first["pageCount"] + 1)]
    assert [i for p in pages for i in p["items"]] == env["issues"]
    full, _ = server._call_tool("uxui_verify", {"part": FULL_PART})
    assert full["issues"] == env["issues"] and set(full) == set(env)


def _envelope(issues: int, **more: Any) -> dict[str, Any]:
    long = "directory-with-a-long-name/" * 8
    return {"status": "FAIL", "exitCode": 1, "reasonCodes": [], **more, "issues": [
        {"checkId": "c", "ruleId": "R-1", "file": f"{long}{i}/a.css", "line": i, "message": "m" * 5_000, "value": "v" * 5_000}
        for i in range(issues)]}


def test_long_paths_and_messages_never_break_the_size() -> None:
    env = _envelope(200, conformanceGaps=[{"code": "SCOPE_EXCLUDED", "count": 1, "detail": "d" * 9_000}] * 50)
    out = envelope_part(env, SUMMARY_PART)
    assert len(dump_json(out).encode()) <= MAX_BYTES
    assert out["issues"] and out["cut"]["issues"] == 200 - len(out["issues"]) and out["cut"]["conformanceGaps"] == 40
    assert len(env["issues"][0]["message"]) == 5_000  # the Envelope itself is not changed


def test_the_summary_of_a_package_or_minimal_envelope_is_safe() -> None:
    package = {"mode": "package", "status": "PASS", "result": {"checks": [1, 2]}}
    assert envelope_part(package, SUMMARY_PART) == package
    assert envelope_part({"status": "PASS"}, SUMMARY_PART)["cut"] == {}
    for part in VERIFY_PARTS:
        assert envelope_part({"status": "PASS"}, part)["status"] == "PASS"


def test_errors_keep_their_exit_code_in_every_view(enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = release_repo(enterprise, tmp_path / "r")
    code, text = _cli(capsys, repo, "--part", "issues", "--page", "0", "--json")
    assert (code, json.loads(text)["reasonCode"]) == (2, "INVALID_INPUT")
    assert _cli(capsys, repo, "--part", "issues", "--format", "sarif")[0] == 2
    code, text = _cli(capsys, repo / "missing", "--format", "summary")
    assert code == 2 and json.loads(text)["status"] == "ERROR"
    code, text = _cli(capsys, repo, "--part", "issues", "--page", "9", "--json")
    assert json.loads(text)["conformanceGaps"] == []  # every page carries the gaps of the run
    assert code == 0 and (json.loads(text)["items"], json.loads(text)["pageCount"]) == ([], 1)


# --- 3d ---------------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("lock", [True, False])
@pytest.mark.parametrize(("change", "paths"), [
    ({"status": "draft"}, ["/status"]), ({"status": "draft", "owner": "TBD"}, ["/owner", "/status"])])
def test_an_unapproved_config_names_the_keys_to_change(enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str],
                                                       lock: bool, change: dict[str, str], paths: list[str]) -> None:
    repo = release_repo(enterprise, tmp_path / "r")
    write_config(repo, {**read_config(repo), **change})
    if not lock:
        (repo / ".uxui" / "lock.json").unlink()
    code, env = verify(capsys, repo, "--release")
    assert (code, env["reasonCode"], env["configPaths"]) == (2, "CONFIG_INVALID", paths), env
    assert env["error"].startswith("Unapproved config/owner") and "design.config.json" in env["error"]
    assert 'set `status` to "approved" (now "draft")' in env["error"] and "releaseBlockers" not in env


def _blockers(env: dict[str, Any]) -> list[tuple[str, list[str]]]:
    return [(b["reasonCode"], b["configKeys"]) for b in env["releaseBlockers"]]


def test_a_refused_release_names_the_config_key_of_each_gap(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = app_scope_repo(enterprise, tmp_path / "r")
    (repo / "legacy" / "old.css").write_text("a { margin: 0 }\n", encoding="utf-8")  # the sweep reads it too
    (repo / "other").mkdir()
    (repo / "other" / "a.css").write_text("a { margin: 0 }\n", encoding="utf-8")
    (repo / "src" / "a.jsx").write_text("export const A = () => <p>x</p>;\n", encoding="utf-8")
    write_config(repo, {**read_config(repo), "checks": {"img-alt": {"enabled": False, "reason": "r", "replacedBy": "review"}}})
    code, env = verify(capsys, repo, "--release")
    assert code == 3 and env["certifiesFullRepo"] is False
    assert sorted(_blockers(env)) == [
        ("CHECKS_DISABLED", ["checks.img-alt.enabled", "scopes[].checks.img-alt.enabled"]),
        ("SCOPE_EXCLUDED", ["scopes[].inScope"]), ("SCOPE_EXCLUDED", ["sourceRoots", "scopes[].sourceRoots"]),
        ("UNSUPPORTED_SOURCE_FILE", ["adapters", "scopes[].adapters"])], env["releaseBlockers"]
    _asked, text = _cli(capsys, repo, "--release", "--format", "summary")
    assert json.loads(text)["releaseBlockers"] == env["releaseBlockers"]


def test_only_a_refused_release_has_blockers_and_no_key_is_invented(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = release_repo(enterprise, tmp_path / "r")
    code, env = verify(capsys, repo, "--release")
    assert code == 0 and "releaseBlockers" not in env
    (repo / "src" / "page.php").write_text("<p>x</p>\n", encoding="utf-8")
    assert "releaseBlockers" not in verify(capsys, repo)[1]
    (blocker,) = verify(capsys, repo, "--release")[1]["releaseBlockers"]
    assert (blocker["reasonCode"], blocker["configKeys"]) == ("UNSUPPORTED_SOURCE_FILE", [])
    assert blocker["fix"].startswith("No config key changes this")
