"""Story 6.10a (AD-21, AD-24): the verify cache is private, keyed on every input, and never changes a result.

- AC 4: the cache lives in the user's temp directory (`0700`, not in the Consumer repo); a cold and a warm run give the
  same Envelope (without `runId`, `timestamp`). Changing one key part is a miss: same bytes in two grammars, the same
  file in two App scopes, the index against the disk. Changing only `brand` in a Tailwind preset from a token to a raw
  colour, `bg-brand` unchanged in the TSX file (its facts come from the cache), reports the Issue at the use; the
  same preset run cold gives the same Envelope.
- AC 5: a cache directory with group/other permissions, or owned by someone else, is not used: a warning goes to
  stderr, stdout holds only the Envelope, and the result is the uncached one.
The autouse fixture `tests/conftest.py::_private_verify_cache` gives every test its own temp directory.
"""
from __future__ import annotations

import json
import os
import stat
import tempfile
from importlib import metadata
from pathlib import Path
from typing import Any

import pytest

from tests.app_scope_repos import enterprise_fixture, read_config, write_config
from tests.ledger.cli import run_cli
from tests.scope_git_repos import commit_all, git
from tests.sweep_repos import sweep_repo, verify, write
from uxui_cli.verify import CACHE_DIR_PREFIX, CACHE_WARNING_PREFIX

VOLATILE = ("runId", "timestamp", "cache")  # Story 7.6a: `cache` reports the reuse itself
PRIVATE = 0o700
SHARED = 0o755
TSX = 'export const A = () => <div className="bg-brand p-4" style={{ color: "#ff0000" }} />;\n'
TOKEN_PRESET = "module.exports = { theme: { extend: { colors: { brand: 'var(--ds-semantic-color-text-link)' } } } };\n"
RAW_PRESET = "module.exports = { theme: { extend: { colors: { brand: '#123456' } } } };\n"
TAILWIND_CONFIG = "module.exports = { presets: [require('./preset.js')], content: ['./src/**/*.tsx'] };\n"


@pytest.fixture(scope="module")
def enterprise(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return enterprise_fixture(tmp_path_factory)


def _cache_dir() -> Path:
    return Path(tempfile.gettempdir()) / f"{CACHE_DIR_PREFIX}{os.getuid()}"


def _entries() -> set[str]:
    folder = _cache_dir()
    return {p.name for p in folder.iterdir()} if folder.is_dir() else set()


def _stable(env: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in env.items() if k not in VOLATILE}


needs_posix = pytest.mark.skipif(not hasattr(os, "getuid"), reason="POSIX owner and mode checks")


@needs_posix
def test_ac4_cache_is_private_outside_the_repo_and_cold_equals_warm(enterprise: Path, tmp_path: Path) -> None:
    repo = sweep_repo(enterprise, tmp_path / "repo", {"src/A.tsx": TSX})
    cold, _ = verify(repo)
    folder = _cache_dir()
    assert stat.S_IMODE(folder.stat().st_mode) == PRIVATE and not folder.is_relative_to(repo)
    assert _entries() and not list(repo.rglob(f"{CACHE_DIR_PREFIX}*"))
    warm, _ = verify(repo)
    assert _stable(cold) == _stable(warm) and cold["status"] == "FAIL"


@needs_posix
def test_ac4_same_bytes_in_two_grammars_are_two_entries(enterprise: Path, tmp_path: Path) -> None:
    repo = sweep_repo(enterprise, tmp_path / "repo", {"src/a.ts": "export const x = 1;\n"})
    verify(repo)
    before = _entries()
    write(repo, {"src/a.tsx": "export const x = 1;\n"})
    verify(repo)
    assert len(_entries() - before) == 1  # the `.tsx` copy (tsx grammar) is a miss, the `.ts` file a hit


@needs_posix
def test_ac4_index_and_disk_are_two_entries(enterprise: Path, tmp_path: Path) -> None:
    repo = sweep_repo(enterprise, tmp_path / "repo", {})
    git(repo, "init", "-q")
    commit_all(repo)
    write(repo, {"src/A.tsx": TSX})
    git(repo, "add", "src/A.tsx")
    staged, _ = verify(repo, scope="staged")
    before = _entries()
    changed, _ = verify(repo, scope="changed")  # the same bytes, read from disk
    assert _entries() - before and staged["issues"] == changed["issues"] and staged["status"] == "FAIL"


@needs_posix
def test_ac4_tailwind_preset_change_reports_the_use(enterprise: Path, tmp_path: Path) -> None:
    repo = sweep_repo(enterprise, tmp_path / "repo", {"src/A.tsx": TSX, "tailwind.config.js": TAILWIND_CONFIG,
                                                      "preset.js": TOKEN_PRESET})
    clean, _ = verify(repo)
    assert not [i for i in clean["issues"] if i["file"] == "src/A.tsx" and "bg-brand" in i.get("snippet", "")]
    write(repo, {"preset.js": RAW_PRESET})
    warm, _ = verify(repo)
    used = [i for i in warm["issues"] if i["file"] == "src/A.tsx" and "bg-brand" in i.get("snippet", "")]
    assert used, warm["issues"]
    tempfile.tempdir = tempfile.mkdtemp(prefix="cold", dir=tempfile.gettempdir())  # a cold cache (the fixture resets)
    cold, _ = verify(repo)
    assert _stable(cold) == _stable(warm)


@needs_posix
def test_ac4_same_file_in_two_app_scopes_is_two_entries(enterprise: Path, tmp_path: Path) -> None:
    repo = sweep_repo(enterprise, tmp_path / "repo", {"src/A.tsx": TSX})
    verify(repo)
    before = _entries()
    cfg = read_config(repo)
    write_config(repo, {**cfg, "scopes": [{"name": "web", "sourceRoots": ["src"], "adapters": ["css-html", "jsx"]}]})
    second, _ = verify(repo)
    assert second["status"] == "FAIL" and list(second["appScopes"]) == ["web"] and _entries() - before


@needs_posix
@pytest.mark.parametrize("mode", [SHARED, 0o770])
def test_ac5_shared_cache_dir_is_ignored_with_a_stderr_warning(enterprise: Path, tmp_path: Path, mode: int) -> None:
    repo = sweep_repo(enterprise, tmp_path / "repo", {"src/A.tsx": TSX})
    expected, _ = verify(repo)
    folder = _cache_dir()
    folder.chmod(mode)
    before = _entries()
    write(repo, {"src/B.tsx": TSX})
    proc = run_cli("verify", "--project", repo, "--json", env={"TMPDIR": str(folder.parent)})
    env = json.loads(proc.stdout)
    assert CACHE_WARNING_PREFIX in proc.stderr and env["status"] == expected["status"]
    assert _entries() == before  # nothing written to a directory others can read


@needs_posix
@pytest.mark.parametrize("package", ["tree-sitter", "tree-sitter-typescript", "tinycss2"])
def test_facts_of_another_parser_version_are_not_reused(enterprise: Path, tmp_path: Path, package: str,
                                                        monkeypatch: pytest.MonkeyPatch) -> None:
    repo = sweep_repo(enterprise, tmp_path / "repo", {"src/A.tsx": TSX})
    verify(repo)
    assert verify(repo)[0]["cache"]["state"] == "warm"  # control: the same versions
    real = metadata.version
    monkeypatch.setattr(metadata, "version", lambda name: "99.0" if name == package else real(name))
    env, _ = verify(repo)
    assert env["cache"]["hits"] == 0 and env["cache"]["misses"] > 0, env["cache"]


@needs_posix
def test_facts_are_not_kept_when_a_parser_version_is_unknown(enterprise: Path, tmp_path: Path,
                                                             monkeypatch: pytest.MonkeyPatch) -> None:
    def unknown(name: str) -> str:
        raise metadata.PackageNotFoundError(name)
    repo = sweep_repo(enterprise, tmp_path / "repo", {"src/A.tsx": TSX})
    monkeypatch.setattr(metadata, "version", unknown)
    first, second = verify(repo)[0], verify(repo)[0]
    assert first["cache"]["hits"] == second["cache"]["hits"] == 0 and _stable(first) == _stable(second)
