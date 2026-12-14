"""Story 1.3 AC 1: generated-files catalog, markers per kind, deterministic generators (FR-38, AD-15)."""
from __future__ import annotations

import importlib
import json
from pathlib import Path
from types import ModuleType

import jsonschema
import pytest

from tests.generated import CATALOG_REL, ROOT, copy_tracked, files_written_by, is_git_checkout, run_python
from uxui_cli.kernel import DTCG_MARKER_KEY, comment_marker_line, dtcg_marker
from uxui_cli.tokens import flatten

TOOLS = ROOT / "tools"
GENERATORS = (
    "tools/stamp_version.py",  # Story 1.5
    "tools/build_tokens.py",
    "tools/build_rule_index.py",
    "tools/build_skills.py",
    "tools/build_adapters.py",
)
MARKER_KINDS = {
    "comment-first-line",
    "comment-after-frontmatter",
    "dtcg-extensions",
    "none-external-schema",
    "none-no-schema",
    "none-stamped",  # Story 1.5
    "comment-second-line",  # Story 8.6: the Claude Code launchers (`#!/bin/sh` / `@echo off` first)
    "canonical-copy",  # Story 8.8: Host adapter SKILL.md, byte copy of skills/<name>/SKILL.md
}
HOST_SCHEMA_FILES = {"plugin.json", "marketplace.json", "gemini-extension.json", "openai.yaml"}  # openai.yaml: Story 8.3
needs_git = pytest.mark.skipif(not is_git_checkout(), reason="needs a git checkout of the Framework")


@pytest.fixture()
def gf(monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    """`tools/generated_files.py`, imported the way the tools import each other (flat, from tools/)."""
    monkeypatch.syspath_prepend(str(TOOLS))
    return importlib.import_module("generated_files")


@pytest.fixture(scope="module")
def generated_copy(tmp_path_factory: pytest.TempPathFactory) -> dict[str, object]:
    """Tracked files copied to a scratch dir; generators run twice; written set and bytes of each run."""
    if not is_git_checkout():
        pytest.skip("needs a git checkout of the Framework")
    root = copy_tracked(tmp_path_factory.mktemp("generated") / "fw")
    catalog = json.loads((root / CATALOG_REL).read_text(encoding="utf-8"))
    first = files_written_by(root, catalog["generators"])
    bytes1 = {rel: (root / rel).read_bytes() for rel in first}
    second = files_written_by(root, catalog["generators"])
    bytes2 = {rel: (root / rel).read_bytes() for rel in second}
    return {"root": root, "catalog": catalog, "first": first, "second": second, "bytes1": bytes1, "bytes2": bytes2}


def test_story_1_3_catalog_matches_schema_with_closed_marker_enum(gf: ModuleType) -> None:
    catalog = gf.load_catalog(ROOT)
    schema = json.loads((ROOT / gf.SCHEMA_REL).read_text(encoding="utf-8"))
    marker = schema["properties"]["files"]["additionalProperties"]["properties"]["marker"]
    assert set(marker["enum"]) == MARKER_KINDS
    assert tuple(catalog["generators"]) == GENERATORS
    assert set(schema["$defs"]["generator"]["enum"]) == set(GENERATORS)
    assert {e["marker"] for e in catalog["files"].values()} <= MARKER_KINDS


def test_story_1_3_catalog_rejects_unknown_marker_kind_and_second_generator(gf: ModuleType) -> None:
    schema = json.loads((ROOT / gf.SCHEMA_REL).read_text(encoding="utf-8"))
    validator = jsonschema.Draft202012Validator(schema)
    good = {"schemaVersion": 1, "description": "x", "generators": list(GENERATORS),
            "files": {"rule-index.json": {"generator": GENERATORS[2], "marker": "none-no-schema"}}}
    assert not list(validator.iter_errors(good))
    bad_kind = json.loads(json.dumps(good))
    bad_kind["files"]["rule-index.json"]["marker"] = "json-whatever"
    assert list(validator.iter_errors(bad_kind))
    two = json.loads(json.dumps(good))
    two["files"]["rule-index.json"]["generator"] = [GENERATORS[2], GENERATORS[3]]
    assert list(validator.iter_errors(two))
    # One path, one generator: a duplicate key in the catalog is rejected at load time.
    with pytest.raises(ValueError, match="Duplicate JSON key"):
        importlib.import_module("common").parse('{"files": {"a": 1, "a": 2}}')


def test_story_1_3_every_catalog_file_carries_its_marker(gf: ModuleType) -> None:
    catalog = gf.load_catalog(ROOT)
    assert gf.marker_errors(ROOT, catalog) == []


def test_story_1_3_marker_kinds_follow_file_format(gf: ModuleType) -> None:
    for rel, entry in gf.load_catalog(ROOT)["files"].items():
        name, suffix, kind = Path(rel).name, Path(rel).suffix, entry["marker"]
        if entry["generator"] == "tools/stamp_version.py":
            assert kind == "none-stamped", rel
        elif name == "SKILL.md" and rel.startswith("adapters/"):  # Story 8.8
            assert kind == "canonical-copy", rel
        elif name == "SKILL.md":
            assert kind == "comment-after-frontmatter", rel
        elif rel.startswith("adapters/claude/bin/"):  # Story 8.6
            assert kind == "comment-second-line" and suffix in ("", ".cmd"), rel
        elif suffix in (".css", ".svg", ".toml", ".md", ".cjs", ".ts"):  # .cjs/.ts: Story 6.8 export samples
            assert kind == "comment-first-line", rel
        elif rel == "tokens/tokens.json":
            assert kind == "dtcg-extensions", rel
        elif name in HOST_SCHEMA_FILES:
            assert kind == "none-external-schema", rel
        else:
            assert suffix == ".json" and kind == "none-no-schema", rel


def test_story_1_3_marker_check_fails_on_missing_or_wrong_marker(gf: ModuleType) -> None:
    gen = "tools/build_tokens.py"
    good_css = comment_marker_line(gen, ".css") + "\n:root {}\n"
    assert gf.marker_error("a.css", good_css, gen, "comment-first-line") is None
    assert gf.marker_error("a.css", ":root {}\n" + good_css, gen, "comment-first-line")
    assert gf.marker_error("a.css", good_css, "tools/build_skills.py", "comment-first-line")
    skill = "---\nname: x\n---\n" + comment_marker_line("tools/build_skills.py", ".md") + "\n\n# x\n"
    assert gf.marker_error("s/SKILL.md", skill, "tools/build_skills.py", "comment-after-frontmatter") is None
    assert gf.marker_error("s/SKILL.md", skill, "tools/build_adapters.py", "comment-after-frontmatter")
    assert gf.marker_error("s/SKILL.md", "---\nname: x\n---\n\n# x\n", "tools/build_skills.py", "comment-after-frontmatter")
    dtcg = json.dumps({"$extensions": {DTCG_MARKER_KEY: dtcg_marker(gen)}, "semantic": {}})
    assert gf.marker_error("t.json", dtcg, gen, "dtcg-extensions") is None
    assert gf.marker_error("t.json", '{"semantic": {}}', gen, "dtcg-extensions")
    assert gf.marker_error("p.json", '{"name": "x"}', gen, "none-external-schema") is None
    assert gf.marker_error("p.json", dtcg, gen, "none-no-schema")
    # Story 8.6: marker on line 2 of a launcher.
    launcher = "#!/bin/sh\n" + comment_marker_line("tools/build_adapters.py", "") + "\nexit 0\n"
    assert gf.marker_error("bin/uxui", launcher, "tools/build_adapters.py", "comment-second-line") is None
    assert gf.marker_error("bin/uxui", launcher, gen, "comment-second-line")
    assert gf.marker_error("bin/uxui", "#!/bin/sh\nexit 0\n", "tools/build_adapters.py", "comment-second-line")
    # Story 8.8: a canonical copy must equal the canonical bytes, and the canonical file must exist.
    copy_rel, copy_gen = "adapters/codex/skills/x/SKILL.md", "tools/build_adapters.py"
    assert gf.canonical_copy_rel(copy_rel) == "skills/x/SKILL.md"
    assert gf.marker_error(copy_rel, skill, copy_gen, "canonical-copy", canonical=skill) is None
    assert gf.marker_error(copy_rel, skill + " ", copy_gen, "canonical-copy", canonical=skill)
    assert gf.marker_error(copy_rel, skill, copy_gen, "canonical-copy", canonical=None)


@needs_git
def test_story_1_3_generators_write_only_catalog_files(generated_copy: dict) -> None:
    listed = set(generated_copy["catalog"]["files"])
    written = generated_copy["first"]
    assert written - listed == set(), "generator wrote files missing from the catalog"
    assert listed - written == set(), "catalog lists files no generator wrote"


@needs_git
def test_story_1_3_generators_are_deterministic(generated_copy: dict) -> None:
    assert generated_copy["first"] == generated_copy["second"]
    assert generated_copy["bytes1"] == generated_copy["bytes2"]


@needs_git
def test_story_1_3_generated_copy_carries_markers_and_passes_skill_validation(gf: ModuleType, generated_copy: dict) -> None:
    root = generated_copy["root"]
    assert gf.marker_errors(root, generated_copy["catalog"]) == []
    r = run_python(root, "tools/validate_skills.py")
    assert r.returncode == 0, r.stdout + r.stderr
    assert json.loads(r.stdout)["status"] == "PASS"


def test_story_1_3_skill_frontmatter_still_starts_on_line_one() -> None:
    for p in sorted((ROOT / "skills").glob("*/SKILL.md")) + sorted((ROOT / "adapters").glob("*/skills/*/SKILL.md")):
        assert p.read_bytes().startswith(b"---\nname: "), p


def test_story_1_3_tokens_json_passes_build_tokens_dollar_key_check() -> None:
    doc = json.loads((ROOT / "tokens/tokens.json").read_text(encoding="utf-8"))
    assert doc["$extensions"][DTCG_MARKER_KEY] == dtcg_marker("tools/build_tokens.py")
    flat = flatten(doc)
    assert flat and all(not k.startswith("$") for k in flat)
    assert {k.split(".")[0] for k in flat} == {"primitive", "semantic", "component"}
