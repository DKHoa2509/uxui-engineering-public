"""Story 6.8 AC 5-6: which bytes are Framework token files, the zone, and the generated samples (FR-23; AD-8, AD-15).

`tokens.is_framework_token_file(path, bytes, runtime)` trusts only the Lock `open_runtime` verified and a rebuild in
memory; a forged Ownership manifest entry never proves anything (Story 6.9b relies on this). The sample outputs in
`consumers/token-exports/` are what `tools/build_tokens.py` writes; the drift check fails on a hand edit.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import pytest

from tests.generated import ROOT, commit_all, copy_tracked, init_repo, is_git_checkout, run_drift_check
from tests.ledger.cli import run_cli
from uxui_cli.frameworkdata import (
    OpenedRuntime,
    bundled_trust_catalog,
    lock_tokens_exports,
    lock_with_tokens_exports,
    open_runtime,
)
from uxui_cli.lifecycle import framework_zone
from uxui_cli.tokens import export_files, is_framework_token_file, token_set_from_dir

TS_REL = "src/tokens.ts"
MANIFEST_REL = ".uxui/managed-files.json"
RED = "export const RED = '#ff0000'\n"
SAMPLES_DIR = "consumers/token-exports"
SAMPLES = ("tailwind-preset.cjs", "tailwind-theme.css", "tokens.ts")
SAMPLE_GENERATOR = "tools/build_tokens.py"


@pytest.fixture()
def exported(tmp_path: Path) -> Path:
    root = tmp_path / "app"
    root.mkdir()
    for args in (("init", "--project", root, "--agents", "claude"),
                 ("tokens", "export", "--project", root, "--format", "ts", "--out", "src")):
        r = run_cli(*args, "--apply", "--json")
        assert r.returncode == 0, r.stdout + r.stderr
    return root


def _runtime(project: Path) -> OpenedRuntime:
    """Read per call: the test changes the Lock between calls."""
    return open_runtime(project, bundled_trust_catalog())


def test_story_6_8_ac5_unmodified_export_and_runtime_token_file_are_framework_files(exported: Path) -> None:
    rt = _runtime(exported)
    assert is_framework_token_file(TS_REL, (exported / TS_REL).read_bytes(), rt)
    vendored = "vendor/rulebook/tokens/semantic.json"
    assert is_framework_token_file(vendored, (exported / vendored).read_bytes(), rt)
    assert not is_framework_token_file(vendored, b"{}", rt)
    assert not is_framework_token_file("vendor/rulebook/AGENTS.md", (exported / "vendor/rulebook/AGENTS.md")
                                       .read_bytes(), rt), "only token files of the Runtime count"


def test_story_6_8_ac5_hand_edit_with_forged_manifest_entry_is_not_a_framework_file(exported: Path) -> None:
    target = exported / TS_REL
    forged = target.read_bytes() + RED.encode("utf-8")
    target.write_bytes(forged)
    manifest_path = exported / MANIFEST_REL
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["files"][TS_REL]["sha256"] = hashlib.sha256(forged).hexdigest()
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    assert not is_framework_token_file(TS_REL, forged, _runtime(exported))
    only_red = RED.encode("utf-8")
    assert not is_framework_token_file(TS_REL, only_red, _runtime(exported))


def test_story_6_8_ac5_path_not_in_the_lock_is_not_a_framework_file(exported: Path) -> None:
    data = (exported / TS_REL).read_bytes()
    rt = _runtime(exported)
    assert not is_framework_token_file("lib/tokens.ts", data, rt), "same bytes, path the Lock does not record"
    lock_path = exported / ".uxui/lock.json"
    lock = json.loads(lock_path.read_text(encoding="utf-8"))
    lock_path.write_text(json.dumps(lock_with_tokens_exports(lock, {})) + "\n", encoding="utf-8")
    assert not is_framework_token_file(TS_REL, data, _runtime(exported)), "an old Lock never exempts exports"


def test_story_6_8_ac5_project_without_lock_trusts_nothing(tmp_path: Path) -> None:
    rt = open_runtime(tmp_path, bundled_trust_catalog())
    data = export_files(token_set_from_dir(ROOT / "tokens"), "ts", "src")[TS_REL].encode("utf-8")
    assert rt.lock is None
    assert not is_framework_token_file(TS_REL, data, rt)


def test_story_6_8_lock_tokens_exports_ignores_legacy_and_malformed_fields() -> None:
    assert lock_tokens_exports(None) == {}
    assert lock_tokens_exports({"schemaVersion": 1}) == {}
    assert lock_tokens_exports({"tokensExports": "src/tokens.ts"}) == {}
    bad = {"tokensExports": [{"format": "ts", "path": "src/tokens.cjs"}, {"format": "x", "path": "tokens.ts"}]}
    assert lock_tokens_exports(bad) == {}
    lock = lock_with_tokens_exports({"schemaVersion": 2}, {"ts": TS_REL, "tailwind-v3": "a/tailwind-preset.cjs"})
    assert [e["format"] for e in lock["tokensExports"]] == ["tailwind-v3", "ts"]
    assert "tokensExports" not in lock_with_tokens_exports(lock, {})


def test_story_6_8_zone_admits_export_file_names_only() -> None:
    zone = framework_zone()
    assert zone.contains("src/design/tailwind-preset.cjs") and zone.contains("tokens.ts")
    assert zone.contains("app/styles/tailwind-theme.css")
    assert not zone.contains("src/design/index.ts")
    assert not zone.contains("src/../tokens.ts")


def test_story_6_8_ac5_command_docs_point_email_and_canvas_to_the_ts_module() -> None:
    text = (ROOT / "tokens/README.md").read_text(encoding="utf-8")
    section = text.split("## Export to Tailwind and TypeScript", 1)[1].split("\n## ", 1)[0]
    assert "email templates, canvas" in section and "instead of writing a literal" in section
    assert "tokens export --project" in (ROOT / "README.md").read_text(encoding="utf-8")


def test_story_6_8_ac6_samples_are_build_outputs_with_marker_lines() -> None:
    expected = {}
    for fmt in ("tailwind-v3", "tailwind-v4", "ts"):
        expected.update(export_files(token_set_from_dir(ROOT / "tokens"), fmt, SAMPLES_DIR,
                                     generator=SAMPLE_GENERATOR))
    assert sorted(expected) == [f"{SAMPLES_DIR}/{name}" for name in SAMPLES]
    for rel, text in expected.items():
        assert (ROOT / rel).read_text(encoding="utf-8") == text, f"{rel} is stale: run tools/build_tokens.py"
        assert SAMPLE_GENERATOR in text.splitlines()[0]
    catalog = json.loads((ROOT / "tools/generated-files.json").read_text(encoding="utf-8"))
    for rel in expected:
        assert catalog["files"][rel] == {"generator": SAMPLE_GENERATOR, "marker": "comment-first-line"}


@pytest.mark.skipif(not is_git_checkout(), reason="needs a git checkout of the Framework")
def test_story_6_8_ac6_hand_edited_sample_fails_the_drift_check(tmp_path: Path) -> None:
    repo = init_repo(copy_tracked(tmp_path / "fw"), "framework snapshot")
    for name in SAMPLES:
        assert (repo / SAMPLES_DIR / name).is_file(), f"{name} is not tracked"
    sample = repo / SAMPLES_DIR / "tokens.ts"
    sample.write_text(sample.read_text(encoding="utf-8") + RED, encoding="utf-8")
    commit_all(repo, "hand-edit sample")
    r = run_drift_check(repo)
    assert r.returncode == 1, r.stdout + r.stderr
    assert re.search(rf"^DRIFT {re.escape(SAMPLES_DIR)}/tokens\.ts:", r.stdout, re.M), r.stdout
