"""Audit 2026-12-22, items 38, 52 and 93: a source file whose content or name is not UTF-8, and huge color numbers.

- Item 38: a file a Source adapter reads whose content is not UTF-8 stops the run (`INVALID_INPUT`, exit 2, as
  alpha.1) and the message names the file; a file only the sweep reads is `NOT_RUN` / `SOURCE_FILE_REFUSED`.
- Item 52: a file whose name is not UTF-8 (git gives such names; macOS cannot create them, so they are put in the
  index) is refused by name, its bytes written `%XX`; the other files keep their Issues.
- Item 93: a color function with numbers out of range never raises.
"""
from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path
from typing import Any

import pytest

from tests.contrast_fixtures import TOKENS_CSS
from tests.scope_git_repos import commit_all, git, verify_env
from tests.sweep_repos import sweep_repo, verify, write
from tests.test_verify_jsx_run import _verify, enterprise  # noqa: F401  (module fixture)
from tests.token_bridge_fixtures import bridged_project, full_bridge_doc, tsx
from uxui_cli.tokens import Rgba, parse_color

REFUSED = "SOURCE_FILE_REFUSED"
NOT_UTF8 = b".a { color: #ff0000; } /* \xe9 */\n"
RAW = ".a { color: #ff0000; }\n"
BAD_NAME, SHOWN = b"src/caf\xe9.css", "src/caf%E9.css"


def _git_repo(enterprise: Path, tmp_path: Path, files: dict[str, str] | None = None, **cfg: Any) -> Path:  # noqa: F811
    repo = sweep_repo(enterprise, tmp_path / "repo", files, **cfg)
    git(repo, "init", "-q")
    commit_all(repo)
    return repo


def _index_file(repo: Path, name: bytes, text: str = RAW) -> None:
    """Put a file in the index only: the disk of macOS refuses the name."""
    oid = subprocess.run(["git", "hash-object", "-w", "--stdin"], cwd=repo, input=text.encode(), check=True,
                         capture_output=True).stdout.strip().decode()
    # Through stdin: Windows takes only Unicode text as a command argument.
    subprocess.run(["git", "update-index", "-z", "--index-info"], cwd=repo, check=True, capture_output=True,
                   input=b"100644 " + oid.encode() + b"\t" + name + b"\0")


def _refused(env: dict[str, Any]) -> list[str]:
    return [f["file"] for f in env["notRunFiles"] if f["reasonCode"] == REFUSED]


def _message(env: dict[str, Any]) -> str:
    return str(env["error"])


# --- item 38 --------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("scope", ["full", "changed", "staged"])
def test_a_file_that_is_not_utf8_is_named(enterprise: Path, tmp_path: Path, scope: str) -> None:  # noqa: F811
    repo = _git_repo(enterprise, tmp_path)
    (repo / "src" / "legacy.css").write_bytes(NOT_UTF8)
    git(repo, "add", "-A")
    env, code = verify(repo, scope=scope)
    assert (env["status"], code, env["reasonCode"]) == ("ERROR", 2, "INVALID_INPUT")
    assert _message(env).startswith("src/legacy.css: ") and "can't decode byte 0xe9" in _message(env)


def test_a_staged_token_source_that_is_not_utf8_is_named(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    repo = bridged_project(enterprise, tmp_path, {"src/a.tsx": tsx("p-4")}, full_bridge_doc())
    git(repo, "init", "-q")
    commit_all(repo)
    (repo / TOKENS_CSS).write_bytes(NOT_UTF8)
    git(repo, "add", "-A")
    env, code = verify(repo, scope="staged")
    assert (code, env["reasonCode"]) == (2, "INVALID_INPUT") and _message(env).startswith(f"{TOKENS_CSS}: ")


def test_a_swept_file_that_is_not_utf8_is_not_silent(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    repo = sweep_repo(enterprise, tmp_path / "repo", {"src/other.css": RAW})
    (repo / "lib").mkdir(exist_ok=True)
    (repo / "lib" / "legacy.css").write_bytes(NOT_UTF8)
    env, _ = verify(repo)
    assert _refused(env) == ["lib/legacy.css"] and {i["file"] for i in env["issues"]} == {"src/other.css"}


# --- item 52 --------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("scope", ["full", "staged"])
@pytest.mark.parametrize("sweep", [True, False])
def test_a_file_name_that_is_not_utf8_is_refused_by_name(enterprise: Path, tmp_path: Path,  # noqa: F811
                                                         capsys: pytest.CaptureFixture[str], scope: str,
                                                         sweep: bool) -> None:
    disabled = {"enabled": False, "reason": "Fixture", "replacedBy": "manual review"}
    off = {} if sweep else {"checks": {"raw-literal-sweep": disabled}}
    repo = _git_repo(enterprise, tmp_path, **off)
    write(repo, {"src/other.css": RAW})
    git(repo, "add", "-A")
    _index_file(repo, BAD_NAME)
    code, env = verify_env(capsys, repo, "--scope", scope)  # the CLI: the Envelope is printed
    assert (env["status"], code) == ("FAIL", 1) and {i["file"] for i in env["issues"]} == {"src/other.css"}
    # Without the sweep, a file missing from the work tree is a deleted file, as for any other name.
    assert _refused(env) == ([SHOWN] if sweep or scope == "staged" else [])


def test_a_bad_name_alone_is_never_pass(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    repo = _git_repo(enterprise, tmp_path)
    _index_file(repo, BAD_NAME)
    env, _ = verify(repo, scope="staged")
    assert env["status"] not in ("PASS", "NO_NEW_ISSUES", "N/A") and _refused(env) == [SHOWN]


def test_a_bad_name_on_disk_is_refused_by_name(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    repo = _git_repo(enterprise, tmp_path)
    try:
        (repo / os.fsdecode(BAD_NAME)).write_text(RAW, encoding="utf-8")
    except (OSError, UnicodeDecodeError):  # macOS refuses the name, Windows has no such names
        pytest.skip("this file system takes only UTF-8 names")
    for scope in ("full", "changed"):
        env, _ = verify(repo, scope=scope)
        assert _refused(env) == [SHOWN] and env["issues"] == []


def test_accented_names_are_checked(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    repo = _git_repo(enterprise, tmp_path, {"src/café.css": RAW})
    env, _ = verify(repo)
    assert _refused(env) == [] and {i["file"] for i in env["issues"]} == {"src/café.css"}


# --- item 93 --------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("text", [
    "oklch(1e200 0.1 20)", "oklch(0.5 1e200 20)", "oklch(0.5 1e999 20)", "oklch(0.5 0.1 1e999)",
    "oklch(0.5 0.1 1e999deg)", "oklch(-1e200 0.1 20)", "oklch(0.5 0.1 1e308turn)",
    "hsl(1e999 50% 50%)", "hsl(20 1e308% 1e308%)",
    "rgb(1e999 0 0)", "rgb(0 0 0 / 1e999)", "1e999 50% 50%", f"oklch({'9' * 400} 0.1 20)"])
def test_huge_color_numbers_never_raise(text: str) -> None:
    color = parse_color(text)
    assert color is None or all(0 <= c <= 1 for c in (color.r, color.g, color.b, color.a))


def test_oklch_lightness_and_chroma_are_clamped_as_css_does() -> None:
    assert parse_color("oklch(5 0 0)") == parse_color("oklch(1 0 0)") == Rgba(1.0, 1.0, 1.0)
    assert parse_color("oklch(1e200 0 0)") == Rgba(1.0, 1.0, 1.0)
    assert parse_color("oklch(-3 0 0)") == Rgba(0.0, 0.0, 0.0)
    assert parse_color("oklch(0.5 -0.2 20)") == parse_color("oklch(0.5 0 20)")


def test_a_huge_color_token_does_not_stop_the_run(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    repo = bridged_project(enterprise, tmp_path, {"src/other.tsx": tsx("bg-[#ff0000]")}, full_bridge_doc())
    css = (repo / TOKENS_CSS).read_text(encoding="utf-8")
    (repo / TOKENS_CSS).write_text(css + ":root { --foreground: oklch(0.5 1e200 20); }\n", encoding="utf-8")
    env, _ = _verify(repo)
    assert "src/other.tsx" in {i["file"] for i in env["issues"]} and env["contrastPairsNotEvaluated"] > 0
    json.dumps(env, allow_nan=False)
