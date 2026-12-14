"""Story 3.4a (FR-12, AD-5, audit MV-15): `uxui verify` takes status and exit code from Reason codes.

Staged Reference consumer `enterprise` (Runtime in `vendor/rulebook`), run through `uxui_cli.main`. Story 2.12
(AD-9): the Pin is the Lock's only, so the `--release` and Pin cases write a Lock pinning that Runtime.
Covers the ERROR status of INVALID_SCOPE / MISSING_CONFIG, the `--release` scope rule (owner decision
2026-12-12), the four alpha.1 cases R1 keeps, and the removal of the message-text classification.
"""
from __future__ import annotations

import ast
import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest

from tests.regression import build_fixtures
from uxui_cli.frameworkdata import build_init_lock, installed_runtime_digest, lock_file, manifest_sha256, write_lock
from uxui_cli.main import main

ROOT = Path(__file__).resolve().parents[1]
VERIFY_DIR = ROOT / "uxui_cli" / "verify"
# Message fragments alpha.1 matched to choose an exit code (`uxui_cli/verifier.py:_classify_failure`).
CLASSIFY_NEEDLES = ("schema", "config", "placeholder", "pin mismatch", "manifest")


@pytest.fixture(scope="module")
def enterprise(tmp_path_factory: pytest.TempPathFactory) -> Path:
    _dist, fixtures = build_fixtures(ROOT, tmp_path_factory.mktemp("s34a"))
    return fixtures / "enterprise"


def _copy(src: Path, dest: Path) -> Path:
    shutil.copytree(src, dest)
    return dest


def _edit_config(repo: Path, **changes: Any) -> None:
    p = repo / "design.config.json"
    cfg = json.loads(p.read_text(encoding="utf-8"))
    cfg.update(changes)
    p.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")


def _write_lock(repo: Path, **override: Any) -> None:
    """A Lock pinning the staged Runtime (`--release` needs one); `override` edits its Pin."""
    vendor = repo / "vendor" / "rulebook"
    version = json.loads((vendor / "MANIFEST.json").read_text(encoding="utf-8"))["version"]
    lock = build_init_lock(version, hosts=[], asset_name="verify-fixture", asset_sha256=None,
                           manifest_sha256=manifest_sha256(vendor), runtime_digest=installed_runtime_digest(vendor))
    write_lock(lock_file(repo), {**lock, **override})


def _verify(capsys: pytest.CaptureFixture[str], *argv: str) -> tuple[int, dict[str, Any]]:
    code = main(["verify", *argv, "--json"])
    out = capsys.readouterr().out
    return code, json.loads(out)


def _outcome(code: int, env: dict[str, Any]) -> tuple[int, str, str | None]:
    assert env["exitCode"] == code
    return code, env["status"], env.get("reasonCode")


def _git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)


# --- INVALID_SCOPE / MISSING_CONFIG print ERROR -------------------------------------------------------------


def test_story_3_4a_missing_config_text_does_not_decide_status_or_exit(
        tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch) -> None:
    assert _outcome(*_verify(capsys, "--project", str(tmp_path))) == (2, "ERROR", "MISSING_CONFIG")
    # Words alpha.1 matched on ("schema", "pin mismatch", "manifest") no longer move the exit code.
    monkeypatch.setattr("uxui_cli.verify.run.MISSING_CONFIG_MESSAGE", "schema pin mismatch in manifest {config}")
    code, env = _verify(capsys, "--project", str(tmp_path))
    assert env["error"].startswith("schema pin mismatch")
    assert _outcome(code, env) == (2, "ERROR", "MISSING_CONFIG")


@pytest.mark.parametrize("scope", ["changed", "staged"])
def test_story_3_4a_release_needs_full_scope(scope: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (tmp_path / "design.config.json").write_text("{", encoding="utf-8")  # never opened
    assert _outcome(*_verify(capsys, "--project", str(tmp_path), "--scope", scope, "--release")) == (2, "ERROR", "INVALID_SCOPE")


# --- --release only at the git root (AD-5) ------------------------------------------------------------------


def test_story_3_4a_release_refused_in_git_subdirectory(enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = tmp_path / "mono"
    web = _copy(enterprise, repo / "apps" / "web")
    _git(repo, "init", "-q")
    (web / "design.config.json").write_text("{", encoding="utf-8")  # refused before any project file is opened
    assert _outcome(*_verify(capsys, "--project", str(web), "--release")) == (2, "ERROR", "INVALID_SCOPE")


def test_story_3_4a_git_ceiling_does_not_hide_the_enclosing_repo(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch) -> None:
    repo = tmp_path / "mono"
    web = _copy(enterprise, repo / "apps" / "web")
    _git(repo, "init", "-q")
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(web))
    assert _outcome(*_verify(capsys, "--project", str(web), "--release")) == (2, "ERROR", "INVALID_SCOPE")


def test_story_3_4a_release_at_git_root_or_without_git_is_not_refused_for_scope(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    at_root = _copy(enterprise, tmp_path / "at-root")
    _git(at_root, "init", "-q")
    no_git = _copy(enterprise, tmp_path / "no-git")
    for repo in (at_root, no_git):
        _edit_config(repo, status="approved")
        _write_lock(repo)
        assert _outcome(*_verify(capsys, "--project", str(repo), "--release")) == (0, "PASS", None)


def test_story_3_4a_git_present_but_failing_is_no_git(enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _copy(enterprise, tmp_path / "broken-git")
    (repo / ".git").write_text("gitdir: " + str(tmp_path / "missing-git-dir") + "\n", encoding="utf-8")
    assert _outcome(*_verify(capsys, "--project", str(repo), "--release")) == (3, "NOT_RUN", "NO_GIT")


# --- the four alpha.1 cases R1 keeps ------------------------------------------------------------------------


def test_story_3_4a_unsupported_file_makes_run_partial(enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    # Story 6.2 (FR-21): the alpha.1 «one UNSUPPORTED file makes the run NOT_RUN» rule is gone: the file is listed
    # (`UNSUPPORTED`), the other files are checked and the run is PARTIAL. `.ts` is not File UI: not listed at all.
    repo = _copy(enterprise, tmp_path / "vue")
    (repo / "src" / "test.vue").write_text("<template><p/></template>\n", encoding="utf-8")
    (repo / "src" / "test.ts").write_text("export {};\n", encoding="utf-8")
    code, env = _verify(capsys, "--project", str(repo))
    assert _outcome(code, env) == (0, "PARTIAL", "UNSUPPORTED_SOURCE_FILE")
    assert env["unsupportedFiles"] == [{"file": "src/test.vue", "status": "UNSUPPORTED", "reasonCode": "UNSUPPORTED_SOURCE_FILE"}]
    assert "src/app.css" in env["checkedFiles"] and "src/test.ts" not in env["checkedFiles"]


def test_story_3_4a_full_scope_without_html_is_checked(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    # Story 6.2 (FR-21): the R1 «--scope full needs CSS and HTML» rule is gone; `REQUIRED_ADAPTER_EMPTY` is not emitted.
    repo = _copy(enterprise, tmp_path / "no-html")
    (repo / "src" / "index.html").unlink()
    code, env = _verify(capsys, "--project", str(repo))
    assert env["reasonCode"] != "REQUIRED_ADAPTER_EMPTY" and "src/app.css" in env["checkedFiles"]
    assert _outcome(code, env) == (0, "PASS", None)
    _git(repo, "init", "-q")
    _git(repo, "add", "-A")
    _git(repo, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-qm", "base")
    (repo / "src" / "app.css").write_text((repo / "src" / "app.css").read_text(encoding="utf-8") + "\n/* edit */\n",
                                          encoding="utf-8")
    code, env = _verify(capsys, "--project", str(repo), "--scope", "changed")
    assert env.get("reasonCode") != "REQUIRED_ADAPTER_EMPTY" and env["status"] in ("NO_NEW_ISSUES", "FAIL")


def test_story_3_4a_empty_source_roots_is_no_supported_files(enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _copy(enterprise, tmp_path / "empty")
    (repo / "empty").mkdir()
    _edit_config(repo, sourceRoots=["empty"])
    assert _outcome(*_verify(capsys, "--project", str(repo))) == (3, "NOT_RUN", "NO_SUPPORTED_FILES")


def test_story_3_4a_other_adapters_are_config_invalid(enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _copy(enterprise, tmp_path / "adapters")
    _edit_config(repo, adapters=[])
    assert _outcome(*_verify(capsys, "--project", str(repo))) == (2, "ERROR", "CONFIG_INVALID")


def test_story_3_4a_manifest_pin_mismatch_is_blocked(enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _copy(enterprise, tmp_path / "pin")
    _write_lock(repo, runtimeDigest="0" * 64)
    assert _outcome(*_verify(capsys, "--project", str(repo))) == (4, "BLOCKED", "PIN_MISMATCH")


# --- no message-text classification left in verify (MV-15) --------------------------------------------------


def _string_matches_on_messages(tree: ast.AST) -> list[str]:
    hits: list[str] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Compare):
            continue
        operands = [node.left, *node.comparators]
        if not any(isinstance(op, (ast.In, ast.NotIn)) for op in node.ops):
            continue
        for operand in operands:
            if isinstance(operand, ast.Constant) and isinstance(operand.value, str):
                if any(needle in operand.value.lower() for needle in CLASSIFY_NEEDLES):
                    hits.append(f"line {node.lineno}: {operand.value!r}")
    return hits


def test_story_3_4a_verify_never_matches_error_text_to_pick_exit_code() -> None:
    files = sorted(VERIFY_DIR.glob("*.py"))
    assert files
    hits = {f.name: h for f in files if (h := _string_matches_on_messages(ast.parse(f.read_text(encoding="utf-8"))))}
    assert hits == {}
    assert _string_matches_on_messages(ast.parse("if 'config' in low.lower():\n    pass\n"))  # the scan sees it
