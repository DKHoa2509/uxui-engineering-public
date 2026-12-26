"""Story 8.7 AC 6 (FR-32, FR-2; AD-6, AD-8): a Managed block or managed file that differs only in line endings is
unchanged (owner decision 2026-12-13); a real edit is not.

`update` on the six-line alpha.1 block, unedited and edited: `tests/test_alpha1_install_synthetic.py`.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from uxui_cli import hosts
from uxui_cli.kernel import ConflictError, sha256_bytes
from uxui_cli.lifecycle import (MANAGED, MODIFIED_MANAGED, classify, detect_managed_drift, merge_managed_block,
                                remove_managed_block)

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
