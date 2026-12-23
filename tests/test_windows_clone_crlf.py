"""A project cloned by Git for Windows (`core.autocrlf=true`) has CRLF in `vendor/rulebook/` and in recorded token exports.

Read-only and write commands take such a tree as the recorded one; every other difference is still refused, and a Release
artifact stays byte-exact. The clones are real (`git -c core.autocrlf=true clone`), so git picks which files it converts.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import zipfile
from collections.abc import Callable
from pathlib import Path

import pytest

from tests.generated import git
from tests.ledger.cli import run_cli
from tests.ledger.fake_release import FAKE_CONSUMER_ROOT, build_fake_consumer_zip
from tests.lifecycle_guards.consumer import Release, init, ok, refused, rollback, tree_state, uninstall, update
from tests.runtime_trust.project import envelope, init_local, sample_repo, verify
from tests.test_tokens_export_lifecycle import R1, R2, _token_release
from uxui_cli.frameworkdata import as_recorded

LOCK, VENDOR, TS = ".uxui/lock.json", "vendor/rulebook", "src/tokens.ts"
RULEBOOK, DESCRIPTOR = f"{VENDOR}/RULEBOOK.md", f"{VENDOR}/MANIFEST.json"
BINARY = b"\x89PNG\r\n\x1a\n\x00\x00\r\n"
CRLF, LF = b"\r\n", b"\n"


def _clone(source: Path, target: Path, *, autocrlf: str = "true") -> Path:
    quiet = ("-c", "gc.auto=0", "-c", "maintenance.auto=false")  # no background repack while the source is cloned
    git(source, "init", "-q", "-b", "main")
    git(source, *quiet, "add", "-A", "-f")
    git(source, *quiet, "commit", "-q", "--allow-empty", "-m", "project")
    git(source, "-c", f"core.autocrlf={autocrlf}", "clone", "-q", str(source), str(target))
    return target


def _alpha1_lock(path: Path) -> None:
    lock = json.loads(path.read_text(encoding="utf-8"))
    for key in ("schemaVersion", "runtimeDigest", "tokensExports"):
        lock.pop(key, None)
    path.write_text(json.dumps(lock, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")


def _to_crlf(path: Path) -> None:
    path.write_bytes(path.read_bytes().replace(CRLF, LF).replace(LF, CRLF))


@pytest.fixture(scope="module")
def cloned(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The CLI's own Runtime and a TypeScript token export, cloned with CRLF. Tests copy it."""
    base = tmp_path_factory.mktemp("windows-clone")
    source = sample_repo(base, "source")
    init_local(source)
    ok(run_cli("tokens", "export", "--project", source, "--format", "ts", "--out", "src", "--apply", "--json"))
    return _clone(source, base / "clone")


@pytest.fixture
def project(cloned: Path, tmp_path: Path) -> Path:
    return Path(shutil.copytree(cloned, tmp_path / "project"))


@pytest.fixture(scope="module")
def releases(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Release]:
    base = tmp_path_factory.mktemp("windows-clone-releases")
    return {R1: _token_release(base, R1, changed=False), R2: _token_release(base, R2, changed=True)}


def test_a_clone_with_crlf_reads_as_the_pinned_runtime(project: Path) -> None:
    assert all(CRLF in (project / rel).read_bytes() for rel in (RULEBOOK, DESCRIPTOR, TS))
    before = tree_state(project)
    code, env = verify(project)
    assert code == 0 and env["reasonCode"] != "PIN_MISMATCH", env
    assert env["issues"] == []  # the export's raw values are the Framework's, not the project's
    status = ok(run_cli("status", "--project", project, "--json"))
    assert status["pinMatch"] is True and status["runtimeIntegrityError"] is None
    assert status["managedDrift"] == {"modified": [], "missing": []}
    doctor = envelope(run_cli("doctor", "--project", project, "--json"))
    assert {f["code"] for f in doctor["findings"]} <= {"HOST_NOT_AVAILABLE", "CLI_NOT_RESOLVABLE"}, doctor  # what the machine has on PATH
    ok(run_cli("context", "--project", project, "--task", "audit", "--json"))
    assert tree_state(project) == before


def _rewrite_manifest(project: Path) -> None:
    data = (project / RULEBOOK).read_bytes() + b"x"
    (project / RULEBOOK).write_bytes(data)
    manifest = json.loads((project / DESCRIPTOR).read_text(encoding="utf-8"))
    manifest["files"]["RULEBOOK.md"] = hashlib.sha256(data).hexdigest()
    (project / DESCRIPTOR).write_text(json.dumps(manifest), encoding="utf-8")


def _edit(change: Callable[[bytes], bytes], rel: str = RULEBOOK) -> Callable[[Path], None]:
    return lambda project: (project / rel).write_bytes(change((project / rel).read_bytes())) and None


@pytest.mark.parametrize("tamper", [
    pytest.param(_edit(lambda b: b + b"x\r\n"), id="edited"),
    pytest.param(_edit(lambda b: b + CRLF), id="blank-line"),
    pytest.param(_edit(lambda b: b.replace(CRLF, b"\r\r\n")), id="double-cr"),
    pytest.param(_edit(lambda b: b.replace(CRLF, b"\r")), id="lone-cr"),
    pytest.param(lambda p: (p / VENDOR / "extra.md").write_bytes(b"a\r\n") and None, id="extra"),
    pytest.param(lambda p: (p / RULEBOOK).unlink(), id="missing"),
    pytest.param(_rewrite_manifest, id="manifest-rewritten"),
])
def test_any_other_difference_in_a_crlf_clone_is_a_pin_mismatch(project: Path, tamper: Callable[[Path], None]) -> None:
    tamper(project)
    code, env = verify(project)
    assert (code, env["reasonCode"]) == (4, "PIN_MISMATCH"), env
    assert envelope(run_cli("status", "--project", project, "--json"))["pinMatch"] is False


def test_as_recorded_only_undoes_line_endings_of_listed_files() -> None:
    def sha(data: bytes) -> str:
        return hashlib.sha256(data).hexdigest()

    manifest = {"files": {"text.md": sha(b"a\nb\n"), "crlf.bat": sha(b"a\r\n"), "logo.png": sha(BINARY),
                          "edited.md": sha(b"a\n")}}
    data = {"text.md": b"a\r\nb\r\n", "crlf.bat": b"a\r\n", "logo.png": BINARY, "edited.md": b"b\r\n", "extra.md": b"a\r\n"}
    assert as_recorded(data, manifest) == {**data, "text.md": b"a\nb\n"}
    broken = {"logo.png": BINARY.replace(LF, CRLF)}
    assert as_recorded(broken, manifest) == broken


def test_an_edited_export_in_a_crlf_clone_is_swept_and_never_replaced(project: Path) -> None:
    edited = (project / TS).read_bytes() + b'export const mine = "#abcdef";\r\n'
    (project / TS).write_bytes(edited)
    assert verify(project)[1]["issues"]
    refused(run_cli("tokens", "export", "--project", project, "--apply", "--json"), "MODIFIED_MANAGED_FILE")
    assert ok(uninstall(project))["retainedModifiedFiles"] == [TS]
    assert (project / TS).read_bytes() == edited


def test_a_crlf_export_is_written_again_moved_and_removed(project: Path) -> None:
    ok(run_cli("tokens", "export", "--project", project, "--apply", "--json"))
    assert CRLF not in (project / TS).read_bytes()
    _to_crlf(project / TS)
    env = ok(run_cli("tokens", "export", "--project", project, "--format", "ts", "--out", "lib", "--apply", "--json"))
    assert env["filesDeleted"] == [TS] and not (project / TS).exists()
    _to_crlf(project / "lib/tokens.ts")
    ok(uninstall(project))
    assert not (project / "lib/tokens.ts").exists() and not (project / VENDOR).exists()


@pytest.mark.parametrize("alpha1", [False, True], ids=["lock-v2", "lock-alpha1"])
def test_update_and_rollback_through_a_crlf_backup_slot(tmp_path: Path, releases: dict[str, Release], alpha1: bool) -> None:
    source = tmp_path / "source"
    source.mkdir()
    ok(init(source, releases[R1]))
    export = ("tokens", "export", "--format", "ts", "--out", "src", "--preset", "clarity", "--apply", "--json", "--project")
    trust = tuple(r.zip_path for r in releases.values())
    if alpha1:  # an alpha.1 Lock records no export
        _alpha1_lock(source / LOCK)
    else:
        ok(run_cli(*export, source, trust_zips=trust))
    lf = (source / TS).read_bytes() if not alpha1 else None
    project = _clone(source, tmp_path / "project")
    assert ok(run_cli("status", "--project", project, "--json"))["pinMatch"] is True
    ok(update(project, releases[R2]))
    (slot,) = (project / ".uxui/transactions/backups").iterdir()
    assert CRLF in (slot / "vendor_rulebook/MANIFEST.json").read_bytes()
    ok(rollback(project, R1))
    status = ok(run_cli("status", "--project", project, "--json"))
    assert (status["installedVersion"], status["pinMatch"]) == (R1, True)
    assert lf is None or (project / TS).read_bytes() == lf


@pytest.mark.parametrize("command", ["update", "rollback"])
def test_an_alpha1_pin_still_names_the_manifest_content(tmp_path: Path, releases: dict[str, Release], command: str) -> None:
    project = tmp_path / "project"
    project.mkdir()
    ok(init(project, releases[R1]))
    root, lock = project / VENDOR, project / LOCK
    if command == "rollback":
        ok(update(project, releases[R2]))
        (slot,) = (project / ".uxui/transactions/backups").iterdir()
        root, lock = slot / "vendor_rulebook", slot / "lock.json"
    _alpha1_lock(lock)
    (root / "MANIFEST.json").write_bytes((root / "MANIFEST.json").read_bytes().replace(LF, CRLF) + CRLF)
    before = tree_state(project)
    if command == "update":
        refused(update(project, releases[R2]), "PIN_MISMATCH")
    else:
        refused(rollback(project, R1), "BACKUP_INTEGRITY_FAILED")
    assert tree_state(project) == before


def test_without_a_lock_a_crlf_runtime_is_intact_and_an_edited_one_is_not(tmp_path: Path) -> None:
    tree = tmp_path / "tree"
    shutil.copytree(FAKE_CONSUMER_ROOT, tree)
    (tree / "logo.png").write_bytes(BINARY)
    release = Release(R1, *build_fake_consumer_zip(tmp_path / "release", R1, source=tree))
    source = tmp_path / "source"
    source.mkdir()
    ok(init(source, release))
    (source / LOCK).unlink()
    project = _clone(source, tmp_path / "project")
    listed = next(p for p in sorted((project / VENDOR).rglob("*.md")) if CRLF in p.read_bytes())
    logo = project / VENDOR / "logo.png"
    assert logo.read_bytes() == BINARY  # git leaves binary files alone
    for path, edit in ((listed, listed.read_bytes() + b"mine\r\n"), (logo, BINARY.replace(LF, CRLF))):
        good = path.read_bytes()
        path.write_bytes(edit)
        assert refused(init(project, release), "UNMANAGED_COLLISION")["paths"] == [path.relative_to(project).as_posix()]
        path.write_bytes(good)
    ok(init(project, release))
    assert ok(run_cli("status", "--project", project, "--json"))["pinMatch"] is True


def test_a_release_zip_with_crlf_files_is_refused(tmp_path: Path) -> None:
    good, _ = build_fake_consumer_zip(tmp_path / "good", R1, source=FAKE_CONSUMER_ROOT)
    bad = tmp_path / good.name
    with zipfile.ZipFile(good) as src, zipfile.ZipFile(bad, "w") as out:
        for info in src.infolist():
            data = src.read(info)
            out.writestr(info, data if info.filename.endswith("MANIFEST.json") else data.replace(LF, CRLF))
    project = tmp_path / "project"
    project.mkdir()
    before = tree_state(project)
    refused(init(project, Release(R1, bad, hashlib.sha256(bad.read_bytes()).hexdigest())), "MANIFEST_MISMATCH")
    assert tree_state(project) == before
