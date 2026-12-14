"""Story 8.1 AC 3: the generators and `init --apply` give the same bytes before and after the move to `hosts`.

Pre side: a clone at `PRE_MOVE_COMMIT` (parent of Story 8.1, `main` ba532dc). Post side: the Story 8.1 commit
(the oldest commit whose subject names `(Story 8.1)`), or this checkout's tracked files while that commit does not
exist yet. Comparing with the story commit, not HEAD, keeps the test true when later stories (8.2 on) change the
Skills or `init` on purpose. Both `init` sides install the same Runtime payload (this checkout's), so only the CLI
code differs. Normalized: the Framework version of each side (`mask_versions`) and the volatile Lock values of
`tests/lifecycle_parity` (`repo_hashes`).
"""
from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from tests.generated.workspace import copy_tracked, git, is_git_checkout, run_python as run_tool
from tests.lifecycle_parity import repo_hashes
from tests.story_parity import code_root_at, code_version, mask_versions, run_commands, run_python
from uxui_cli.frameworkdata import ARTIFACT_MANIFEST_NAME, bundled_artifact_manifest, bundled_runtime_dir
from uxui_cli.kernel import write_json

ROOT = Path(__file__).resolve().parents[1]
PRE_MOVE_COMMIT = "ba532dcc6636aa6f3abb96a729d4a6df1cecf679"  # merge of R1 into main, parent of Story 8.1
STORY_SUBJECT = "(Story 8.1)"
GENERATORS = ("tools/build_skills.py", "tools/build_adapters.py")
GENERATED_DIRS = ("skills", "adapters")
PAYLOAD_DIR_REL = "uxui_cli/_data"
ALL_HOSTS = "claude,codex,gemini,antigravity"
INIT_ALL_HOSTS = ["init", "--project", "{p}", "--agents", ALL_HOSTS, "--apply", "--json"]

needs_git = pytest.mark.skipif(not is_git_checkout(), reason="needs a git checkout of the Framework with its history")


def _story_commit() -> str | None:
    out = git(ROOT, "log", "--format=%H %s", "HEAD").stdout.splitlines()
    hits = [line.split(" ", 1)[0] for line in out if STORY_SUBJECT in line.split(" ", 1)[-1]]
    return hits[-1] if hits else None


@pytest.fixture(scope="module")
def sides(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Path]:
    pre = code_root_at(PRE_MOVE_COMMIT, tmp_path_factory.mktemp("pre-8-1"))
    story = _story_commit()
    post_dir = tmp_path_factory.mktemp("post-8-1")
    post = code_root_at(story, post_dir) if story else copy_tracked(post_dir)
    return {"pre": pre, "post": post}


def _generated(root: Path) -> dict[str, str]:
    versions = (code_version(root),)
    out: dict[str, str] = {}
    for top in GENERATED_DIRS:
        for p in sorted((root / top).rglob("*")):
            if p.is_file():
                out[p.relative_to(root).as_posix()] = mask_versions(p.read_bytes().decode("utf-8"), versions)
    return out


@needs_git
@pytest.mark.history_parity
def test_story_8_1_generators_on_a_temp_copy_give_the_pre_move_bytes(sides: dict[str, Path]) -> None:
    for gen in GENERATORS:
        r = run_python(sides["pre"], [gen], cwd=sides["pre"])
        assert r.returncode == 0, r.stdout + r.stderr
        r = run_tool(sides["post"], gen)
        assert r.returncode == 0, r.stdout + r.stderr
    pre, post = _generated(sides["pre"]), _generated(sides["post"])
    assert sorted(pre) == sorted(post)
    assert [rel for rel in pre if pre[rel] != post[rel]] == []


def _with_checkout_payload(code_root: Path) -> Path:
    data = code_root / PAYLOAD_DIR_REL
    if data.exists():
        shutil.rmtree(data)
    shutil.copytree(bundled_runtime_dir(), data / "runtime", ignore=shutil.ignore_patterns("__pycache__"))
    write_json(data / ARTIFACT_MANIFEST_NAME, bundled_artifact_manifest())
    return code_root


@needs_git
@pytest.mark.history_parity
def test_story_8_1_init_all_hosts_writes_the_same_files_and_hashes(sides: dict[str, Path], tmp_path: Path) -> None:
    results = {}
    for label, root in sides.items():
        run_root = tmp_path / label
        run_root.mkdir()
        [(code, envelope)] = run_commands(_with_checkout_payload(root), run_root, [INIT_ALL_HOSTS])
        assert code == 0, envelope
        results[label] = repo_hashes(run_root / "web-app")
    assert results["pre"] == results["post"]
    assert any(rel.startswith(".claude/skills/") for rel in results["post"])
    assert any(rel.startswith(".agents/skills/") for rel in results["post"])
