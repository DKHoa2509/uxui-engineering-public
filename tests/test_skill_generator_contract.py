"""Story 8.2 AC 3-5 (FR-56, FR-33; AD-15; SA-10, SA-11, TP-07): the Skill generators on scratch copies.

A mode change in the Workflow contract changes only the files of that Skill; stale Skill directories are deleted
with their Host adapter copies and the report line counts real changes; every Skill and Host adapter file names
the contract as source, and a hand edit of a generated Skill fails the CI drift check.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import pytest

from tests.generated import CATALOG_REL, commit_all, copy_tracked, git, init_repo, is_git_checkout, run_drift_check
from tests.generated import run_python

pytestmark = pytest.mark.skipif(not is_git_checkout(), reason="needs a git checkout of the Framework")
ROOT = Path(__file__).resolve().parents[1]
CONTRACT_REL = "workflows/workflow-contracts.json"
GENERATORS = ("tools/build_skills.py", "tools/build_adapters.py")
SKILLS_GENERATOR = GENERATORS[0]
CANONICAL_COPY = "canonical-copy"  # Story 8.8 marker kind of tools/generated-files.json
ADAPTER_HOSTS = ("claude", "codex", "gemini")  # Story 8.9: no Antigravity adapter
SOURCE_SENTENCE = "Source: workflows/workflow-contracts.json."
REPORT_RE = re.compile(r"^Skills: (\d+) created, (\d+) updated, (\d+) deleted, (\d+) unchanged; "
                       r"(\d+) stale adapter copies deleted$", re.M)


@pytest.fixture()
def fw(tmp_path: Path) -> Path:
    return copy_tracked(tmp_path / "fw")


def _hashes(root: Path) -> dict[str, str]:
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for top in ("skills", "adapters") for p in sorted((root / top).rglob("*")) if p.is_file()}


def _run(root: Path, gen: str) -> str:
    r = run_python(root, gen)
    assert r.returncode == 0, r.stdout + r.stderr
    return r.stdout


def _skill_dirs(root: Path) -> dict[str, bytes | None]:
    return {p.name: ((p / "SKILL.md").read_bytes() if (p / "SKILL.md").is_file() else None)
            for p in (root / "skills").iterdir() if p.is_dir()}


def test_sa10_review_mode_change_regenerates_only_the_review_files(fw: Path) -> None:
    before = _hashes(fw)
    contract = json.loads((fw / CONTRACT_REL).read_text(encoding="utf-8"))
    [entry] = [s for s in contract["skills"] if s["name"] == "uxui-review"]
    assert entry["mode"] == "read-only"
    entry["mode"] = "explicit-write"
    (fw / CONTRACT_REL).write_text(json.dumps(contract, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for gen in GENERATORS:
        _run(fw, gen)
    after = _hashes(fw)
    review_files = {"skills/uxui-review/SKILL.md"} | {f"adapters/{h}/skills/uxui-review/SKILL.md" for h in ADAPTER_HOSTS}
    # Story 8.3: explicit-write also adds Codex's policy file (canonical Skill and Codex adapter copy).
    policy_files = {"skills/uxui-review/agents/openai.yaml", "adapters/codex/skills/uxui-review/agents/openai.yaml"}
    assert sorted(after) == sorted(set(before) | policy_files)
    after = {rel: digest for rel, digest in after.items() if rel not in policy_files}
    assert {rel for rel in after if after[rel] != before[rel]} == review_files
    for rel in review_files:
        text = (fw / rel).read_text(encoding="utf-8")
        assert '  mode: "explicit-write"\n' in text, rel
        assert "## Workflow Steps (`REQUESTED -> CONTEXT_READY -> PLAN_READY -> AUTHORIZED" in text, rel


def test_tp07_stale_skill_is_deleted_with_adapter_copies_and_report_counts_real_changes(fw: Path) -> None:
    for top in ["skills"] + [f"adapters/{h}/skills" for h in ADAPTER_HOSTS]:
        (fw / top / "uxui-old").mkdir(parents=True)
        (fw / top / "uxui-old" / "SKILL.md").write_text("---\nname: uxui-old\n---\n", encoding="utf-8")
    help_md = fw / "skills/uxui-help/SKILL.md"
    help_md.write_text(help_md.read_text(encoding="utf-8") + "hand edit\n", encoding="utf-8")
    (fw / "skills/uxui-ai/SKILL.md").unlink()
    (fw / "skills/uxui-ai").rmdir()
    before = _skill_dirs(fw)

    out = _run(fw, "tools/build_skills.py")
    after = _skill_dirs(fw)
    created, updated, deleted, unchanged, stale = map(int, REPORT_RE.search(out).groups())
    assert (created, updated, deleted, unchanged, stale) == (1, 1, 1, 16, len(ADAPTER_HOSTS)), out
    assert created == len(set(after) - set(before))
    assert deleted == len(set(before) - set(after))
    assert updated == len([n for n in set(after) & set(before) if after[n] != before[n]])
    assert len(after) == 18 and "uxui-old" not in after
    assert not any((fw / "adapters" / h / "skills/uxui-old").exists() for h in ADAPTER_HOSTS)

    adapters_out = _run(fw, "tools/build_adapters.py")
    assert "(18 skills each" in adapters_out
    for h in ADAPTER_HOSTS:
        assert sorted(p.name for p in (fw / "adapters" / h / "skills").iterdir()) == sorted(after)
    # A second run changes nothing and says so.
    again = REPORT_RE.search(_run(fw, "tools/build_skills.py")).groups()
    assert tuple(map(int, again)) == (0, 0, 0, 18, 0)


def test_tp07_adapter_build_never_projects_a_skill_outside_the_contract(fw: Path) -> None:
    (fw / "skills/uxui-zombie").mkdir()
    (fw / "skills/uxui-zombie/SKILL.md").write_text("---\nname: uxui-zombie\n---\n", encoding="utf-8")
    out = _run(fw, "tools/build_adapters.py")
    assert "(18 skills each" in out
    assert not any((fw / "adapters" / h / "skills/uxui-zombie").exists() for h in ADAPTER_HOSTS)


def test_sa11_every_skill_and_adapter_file_names_the_contract_and_generator() -> None:
    catalog = json.loads((ROOT / CATALOG_REL).read_text(encoding="utf-8"))
    assert catalog["sources"] == {g: CONTRACT_REL for g in GENERATORS}
    marked = [rel for rel, e in catalog["files"].items()
              if e["generator"] in GENERATORS and (e["marker"].startswith("comment-") or e["marker"] == CANONICAL_COPY)]
    assert len(marked) >= 18 + 4 * 18
    for rel in marked:
        text = (ROOT / rel).read_text(encoding="utf-8")
        entry = catalog["files"][rel]
        # Story 8.8: an adapter SKILL.md is a byte copy of skills/<name>/SKILL.md, so it names the Skill generator.
        gen = SKILLS_GENERATOR if entry["marker"] == CANONICAL_COPY else entry["generator"]
        assert f"GENERATED by {gen}. {SOURCE_SENTENCE} Do not edit by hand" in text, rel


def test_sa11_hand_edited_build_skill_fails_the_ci_drift_step(tmp_path: Path) -> None:
    repo = init_repo(copy_tracked(tmp_path / "repo"), "framework snapshot")
    rel = "skills/uxui-build/SKILL.md"
    p = repo / rel
    lines = p.read_text(encoding="utf-8").split("\n")
    lines[len(lines) // 2] += " hand edit"
    p.write_text("\n".join(lines), encoding="utf-8")
    commit_all(repo, "hand-edit uxui-build")
    r = run_drift_check(repo)
    assert r.returncode != 0, r.stdout + r.stderr
    assert re.search(rf"^DRIFT {re.escape(rel)}:", r.stdout, re.M), r.stdout
    assert git(repo, "rev-parse", "HEAD").returncode == 0
