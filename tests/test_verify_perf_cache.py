"""perf/r2-changed-scope: the caches behind fast `changed`/`staged` runs are private, integrity-checked and keyed.

- `cache.sealed`: a document whose body does not match its SHA-256 header, or is not JSON, reads as missing.
- `cache.specifiers`: a bundle is per CLI version, parser versions, source (work tree/index) and project root; a
  tampered or wrongly shaped bundle is empty; a racy stat signature (file written within the window) is not kept.
- `cache.graph_memo`: the graph is found only under the same key; anything else is a miss.
- `cache.blobs`: an entry is used only when its git object id is the stored bytes' hash.
- `baseline_read`: only a valid verdict is kept, for these exact bytes; other bytes are checked again.
- The memos (`config.Placer`, the glob fast paths, `in_project_runtime_dir`) answer what the plain functions answer.
"""
from __future__ import annotations

import hashlib
import json
import os
import random
import subprocess
import sys
from dataclasses import replace
from fnmatch import fnmatchcase
from pathlib import Path, PurePosixPath
from typing import Any

import pytest

from uxui_cli.config import Placer, app_scopes, generated_roots, glob_matches, path_matches, placement
from uxui_cli.frameworkdata import VENDOR_RUNTIME_REL, in_project_runtime_dir
from uxui_cli.kernel import UxuiError
from uxui_cli.verify import (BASELINE_INVALID, BASELINE_MAX_BYTES, BASELINE_VERDICT_PREFIX, BLOB_MAX_BYTES,
                             BLOB_PREFIX, CACHE_WARNING_PREFIX, HASH_LEN, RACY_WINDOW_NS, BaselineEntry,
                             baseline_of_bytes, baseline_text, cached_blob, graph_key, issue_fingerprint, keep_blob,
                             open_cache, open_graph_memo, open_specifiers, seal, unseal)

NO_OWNER_WARNING = CACHE_WARNING_PREFIX + "file ownership cannot be checked on this platform"
NOW_NS = 10**18
OLD_SIG = (1, 2, 3, NOW_NS - 10 * RACY_WINDOW_NS, NOW_NS - 10 * RACY_WINDOW_NS)
RACY_SIG = (1, 2, 3, NOW_NS - 10 * RACY_WINDOW_NS, NOW_NS - RACY_WINDOW_NS // 2)
KEY = "tsx:sha256-" + "0" * 64
FUZZ_ROUNDS = 20_000
SCHEMA_CHECK_MODULE = "uxui_cli.verify.baseline.load"  # where `load_baseline` finds `schema_errors` (patched by name)


def _entry_cache(tmp_path: Path) -> Any:
    """Exercise real entry persistence independently of the platform's directory trust policy."""
    cache = open_cache()
    if getattr(os, "getuid", None) is not None:
        assert cache.on and cache.warning is None  # never mask a failed POSIX permission check
        return cache
    assert cache.path is None and cache.warning == NO_OWNER_WARNING
    # Windows: only these low-level tests supply their own fresh, synthetic data store.
    # Do not patch the factory used by verify, workers, or the benchmark subprocesses.
    store = tmp_path / "entries"
    store.mkdir(mode=0o700)
    return replace(cache, path=store, warning=None)


def test_unverifiable_owner_disables_cache_without_file_io(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def unexpected_io(*args: Any, **kwargs: Any) -> None:
        pytest.fail("an unverified cache must not create, read or write entries")

    with monkeypatch.context() as patch:
        patch.delattr(os, "getuid", raising=False)  # exercise the Windows policy on every runner
        patch.setattr(Path, "mkdir", unexpected_io)
        patch.setattr(os, "open", unexpected_io)
        cache = open_cache(tmp_path)
        assert not cache.on and cache.path is None and cache.warning == NO_OWNER_WARNING
        cache.put(KEY, {"untrusted": True})
        assert cache.get(KEY) is None
    assert not list(tmp_path.iterdir())


def _reference_match(parts: tuple[str, ...], pats: tuple[str, ...]) -> bool:
    """The segment-by-segment rule of `config.globs` (module text), written out plainly."""
    if not pats:
        return not parts
    if pats[0] == "**":
        return any(_reference_match(parts[i:], pats[1:]) for i in range(len(parts) + 1))
    return bool(parts) and fnmatchcase(parts[0], pats[0]) and _reference_match(parts[1:], pats[1:])


def _flip(data: bytes) -> bytes:
    return data[:-2] + bytes([data[-2] ^ 1]) + data[-1:]


def test_sealed_document_round_trips_and_any_damage_is_a_miss() -> None:
    data = seal({"a": [1, 2]})
    assert unseal(data) == {"a": [1, 2]}
    assert unseal(_flip(data)) is None and unseal(data[:-1]) is None and unseal(None) is None
    body = b"{not json"
    assert unseal(hashlib.sha256(body).hexdigest().encode("ascii") + b"\n" + body) is None
    assert unseal(data[:HASH_LEN] + data[HASH_LEN + 1:]) is None


def test_specifier_bundle_is_keyed_checked_and_racy_signatures_are_not_kept(tmp_path: Path) -> None:
    cache = _entry_cache(tmp_path)
    store = open_specifiers(cache, tmp_path, "disk")
    store.record(KEY, ("./a",), "src/A.tsx", OLD_SIG, NOW_NS)
    store.record(KEY, ("./a",), "src/B.tsx", RACY_SIG, NOW_NS)
    store.save()
    again = open_specifiers(cache, tmp_path, "disk")
    assert again.known("src/A.tsx", OLD_SIG) == ("./a",) and again.known("src/B.tsx", RACY_SIG) is None
    assert again.known("src/A.tsx", (*OLD_SIG[:4], OLD_SIG[4] + 1)) is None  # ctime moved: read again
    assert open_specifiers(cache, tmp_path, "index").lookup(KEY) is None  # the index has its own bundle
    assert open_specifiers(cache, tmp_path / "other", "disk").lookup(KEY) is None  # another project root
    assert store.name is not None and cache.path is not None
    path = cache.path / f"{store.name}.json"
    good = path.read_bytes()
    path.write_bytes(_flip(good))
    assert open_specifiers(cache, tmp_path, "disk").lookup(KEY) is None
    path.write_bytes(seal({"stats": {"src/A.tsx": [*OLD_SIG, "missing-key"]}, "specs": {}}))
    assert open_specifiers(cache, tmp_path, "disk").known("src/A.tsx", OLD_SIG) is None


def test_graph_memo_answers_only_its_own_key(tmp_path: Path) -> None:
    cache = _entry_cache(tmp_path)
    memo = open_graph_memo(cache, tmp_path, "disk")
    key = graph_key([["src/A.tsx"], [], [["src/A.tsx", ["./b"]]]])
    memo.put(key, {"src/A.tsx": ("src/b.ts",)})
    assert memo.get(key) == {"src/A.tsx": ("src/b.ts",)}
    assert memo.get(graph_key([["src/A.tsx"], [], [["src/A.tsx", ["./c"]]]])) is None
    assert open_graph_memo(cache, tmp_path, "index").get(key) is None
    assert memo.name is not None and cache.path is not None
    path = cache.path / f"{memo.name}.json"
    path.write_bytes(_flip(path.read_bytes()))
    assert memo.get(key) is None
    path.write_bytes(seal({"key": key, "edges": [["src/A.tsx", "src/b.ts"]]}))
    assert memo.get(key) is None


def test_blob_entry_is_used_only_when_its_git_id_matches(tmp_path: Path) -> None:
    cache = _entry_cache(tmp_path)
    data = b"export const a = 1;\n"
    oid = subprocess.run(["git", "hash-object", "--stdin"], input=data, capture_output=True, check=True,
                         cwd=tmp_path).stdout.decode("ascii").strip()
    assert cached_blob(cache, oid) is None
    keep_blob(cache, oid, data)
    assert cached_blob(cache, oid) == data
    assert cache.path is not None
    (cache.path / f"{BLOB_PREFIX}{oid}.json").write_bytes(b"export const a = 2;\n")  # planted content
    assert cached_blob(cache, oid) is None
    keep_blob(cache, "f" * 40, data)  # content that is not this id is never kept
    assert cached_blob(cache, "f" * 40) is None and cached_blob(cache, "abc") is None



def test_blob_cache_keeps_an_index_blob_as_large_as_the_largest_baseline(tmp_path: Path) -> None:
    """Story 7.6: the target repo's Baseline (~43 MB) is read from the index in a staged run; it must be kept, or a
    repeat staged run reads it from git again and never reaches `warm`."""
    assert BLOB_MAX_BYTES == BASELINE_MAX_BYTES
    cache = _entry_cache(tmp_path)
    data = b"x" * (17 * 1024 * 1024)  # over the 16 MiB cap of a JSON cache entry
    oid = subprocess.run(["git", "hash-object", "--stdin"], input=data, capture_output=True, check=True,
                         cwd=tmp_path).stdout.decode("ascii").strip()
    keep_blob(cache, oid, data)
    assert cached_blob(cache, oid) == data

def _baseline_bytes(snippet: str) -> bytes:
    rule, check, file = "FND-001", "css-design-values", "src/a.css"
    entry = BaselineEntry(file=file, rule_id=rule, check_id=check, snippet=snippet, occurrence=1,
                          fingerprint=issue_fingerprint(rule, check, file, snippet, 1))
    return baseline_text([entry]).encode("utf-8")


def test_baseline_verdict_skips_checks_only_for_the_same_valid_bytes(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    cache = _entry_cache(tmp_path)
    calls: list[int] = []
    real = sys.modules[SCHEMA_CHECK_MODULE].schema_errors

    def counted(doc: Any) -> Any:
        calls.append(1)
        return real(doc)
    monkeypatch.setattr(f"{SCHEMA_CHECK_MODULE}.schema_errors", counted)
    data = _baseline_bytes("#123456")
    first = baseline_of_bytes(data, "b.json", cache)
    assert baseline_of_bytes(data, "b.json", cache) == first and len(calls) == 1
    baseline_of_bytes(_baseline_bytes("#654321"), "b.json", cache)
    assert len(calls) == 2  # other bytes: checked
    bad = data.replace(issue_fingerprint("FND-001", "css-design-values", "src/a.css", "#123456", 1).encode(),
                       b"0" * 64)
    for _ in range(2):  # an invalid file is never remembered
        with pytest.raises(UxuiError) as err:
            baseline_of_bytes(bad, "b.json", cache)
        assert err.value.reason_code == BASELINE_INVALID
    assert cache.path is not None
    for entry in cache.path.glob(f"{BASELINE_VERDICT_PREFIX}*"):
        entry.write_text(json.dumps({"validSha256": "0" * 64}), encoding="utf-8")  # a verdict for other bytes
    baseline_of_bytes(data, "b.json", cache)
    assert len(calls) == 5


def test_memos_answer_what_the_plain_functions_answer() -> None:
    rng = random.Random(7)
    segs = ["a", "b", ".x", "a.tsx", "*", "?", "**", "a*", "*.tsx", "", ".", "..", "+", "(a)", "$", "[ab]", "[!a]"]
    names = ["a", "b", ".x", "a.tsx", "", ".", "..", "+", "(a)", "$", "a\nb", "[ab]"]
    for _ in range(FUZZ_ROUNDS):
        pattern = "/".join(rng.choice(segs) for _ in range(rng.randint(0, 4)))
        path = "/".join(rng.choice(names) for _ in range(rng.randint(0, 5)))
        parts = tuple(p for p in path.split("/") if p)
        assert glob_matches(path, pattern) == _reference_match(parts, tuple(p for p in pattern.split("/") if p))
        if parts and "[" not in pattern:
            assert path_matches(path, pattern) == glob_matches(path, pattern)
    runtime = VENDOR_RUNTIME_REL
    for rel in ["", ".", runtime, f"{runtime}/x", f"./{runtime}/x", f"/{runtime}", f"{runtime}x", f"a/{runtime}",
                f"{runtime}//x", runtime.replace("/", "//"), f"{runtime}/../x", "vendor", f"{runtime}/./x"]:
        assert in_project_runtime_dir(rel) == PurePosixPath(rel).is_relative_to(runtime), rel
    cfg = {"scopes": [{"name": "web", "sourceRoots": ["apps/web"]}, {"name": "all", "sourceRoots": ["."]}],
           "generatedRoots": ["apps/web/gen"]}
    scopes, generated = tuple(app_scopes(cfg)), generated_roots(cfg)
    placer = Placer(scopes, generated, trusted_lock=False)
    for rel in ["apps/web/a.tsx", "apps/web/gen/b.tsx", "lib/c.ts", f"{runtime}/d.css", "apps/web/a.tsx"]:
        assert placer(rel) == placement(rel, scopes, generated, trusted_lock=False)
