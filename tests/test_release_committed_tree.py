"""TP-03 and MV-06 regressions (Story 1.8; FR-16, AD-18): a release is built from the committed tree.

`baseline-cli` proof: only `tests.ledger.cli` and the alpha.1 command `release build --out` (no
`--allow-dirty`); no `uxui_cli` import. Each test clones the Framework and runs that clone's CLI, so
the build reads the clone. The clone's git status is clean, so the fixed build must run and succeed:

- TP-03: maintainer files that git ignores (`.git/info/exclude`) sit in the work tree.
- MV-06: a tracked file is edited under `git update-index --skip-worktree`.

On alpha.1 the build packs the work tree: the ZIPs hold the ignored `.env` (TP-03) and the edited
bytes (MV-06), and the finding assertions (message carries `finding_marker`) fail. After the fix the
build exits 0 and the source ZIP holds exactly the files of the commit. A build that crashes, is
refused or writes no ZIP fails the test on a setup assertion, never passes it.
"""
from __future__ import annotations

import zipfile
from pathlib import Path

from tests.generated.workspace import git
from tests.ledger.cli import clone_framework, run_cli
from tests.ledger.constants import finding_marker

# Files a maintainer's checkout typically has (FR-16 scenario), repo-relative; ignored by git here.
IGNORED_FILES = {
    ".env": b"API_TOKEN=do-not-ship\n",
    ".claude/settings.local.json": b'{"permissions": {}}\n',
    "build/lib/uxui_cli/leak.py": b"# build output\n",
    ".coverage": b"coverage data\n",
}
# Per-clone ignore rules (not a tracked file): what a developer's global or local excludes hold.
EXCLUDE_LINES = "/.env\n/.claude/settings.local.json\n/build/\n/.coverage\n"
# A tracked file present in the source and consumer ZIPs.
EDITED_FILE = "README.md"
SOURCE_SUFFIX, CONSUMER_SUFFIX = "-source.zip", "-consumer.zip"
# Descriptor the build writes into each ZIP; it is not a file of the commit.
ZIP_MANIFEST = "MANIFEST.json"


def _files(zip_path: Path) -> dict[str, bytes]:
    """Path inside the ZIP without its top-level prefix -> bytes."""
    with zipfile.ZipFile(zip_path) as zf:
        return {n.split("/", 1)[1]: zf.read(n) for n in zf.namelist() if "/" in n and not n.endswith("/")}


def _one_zip(out: Path, suffix: str) -> Path:
    found = sorted(out.glob(f"*{suffix}"))
    assert len(found) == 1, f"expected one *{suffix} in {out}, got {[p.name for p in found]}"
    return found[0]


def _commit_paths(repo: Path) -> set[str]:
    return {p for p in git(repo, "ls-tree", "-r", "-z", "--name-only", "HEAD").stdout.split("\0") if p}


def _build(clone: Path, tmp_path: Path) -> Path:
    """`uxui release build --out` with the clone's CLI; the build must succeed and write the ZIPs."""
    assert git(clone, "status", "--porcelain", "--untracked-files=all").stdout == "", "the clone must look clean to git"
    out = tmp_path / "release"
    proc = run_cli("release", "build", "--out", str(out), "--json", code_root=clone, cwd=tmp_path)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    _one_zip(out, SOURCE_SUFFIX)
    _one_zip(out, CONSUMER_SUFFIX)
    return out


def test_TP_03_untracked_secrets_not_packaged(tmp_path: Path) -> None:
    clone = clone_framework(tmp_path / "framework")
    (clone / ".git/info/exclude").write_text(EXCLUDE_LINES, encoding="utf-8")
    for rel, data in IGNORED_FILES.items():
        (clone / rel).parent.mkdir(parents=True, exist_ok=True)
        (clone / rel).write_bytes(data)
    out = _build(clone, tmp_path)
    marker = finding_marker("TP-03")
    leaked = sorted(f"{z.name}: {p}" for z in sorted(out.glob("*.zip")) for p in _files(z)
                    if any(p == rel or p.endswith("/" + rel) for rel in IGNORED_FILES))
    assert leaked == [], f"{marker} files outside the commit were packaged: {leaked}"
    source = set(_files(_one_zip(out, SOURCE_SUFFIX))) - {ZIP_MANIFEST}
    expected = _commit_paths(clone)
    assert source == expected, f"{marker} source ZIP differs from the commit: extra {sorted(source - expected)[:10]}, missing {sorted(expected - source)[:10]}"


def test_MV_06_build_uses_committed_tree(tmp_path: Path) -> None:
    clone = clone_framework(tmp_path / "framework")
    edited = clone / EDITED_FILE
    committed = edited.read_bytes()
    git(clone, "update-index", "--skip-worktree", EDITED_FILE)
    edited.write_bytes(committed + b"\nUncommitted edit that must not ship.\n")
    out = _build(clone, tmp_path)
    marker = finding_marker("MV-06")
    # Source and consumer ZIPs are rooted at the repo root; adapter ZIPs at adapters/<host> (own README.md).
    for suffix in (SOURCE_SUFFIX, CONSUMER_SUFFIX):
        files = _files(_one_zip(out, suffix))
        assert files.get(EDITED_FILE) == committed, f"{marker} *{suffix}: {EDITED_FILE} is not the committed blob"
    source = set(_files(_one_zip(out, SOURCE_SUFFIX))) - {ZIP_MANIFEST}
    assert source == _commit_paths(clone), f"{marker} source ZIP file list differs from the commit"
