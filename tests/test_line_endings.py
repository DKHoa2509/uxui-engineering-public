"""Story 1.3 AC 4 (TP-17): `.gitattributes` forces LF, so checked-out text bytes equal the git blobs.

Runs on every OS of the CI matrix; on the Windows runner git's default is `core.autocrlf=true`, the
case this guards. Files with local, uncommitted edits (reported by `git diff`) are left out.
"""
from __future__ import annotations

import subprocess
from collections.abc import Iterator

import pytest

from tests.generated import ROOT, git, is_git_checkout

pytestmark = pytest.mark.skipif(not is_git_checkout(), reason="needs a git checkout of the Framework")
# Leave room for git and the fixed arguments under CreateProcess's 32,767 UTF-16 code unit limit.
PATH_BUDGET = 24_000


def _path_batches(paths: list[str]) -> Iterator[list[str]]:
    batch: list[str] = []
    units = 0
    for path in paths:
        # Count Windows quoting, non-BMP names and one separator per argument, even on Linux.
        size = len(subprocess.list2cmdline([path]).encode("utf-16-le")) // 2 + 1
        if batch and units + size > PATH_BUDGET:
            yield batch
            batch, units = [], 0
        batch.append(path)
        units += size
    if batch:
        yield batch


def _text_attr(paths: list[str]) -> dict[str, str]:
    attrs: dict[str, str] = {}
    for batch in _path_batches(paths):
        out = git(ROOT, "check-attr", "-z", "text", "--", *batch).stdout.split("\0")
        assert out[:-1:3] == batch, "git check-attr did not report every path"
        attrs.update(zip(batch, out[2::3], strict=True))
    return attrs


def test_tp17_batches_keep_every_path_within_the_windows_command_limit() -> None:
    paths = [f"long path {i}/{'🌐' * 80}.md" for i in range(500)]
    batches = list(_path_batches(paths))
    assert [p for batch in batches for p in batch] == paths
    assert all(len(subprocess.list2cmdline(b).encode("utf-16-le")) // 2 <= PATH_BUDGET for b in batches)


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
    text_paths = [p for p in paths if attrs[p] != "unset"]
    assert len(text_paths) > len(paths) // 2, "expected most tracked files to be text"
    mismatched: list[str] = []
    for batch in _path_batches(text_paths):
        disk = git(ROOT, "hash-object", "--no-filters", "--", *batch).stdout.split()
        mismatched += [p for p, h in zip(batch, disk, strict=True) if h != blobs[p]]
    assert mismatched == [], f"working-tree bytes differ from git blobs (CRLF checkout?): {mismatched[:20]}"
