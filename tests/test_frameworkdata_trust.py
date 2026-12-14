"""Story 2.10b (FR-4, FR-10, FR-39; AD-4, AD-18, AD-20, AD-22): the Trust catalog and `frameworkdata.runtime_trust`.

The trust function's three levels and `UNTRUSTED_RUNTIME`; the Reason code; only the console entry point loads the
bundled catalog (no environment variable or flag changes it); the catalog's schema; its `4.0.0-alpha.1` line equals
the digest rebuilt from git at `a1e18fb`; the catalog is append only; the stdlib digest of `tests/ledger/fake_release.py`
equals the `frameworkdata` one.
"""
from __future__ import annotations

import ast
import json
import subprocess
import sys
from pathlib import Path

import pytest

from tests.generated.workspace import git, is_git_checkout
from tests.ledger.constants import BASELINE_COMMIT, GIT_TIMEOUT_SEC
from tests.ledger.fake_release import build_fake_consumer_zip, zip_runtime
from uxui_cli.frameworkdata import (
    TRUST_CATALOG,
    TRUST_CATALOG_NAME,
    TRUST_CLI_BUNDLED,
    TRUST_LOCAL_DEV,
    UNTRUSTED_RUNTIME,
    TrustCatalog,
    TrustEntry,
    append_trust_entry,
    artifact_manifest_from_legacy,
    bundled_runtime_digest,
    bundled_trust_catalog,
    parse_trust_catalog,
    runtime_digest,
    runtime_trust,
    trust_catalog_errors,
)
from uxui_cli.kernel import InvalidError, Level, Status, reason

ROOT = Path(__file__).resolve().parents[1]
CATALOG_PATH = ROOT / "uxui_cli/frameworkdata" / TRUST_CATALOG_NAME
CATALOG_REL = CATALOG_PATH.relative_to(ROOT).as_posix()
ALPHA1 = "4.0.0-alpha.1"
needs_git = pytest.mark.skipif(not is_git_checkout(), reason="needs a git checkout of the Framework with its history")


def test_story_2_10b_trust_function_returns_catalog_local_dev_cli_bundled() -> None:
    catalog = TrustCatalog((TrustEntry("9.9.9", "a" * 64),))
    assert runtime_trust("a" * 64, catalog, payload_digest="b" * 64) == TRUST_CATALOG
    assert runtime_trust("b" * 64, catalog, payload_digest="b" * 64) == TRUST_LOCAL_DEV
    assert runtime_trust(None, catalog, payload_digest="b" * 64) == TRUST_CLI_BUNDLED
    assert runtime_trust("c" * 64, catalog, payload_digest="b" * 64) == UNTRUSTED_RUNTIME
    # The real catalog and the real payload of this CLI install.
    real = bundled_trust_catalog()
    alpha1 = next(e.runtime_digest for e in real.entries if e.version == ALPHA1)
    assert runtime_trust(alpha1, real, payload_digest=bundled_runtime_digest()) == TRUST_CATALOG
    assert runtime_trust(bundled_runtime_digest(), TrustCatalog(()), payload_digest=bundled_runtime_digest()) == TRUST_LOCAL_DEV


def test_story_2_10b_untrusted_runtime_reason_code_is_run_blocked_exit_4() -> None:
    code = reason(UNTRUSTED_RUNTIME)
    assert (code.level, code.status, code.exit_code) == (Level.RUN, Status.BLOCKED, 4)


def _calls(name: str) -> set[str]:
    """Modules of `uxui_cli/` that name `name` (call, import or attribute)."""
    out = set()
    for path in sorted((ROOT / "uxui_cli").rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)} | {
            n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
        if name in names:
            out.add(path.relative_to(ROOT).as_posix())
    return out


def test_story_2_10b_only_the_console_entry_point_loads_the_catalog_and_nothing_overrides_it() -> None:
    # Only `cli/run.py` calls the loader (the barrels and `main.py` only re-export it for the test runner).
    assert _calls("bundled_trust_catalog") == {"uxui_cli/cli/run.py"}
    # Only `trust.py` names the catalog file; it reads no environment variable.
    holders = {p.relative_to(ROOT).as_posix() for p in (ROOT / "uxui_cli").rglob("*.py")
               if TRUST_CATALOG_NAME in p.read_text(encoding="utf-8") or "TRUST_CATALOG_NAME" in p.read_text(encoding="utf-8")}
    assert holders == {"uxui_cli/frameworkdata/trust.py", "uxui_cli/frameworkdata/__init__.py"}
    trust_tree = ast.parse((ROOT / "uxui_cli/frameworkdata/trust.py").read_text(encoding="utf-8"))
    names = {n.id for n in ast.walk(trust_tree) if isinstance(n, ast.Name)} | {
        n.attr for n in ast.walk(trust_tree) if isinstance(n, ast.Attribute)}
    assert not names & {"environ", "getenv", "os"}
    # No CLI option sets the catalog: the only trust option is the explicit opt-in.
    from uxui_cli.cli import build_parser
    options = set()
    stack = [build_parser()]
    while stack:
        p = stack.pop()
        for a in p._actions:
            options.update(o for o in a.option_strings if "trust" in o)
            stack.extend(getattr(a, "choices", None).values() if isinstance(getattr(a, "choices", None), dict) else [])
    assert options == {"--allow-untrusted-runtime"}


def test_story_2_10b_catalog_file_matches_its_schema_and_a_bad_one_is_refused(tmp_path: Path) -> None:
    doc = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    assert doc["schemaVersion"] == 1 and trust_catalog_errors(doc) == []
    bad = [{**doc, "schemaVersion": 2}, {**doc, "runtimes": [{"version": ALPHA1}]},
           {**doc, "runtimes": doc["runtimes"] * 2}, {**doc, "extra": True}]
    for b in bad:
        assert trust_catalog_errors(b), b
        with pytest.raises(InvalidError):
            parse_trust_catalog(json.dumps(b))


def test_story_2_10b_append_only_function_adds_and_never_changes(tmp_path: Path) -> None:
    path = tmp_path / TRUST_CATALOG_NAME
    path.write_bytes(CATALOG_PATH.read_bytes())
    # Versions no catalog lists yet (the committed catalog grows with every release).
    assert append_trust_entry(path, "4.0.0-alpha.98", "d" * 64) is True
    assert append_trust_entry(path, "4.0.0-alpha.98", "d" * 64) is False
    for version, digest in (("4.0.0-alpha.98", "e" * 64), ("4.0.0-alpha.99", "d" * 64)):
        with pytest.raises(InvalidError):
            append_trust_entry(path, version, digest)
    entries = parse_trust_catalog(path.read_text(encoding="utf-8")).entries
    assert entries[:-1] == parse_trust_catalog(CATALOG_PATH.read_text(encoding="utf-8")).entries
    assert entries[-1] == TrustEntry("4.0.0-alpha.98", "d" * 64)


@needs_git
def test_story_2_10b_catalog_is_append_only_across_history() -> None:
    """Every commit that changed the catalog kept the previous entries, in order (and so does the work tree)."""
    commits = git(ROOT, "log", "--format=%H", "--", CATALOG_REL).stdout.split()
    versions = [git(ROOT, "show", f"{c}:{CATALOG_REL}").stdout for c in reversed(commits)]
    versions.append(CATALOG_PATH.read_text(encoding="utf-8"))
    parsed = [parse_trust_catalog(text).entries for text in versions]
    for older, newer in zip(parsed, parsed[1:]):
        assert newer[:len(older)] == older


@needs_git
@pytest.mark.history_parity
def test_story_2_10b_alpha1_line_equals_digest_rebuilt_from_git_at_a1e18fb(tmp_path: Path) -> None:
    """alpha.1's own `tools/release.py`, run in a temporary git worktree at `a1e18fb`, builds the consumer tree (AD-18)."""
    base = tmp_path / "baseline"
    git(ROOT, "worktree", "add", "--detach", str(base), BASELINE_COMMIT)
    try:
        built = subprocess.run([sys.executable, str(base / "tools/release.py"), "--out", str(tmp_path / "out")],
                               cwd=str(tmp_path), capture_output=True, encoding="utf-8", timeout=GIT_TIMEOUT_SEC)
        assert built.returncode == 0, built.stdout + built.stderr
        legacy = json.loads((tmp_path / "out/consumer/MANIFEST.json").read_text(encoding="utf-8"))
    finally:
        git(ROOT, "worktree", "remove", "--force", str(base))
    assert legacy["version"] == ALPHA1
    rebuilt = runtime_digest(artifact_manifest_from_legacy(legacy))
    listed = [e.runtime_digest for e in bundled_trust_catalog().entries if e.version == ALPHA1]
    assert listed == [rebuilt]


def test_story_2_10b_fake_release_helper_digest_equals_frameworkdata_digest(tmp_path: Path) -> None:
    zip_path, _ = build_fake_consumer_zip(tmp_path, "4.0.0-alpha.9")
    version, digest = zip_runtime(zip_path)
    import zipfile

    with zipfile.ZipFile(zip_path) as zf:
        legacy = json.loads(zf.read("uxui-engineering-4.0.0-alpha.9-consumer/MANIFEST.json"))
    assert version == "4.0.0-alpha.9"
    assert digest == runtime_digest(artifact_manifest_from_legacy(legacy))
