"""Story 1.3 AC 4 (TP-17): `.gitattributes` forces LF, so checked-out text bytes equal the git blobs.

Runs on every OS of the CI matrix; on the Windows runner git's default is `core.autocrlf=true`, the
case this guards. Files with local, uncommitted edits (reported by `git diff`) are left out.
"""
from __future__ import annotations

import pytest

from tests.generated import ROOT, git, is_git_checkout

pytestmark = pytest.mark.skipif(not is_git_checkout(), reason="needs a git checkout of the Framework")
# Hash batch size for `git hash-object`; keeps each argv far below Windows' command-line limit.
HASH_BATCH = 100


def _text_attr(paths: list[str]) -> dict[str, str]:
    out = git(ROOT, "check-attr", "-z", "text", "--", *paths).stdout.split("\0")
    return {out[i]: out[i + 2] for i in range(0, len(out) - 2, 3)}


def test_tp17_gitattributes_forces_lf_and_marks_binaries() -> None:
    lines = (ROOT / ".gitattributes").read_text(encoding="utf-8").splitlines()
    assert "* text=auto eol=lf" in lines
    assert lines.index("* text=auto eol=lf") < lines.index("tests/ledger/fake-consumer/** -text")
    assert "*.png binary" in lines and "*.zip binary" in lines
    eol = git(ROOT, "check-attr", "eol", "--", "rule-index.json").stdout
    assert eol.strip().endswith("eol: lf")


def test_tp17_checked_out_text_files_match_git_blob_hashes() -> None:
    staged = git(ROOT, "ls-files", "-s", "-z").stdout.split("\0")
    blobs = {e.split("\t", 1)[1]: e.split()[1] for e in staged if e}
    edited = set(git(ROOT, "diff", "--name-only", "-z").stdout.split("\0"))
    paths = sorted(p for p in blobs if p not in edited and (ROOT / p).is_file())
    attrs = _text_attr(paths)
    text_paths = [p for p in paths if attrs.get(p) != "unset"]
    assert len(text_paths) > len(paths) // 2, "expected most tracked files to be text"
    mismatched: list[str] = []
    for i in range(0, len(text_paths), HASH_BATCH):
        batch = text_paths[i:i + HASH_BATCH]
        disk = git(ROOT, "hash-object", "--no-filters", "--", *batch).stdout.split()
        mismatched += [p for p, h in zip(batch, disk) if h != blobs[p]]
    assert mismatched == [], f"working-tree bytes differ from git blobs (CRLF checkout?): {mismatched[:20]}"
