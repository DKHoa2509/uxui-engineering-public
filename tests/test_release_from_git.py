"""Story 1.8 (FR-16, AD-18, AD-20): `uxui release build` takes its content from git at the commit built.

Post-fix tests: they import `uxui_cli` and use `--allow-dirty`, which alpha.1 does not have. The
`baseline-cli` regressions are `tests/test_release_committed_tree.py` (TP-03, MV-06). The `--allow-dirty`
branch and the git-built release fixture are ledger entry TP-15 (`post-fix-only`).
"""
from __future__ import annotations

import hashlib
import json
import zipfile
from pathlib import Path

import pytest

from tests.generated.workspace import commit_all, copy_tracked, git, init_repo
from tests.ledger.cli import clone_framework, install_copy, run_cli
from uxui_cli.kernel import PRODUCT_NAME, VERSION, ConflictError, Level, ReasonCode, Status, UnavailableError, semver_channel
from uxui_cli.release import DEV_CHANNEL, DIRTY_SUFFIX, build_release_from_git, require_framework_checkout

SECRET = ".env"
EDITED = "README.md"
EXIT_BLOCKED, EXIT_UNAVAILABLE = 4, 3
FULL_SHA_LEN = 40  # hex digits of a SHA-1 commit id


def _blob_id(data: bytes) -> str:
    """git object id of a blob with these bytes (SHA-1 object format)."""
    return hashlib.sha1(b"blob %d\0" % len(data) + data, usedforsecurity=False).hexdigest()


def _zip_files(path: Path) -> dict[str, bytes]:
    with zipfile.ZipFile(path) as zf:
        return {n.split("/", 1)[1]: zf.read(n) for n in zf.namelist() if not n.endswith("/")}


def _all_zip_paths(out: Path) -> set[str]:
    return {p for z in out.glob("*.zip") for p in _zip_files(z)}


def _manifest(out: Path) -> dict:
    return json.loads((out / "release-manifest.json").read_text(encoding="utf-8"))


@pytest.fixture()
def clone(tmp_path: Path) -> Path:
    return clone_framework(tmp_path / "framework")


def test_new_reason_codes_declared_in_kernel() -> None:
    dirty, outside = ReasonCode.WORKTREE_DIRTY, ReasonCode.NOT_A_FRAMEWORK_CHECKOUT
    assert (dirty.level, dirty.status, dirty.exit_code) == (Level.RUN, Status.BLOCKED, EXIT_BLOCKED)
    assert (outside.level, outside.status, outside.exit_code) == (Level.RUN, Status.NOT_RUN, EXIT_UNAVAILABLE)


def _assert_dirty_refused(clone: Path, out: Path) -> None:
    with pytest.raises(ConflictError) as e:
        build_release_from_git(clone, out)
    assert e.value.reason_code == "WORKTREE_DIRTY" and e.value.exit_code == EXIT_BLOCKED
    assert not out.exists()


def test_MV_06_tracked_edit_stops_with_worktree_dirty_and_writes_nothing(clone: Path, tmp_path: Path) -> None:
    (clone / EDITED).write_bytes((clone / EDITED).read_bytes() + b"\nedit\n")
    _assert_dirty_refused(clone, tmp_path / "out")


def test_TP_03_untracked_file_stops_with_worktree_dirty_and_writes_nothing(clone: Path, tmp_path: Path) -> None:
    (clone / SECRET).write_text("TOKEN=x\n", encoding="utf-8")
    _assert_dirty_refused(clone, tmp_path / "out")


def test_TP_03_ignored_files_do_not_make_the_tree_dirty_and_are_not_packaged(clone: Path, tmp_path: Path) -> None:
    cache = clone / "uxui_cli/__pycache__"
    cache.mkdir(exist_ok=True)
    (cache / "leak.cpython-313.pyc").write_bytes(b"\0")
    out = tmp_path / "out"
    build_release_from_git(clone, out)
    assert not [p for p in _all_zip_paths(out) if p.endswith(".pyc")]


def test_TP_15_allow_dirty_marks_commit_and_dev_channel_and_ships_committed_bytes(clone: Path, tmp_path: Path) -> None:
    committed = (clone / EDITED).read_bytes()
    (clone / EDITED).write_bytes(committed + b"\nedit\n")
    (clone / SECRET).write_text("TOKEN=x\n", encoding="utf-8")
    out = tmp_path / "out"
    result = build_release_from_git(clone, out, allow_dirty=True)
    head = git(clone, "rev-parse", "HEAD").stdout.strip()
    manifest = _manifest(out)
    assert manifest["commitSha"] == result["commitSha"] == head + DIRTY_SUFFIX
    assert manifest["channel"] == DEV_CHANNEL
    paths = _all_zip_paths(out)
    assert not [p for p in paths if p == SECRET or p.endswith("/" + SECRET)]
    for kind in ("source", "consumer"):  # the ZIPs rooted at the repo root (adapter ZIPs are rooted at adapters/<host>)
        assert _zip_files(out / f"{PRODUCT_NAME}-{VERSION}-{kind}.zip")[EDITED] == committed, kind


def test_MV_06_clean_build_source_zip_equals_commit_tree_and_rebuild_is_identical(clone: Path, tmp_path: Path) -> None:
    out = tmp_path / "out"
    build_release_from_git(clone, out)
    head = git(clone, "rev-parse", "HEAD").stdout.strip()
    manifest = _manifest(out)
    assert manifest["commitSha"] == head and not manifest["commitSha"].endswith(DIRTY_SUFFIX)
    assert manifest["channel"] == semver_channel(VERSION)
    tree = {}
    for entry in git(clone, "ls-tree", "-r", "-z", head).stdout.split("\0"):
        if entry:
            meta, path = entry.split("\t", 1)
            tree[path] = meta.split(" ")[2]
    source = _zip_files(out / f"{PRODUCT_NAME}-{VERSION}-source.zip")
    source.pop("MANIFEST.json")  # generated descriptor of the ZIP itself, not a source file
    assert {p: _blob_id(b) for p, b in source.items()} == tree

    again = clone_framework(tmp_path / "fresh-clone")
    assert git(again, "rev-parse", "HEAD").stdout.strip() == head
    out2 = tmp_path / "out2"
    build_release_from_git(again, out2)
    assert (out2 / "SHA256SUMS.txt").read_bytes() == (out / "SHA256SUMS.txt").read_bytes()


def test_source_tree_without_git_is_not_a_framework_checkout(tmp_path: Path) -> None:
    plain = copy_tracked(tmp_path / "plain")
    for root in (None, plain):
        with pytest.raises(UnavailableError) as e:
            require_framework_checkout(root)
        assert e.value.reason_code == "NOT_A_FRAMEWORK_CHECKOUT" and e.value.exit_code == EXIT_UNAVAILABLE


def test_TP_15_index_only_file_is_not_exported_under_allow_dirty(tmp_path: Path) -> None:
    repo = init_repo(copy_tracked(tmp_path / "repo"))
    (repo / "staged-only.txt").write_text("staged\n", encoding="utf-8")
    git(repo, "add", "staged-only.txt")
    out = tmp_path / "out"
    build_release_from_git(repo, out, allow_dirty=True)
    assert "staged-only.txt" not in _all_zip_paths(out)
    commit_all(repo, "add staged-only")
    out2 = tmp_path / "out2"
    build_release_from_git(repo, out2)
    assert "staged-only.txt" in _zip_files(out2 / f"{PRODUCT_NAME}-{VERSION}-source.zip")


@pytest.mark.parametrize("staged", ["rm-cached", "mv"])
def test_TP_15_allow_dirty_keeps_committed_files_when_index_drops_them(clone: Path, tmp_path: Path, staged: str) -> None:
    # Epic 1 review M5: the export is the commit's tree, whatever the index holds.
    committed = (clone / EDITED).read_bytes()
    if staged == "rm-cached":
        git(clone, "rm", "--cached", "--quiet", EDITED)
    else:
        git(clone, "mv", EDITED, "MOVED.md")
    out = tmp_path / "out"
    result = build_release_from_git(clone, out, allow_dirty=True)
    assert result["commitSha"].endswith(DIRTY_SUFFIX)
    source = _zip_files(out / f"{PRODUCT_NAME}-{VERSION}-source.zip")
    assert source.get(EDITED) == committed
    assert "MOVED.md" not in source


def test_TP_15_staged_rename_is_one_named_change_in_worktree_dirty(clone: Path, tmp_path: Path) -> None:
    # Epic 1 review L13: a staged rename is reported once, as `new <- old`, and only staged changes suffice.
    git(clone, "mv", EDITED, "MOVED.md")
    with pytest.raises(ConflictError) as e:
        build_release_from_git(clone, tmp_path / "out")
    assert e.value.reason_code == "WORKTREE_DIRTY"
    assert "1 uncommitted change(s) (MOVED.md <- README.md)" in str(e.value), str(e.value)


def test_TP_15_release_fixture_built_from_git_commits(two_releases: dict) -> None:
    shas = {}
    for key, version in (("r1", "4.0.0-alpha.1"), ("r2", "4.0.0-alpha.2"), ("r5", "5.0.0")):
        manifest = _manifest(Path(two_releases[key]["outDir"]))
        assert manifest["version"] == version
        assert len(manifest["commitSha"]) == FULL_SHA_LEN and not manifest["commitSha"].endswith(DIRTY_SUFFIX), manifest
        shas[key] = manifest["commitSha"]
    assert len(set(shas.values())) == len(shas), shas  # one commit per version


def test_TP_03_cli_dirty_build_exit_4_without_allow_dirty(clone: Path, tmp_path: Path) -> None:
    (clone / SECRET).write_text("TOKEN=x\n", encoding="utf-8")
    out = tmp_path / "out"
    proc = run_cli("release", "build", "--out", str(out), "--json", code_root=clone, cwd=tmp_path)
    payload = json.loads(proc.stdout)
    assert proc.returncode == EXIT_BLOCKED and payload["reasonCode"] == "WORKTREE_DIRTY", payload
    assert not out.exists()
    dev = run_cli("release", "build", "--allow-dirty", "--out", str(out), "--json", code_root=clone, cwd=tmp_path)
    assert dev.returncode == 0, dev.stdout + dev.stderr
    assert json.loads(dev.stdout)["commitSha"].endswith(DIRTY_SUFFIX)


def test_cli_wheel_install_release_build_not_a_framework_checkout(tmp_path: Path) -> None:
    site = install_copy(tmp_path / "install")
    out = tmp_path / "out"
    proc = run_cli("release", "build", "--out", str(out), "--json", code_root=site, cwd=tmp_path)
    payload = json.loads(proc.stdout)
    assert proc.returncode == EXIT_UNAVAILABLE and payload["reasonCode"] == "NOT_A_FRAMEWORK_CHECKOUT", payload
    assert not out.exists()
