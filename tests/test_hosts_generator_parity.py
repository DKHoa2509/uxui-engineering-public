"""Story 8.1 AC 3: the generators and `init --apply` give the same bytes before and after the move to `hosts`.

Compare the original move commit with its direct parent. The public repository has a separate history, so
searching HEAD by subject can pick an unrelated revision or fall back to current Skills. Pin both revisions
from the private repository, just like the other historical parity tests.
Build the historical Runtime at both revisions and compare it before running `init`. The modern payload
has a different version that these older CLIs correctly refuse. Normalize only versions and volatile Lock values via
`tests/lifecycle_parity` (`repo_hashes`).
"""
from __future__ import annotations

from pathlib import Path

import pytest

from tests.generated.workspace import git, is_git_checkout, run_python as run_tool
from tests.lifecycle_parity import repo_hashes
from tests.story_parity import code_root_at, code_version, mask_versions, run_commands, run_python

ROOT = Path(__file__).resolve().parents[1]
PRE_MOVE_COMMIT = "ba532dcc6636aa6f3abb96a729d4a6df1cecf679"  # merge of R1 into main, parent of Story 8.1
POST_MOVE_COMMIT = "a41d62eb244fcab110588c7b19da6fe31a67e8b2"
GENERATORS = ("tools/build_skills.py", "tools/build_adapters.py")
GENERATED_DIRS = ("skills", "adapters")
PAYLOAD_DIR_REL = "uxui_cli/_data"
ALL_HOSTS = "claude,codex,gemini,antigravity"
INIT_ALL_HOSTS = ["init", "--project", "{p}", "--agents", ALL_HOSTS, "--apply", "--json"]

needs_git = pytest.mark.skipif(not is_git_checkout(), reason="needs a git checkout of the Framework with its history")


@pytest.fixture(scope="module")
def sides(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Path]:
    parent = git(ROOT, "rev-parse", POST_MOVE_COMMIT + "^").stdout.strip()
    assert parent == PRE_MOVE_COMMIT
    pre = code_root_at(PRE_MOVE_COMMIT, tmp_path_factory.mktemp("pre-8-1"), payload=True)
    post = code_root_at(POST_MOVE_COMMIT, tmp_path_factory.mktemp("post-8-1"), payload=True)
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


@needs_git
@pytest.mark.history_parity
def test_story_8_1_init_all_hosts_writes_the_same_files_and_hashes(sides: dict[str, Path], tmp_path: Path) -> None:
    assert repo_hashes(sides["pre"] / PAYLOAD_DIR_REL) == repo_hashes(sides["post"] / PAYLOAD_DIR_REL)
    results = {}
    for label, root in sides.items():
        run_root = tmp_path / label
        run_root.mkdir()
        [(code, envelope)] = run_commands(root, run_root, [INIT_ALL_HOSTS])
        assert code == 0, envelope
        results[label] = repo_hashes(run_root / "web-app")
    assert results["pre"] == results["post"]
    assert any(rel.startswith(".claude/skills/") for rel in results["post"])
    assert any(rel.startswith(".agents/skills/") for rel in results["post"])
