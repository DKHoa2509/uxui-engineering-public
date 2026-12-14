"""Story 8.7 AC 6 (FR-32, FR-2; AD-6, AD-8): `update` replaces the six-line alpha.1 Managed block, and stops on one
the user edited. Owner decision 2026-12-13: a block or managed file that differs only in line endings is unchanged.

The alpha.1 repo is built by the CLI at `PRE_MOVE_COMMIT` (`tests.lifecycle_parity`) from the fixture Release r1; the
current CLI then updates it to r2 (as in `tests/test_skill_projection_migration.py`).
"""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path
from typing import Any

import pytest

from tests.conftest import _make_sample_web_repo
from tests.generated.workspace import is_git_checkout
from tests.ledger.cli import run_cli
from tests.lifecycle_parity import pre_move_code_root
from uxui_cli import hosts
from uxui_cli.kernel import ConflictError, sha256_bytes
from uxui_cli.lifecycle import (MANAGED, MODIFIED_MANAGED, classify, detect_managed_drift, merge_managed_block,
                                remove_managed_block)

START_MARKER, END_MARKER = '<!-- uxui:managed:start id="uxui-core" -->', '<!-- uxui:managed:end id="uxui-core" -->'
EXIT_CONFLICT = 4
ALPHA1_LAST_LINE = "- Do not edit generated files under `vendor/rulebook/` or `.uxui/lock.json` manually."
needs_git = pytest.mark.skipif(not is_git_checkout(), reason="needs a git checkout of the Framework")


def _cli(cwd: Path, *args: str, code_root: Path | None = None) -> tuple[int, dict[str, Any]]:
    r = run_cli(*args, "--json", cwd=cwd, code_root=code_root)
    return r.returncode, json.loads(r.stdout)


def _block(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    return text[text.index(START_MARKER):text.index(END_MARKER)]


@pytest.fixture(scope="module")
def alpha1_repo(tmp_path_factory: pytest.TempPathFactory, two_releases: dict) -> Path:
    base = tmp_path_factory.mktemp("alpha1-block")
    repo = _make_sample_web_repo(base / "fixture")
    (repo / "CLAUDE.md").write_text("# Team notes\n", encoding="utf-8")
    r1 = two_releases["r1"]
    code, env = _cli(base, "init", "--project", str(repo), "--agents", "claude", "--artifact", str(r1["consumerZip"]),
                     "--sha256", r1["consumerZipSha256"], "--apply", code_root=pre_move_code_root(base / "alpha1-cli"))
    assert code == 0, env
    block = _block(repo / "CLAUDE.md")
    assert block.rstrip("\n").endswith(ALPHA1_LAST_LINE) and len(block.strip("\n").split("\n")) == 8  # marker + 7
    return repo


def _update(tmp_path: Path, repo: Path, rel: dict) -> tuple[int, dict[str, Any]]:
    r2 = rel["r2"]
    return _cli(tmp_path, "update", "--project", str(repo), "--to", r2["version"], "--artifact", str(r2["consumerZip"]),
                "--sha256", r2["consumerZipSha256"], "--apply")


@needs_git
@pytest.mark.history_parity
def test_story_8_7_update_replaces_the_alpha1_block_with_the_three_section_block(
    tmp_path: Path, alpha1_repo: Path, two_releases: dict
) -> None:
    repo = tmp_path / "web-app"
    shutil.copytree(alpha1_repo, repo, symlinks=True)
    code, env = _update(tmp_path, repo, two_releases)
    assert code == 0, env
    body = _block(repo / "CLAUDE.md")[len(START_MARKER):].strip("\n")
    assert hosts.managed_body_errors(body) == []
    assert (repo / "CLAUDE.md").read_text(encoding="utf-8").startswith("# Team notes\n")


@needs_git
@pytest.mark.history_parity
def test_story_8_7_update_stops_on_a_hand_edited_alpha1_block(
    tmp_path: Path, alpha1_repo: Path, two_releases: dict
) -> None:
    repo = tmp_path / "web-app"
    shutil.copytree(alpha1_repo, repo, symlinks=True)
    claude = repo / "CLAUDE.md"
    claude.write_text(claude.read_text(encoding="utf-8").replace(ALPHA1_LAST_LINE, "- My own rule."), encoding="utf-8")
    before = hashlib.sha256(claude.read_bytes()).hexdigest()
    code, env = _update(tmp_path, repo, two_releases)
    assert code == EXIT_CONFLICT and env["reasonCode"] == "MODIFIED_MANAGED_BLOCK", env
    assert hashlib.sha256(claude.read_bytes()).hexdigest() == before


# --- owner decision 2026-12-13: line endings only is not a modification ------------------------------------

BODY = hosts.managed_instruction_body("4.0.0-alpha.3", ["claude"], [], ())


def render_managed_block(body: str) -> str:
    """The block text as lifecycle writes it into an empty file (markers included, no trailing newline)."""
    return merge_managed_block(None, body, rel="CLAUDE.md", expected_prev_block_sha=None)[0].decode("utf-8").rstrip("\n")


def test_story_8_7_crlf_only_block_is_neither_modified_nor_a_collision(tmp_path: Path) -> None:
    lf_block = render_managed_block(BODY)
    recorded = sha256_bytes(lf_block.encode("utf-8"))
    crlf_file = ("# Notes\r\n\r\n" + lf_block.replace("\n", "\r\n") + "\r\n").encode("utf-8")
    newer = hosts.managed_instruction_body("4.0.0-alpha.4", ["claude"], [], ())
    out, _ = merge_managed_block(crlf_file, newer, rel="CLAUDE.md", expected_prev_block_sha=recorded)
    assert b"4.0.0-alpha.4" in out and out.startswith(b"# Notes\r\n")
    assert merge_managed_block(crlf_file, BODY, rel="CLAUDE.md", expected_prev_block_sha=None)[0] == crlf_file
    assert remove_managed_block(crlf_file, rel="CLAUDE.md", expected_block_sha=recorded) == (b"# Notes\r\n", True)
    (tmp_path / "CLAUDE.md").write_bytes(crlf_file)
    manifest = {"files": {}, "managedBlocks": {"CLAUDE.md": {"blockSha256": recorded, "markerId": "uxui-core"}}}
    drift = detect_managed_drift(tmp_path, manifest)
    assert drift == {"modified": [], "missing": []}


def test_story_8_7_a_real_edit_is_still_modified_and_binary_is_exact() -> None:
    recorded = sha256_bytes(render_managed_block(BODY).encode("utf-8"))
    edited = render_managed_block(BODY.replace("Runtime version", "Runtime release")).encode("utf-8")
    with pytest.raises(ConflictError) as e:
        merge_managed_block(edited, BODY + "\n- extra", rel="CLAUDE.md", expected_prev_block_sha=recorded)
    assert e.value.reason_code == "MODIFIED_MANAGED_BLOCK"
    text, binary = b"a\nb\n", b"a\nb\x00\n"
    manifest = {"files": {"t.md": {"sha256": sha256_bytes(text)}, "b.bin": {"sha256": sha256_bytes(binary)}}}
    crlf_text, crlf_binary = text.replace(b"\n", b"\r\n"), binary.replace(b"\n", b"\r\n")
    assert classify("t.md", sha256_bytes(crlf_text), manifest, (), data=crlf_text) == MANAGED
    assert classify("b.bin", sha256_bytes(crlf_binary), manifest, (), data=crlf_binary) == MODIFIED_MANAGED
    # Recovery passes no data: the exact comparison stays.
    assert classify("t.md", sha256_bytes(crlf_text), manifest, ()) == MODIFIED_MANAGED
