"""Epic 1 review M4: the «same output before and after the story» ACs of Stories 1.2a, 1.2b, 1.2c, 1.6b.

Each test runs the code of the story's parent commit and of the story commit (two clones of this
repository, `tests/story_parity`) on the same inputs and compares exit codes and `--json` Envelopes.
Later stories changed these outputs on purpose (version stamps, git-built release, payload reads), so
the comparison is pre-story vs story commit, not vs HEAD. Normalized: see `tests/story_parity/CLAUDE.md`.
"""
from __future__ import annotations

import copy
import os
from pathlib import Path
from typing import Any

import pytest

from tests.generated.workspace import is_git_checkout
from tests.story_parity import CODE_TOKEN, STORY_COMMITS, code_root_at, markdown_delta, parse, run_commands, run_python

needs_git = pytest.mark.skipif(not is_git_checkout(), reason="needs a git checkout of the Framework with its history")

STATUS = ["status", "--project", "{p}", "--json"]
VERIFY_PACKAGE = ["verify", "--package", "--json"]
INIT_DRY_RUN = ["init", "--project", "{p}", "--agents", "claude,codex", "--json"]
SKILLS_LIST = ["skills", "list", "--json"]
RELEASE_BUILD = ["release", "build", "--out", "{p}/../release", "--json"]
# Version and commit id handed to both build functions in the 1.2c byte-identity check (any fixed values do).
BUILD_VERSION = "4.0.0-alpha.1"
# Release build Envelope fields that hash or measure the ZIPs: the two sides build their own trees,
# whose `uxui_cli/` and `tools/verify.py` differ by the story itself.
ARTIFACT_CONTENT_KEYS = frozenset({"sha256", "bytes", "manifestSha256"})
TOP_CONTENT_KEYS = frozenset({"consumerManifestSha256", "consumerZipSha256", "sourceZipSha256", "releaseManifestSha256"})
# Path of the Runtime `skills list` reads since Story 1.6b (AD-3 payload) instead of the checkout root.
PAYLOAD_RUNTIME_REL = "/uxui_cli/_data/runtime"


@pytest.fixture(scope="module")
def code_roots(tmp_path_factory: pytest.TempPathFactory):
    """Lazily cloned code roots, one per (commit, payload) for the whole module."""
    cache: dict[tuple[str, bool], Path] = {}

    def get(commit: str, *, payload: bool = False) -> Path:
        key = (commit, payload)
        if key not in cache:
            cache[key] = code_root_at(commit, tmp_path_factory.mktemp(f"code-{commit[:7]}"), payload=payload)
        return cache[key]

    return get


def _both(code_roots, story: str, tmp_path: Path, commands: list[list[str]], *, payload: bool = False):
    pre, post = STORY_COMMITS[story]
    sides = []
    for label, commit in (("pre", pre), ("post", post)):
        run_root = tmp_path / label
        run_root.mkdir()
        records = run_commands(code_roots(commit, payload=payload), run_root, commands)
        assert all(isinstance(env, dict) and "unparsedStdout" not in env for _, env in records), records
        sides.append(records)
    return sides


def _shift_markdown(record: tuple[int, Any], delta: int) -> tuple[int, Any]:
    """`verify --package` counts the Markdown files of its own tree: add the files the story added."""
    code, env = record
    env = copy.deepcopy(env)
    env["result"]["assets"]["markdown"] += delta
    return code, env


@needs_git
@pytest.mark.history_parity
def test_story_1_2a_status_and_verify_package_match_pre_story_code(code_roots, tmp_path: Path) -> None:
    pre, post = _both(code_roots, "1.2a", tmp_path, [STATUS, VERIFY_PACKAGE])
    assert [c for c, _ in pre] == [c for c, _ in post] == [0, 0]
    assert pre[0] == post[0]
    assert _shift_markdown(pre[1], markdown_delta(*STORY_COMMITS["1.2a"])) == post[1]


@needs_git
@pytest.mark.history_parity
def test_story_1_2b_verify_package_envelope_and_tools_verify_output_match_pre_story_code(code_roots, tmp_path: Path) -> None:
    pre, post = _both(code_roots, "1.2b", tmp_path, [VERIFY_PACKAGE])
    delta = markdown_delta(*STORY_COMMITS["1.2b"])
    assert pre[0][0] == post[0][0] == 0
    assert _shift_markdown(pre[0], delta) == post[0]
    outputs = []
    for commit in STORY_COMMITS["1.2b"]:
        root = code_roots(commit)
        r = run_python(root, ["tools/verify.py", "--mode", "package"], cwd=root)
        outputs.append((r.returncode, parse(r.stdout, root, tmp_path)))
    assert outputs[0][0] == outputs[1][0] == 0
    before = copy.deepcopy(outputs[0][1])
    before["assets"]["markdown"] += delta
    assert before == outputs[1][1]


@needs_git
@pytest.mark.history_parity
def test_story_1_2c_verify_package_and_release_build_envelopes_match_pre_story_code(code_roots, tmp_path: Path) -> None:
    pre, post = _both(code_roots, "1.2c", tmp_path, [VERIFY_PACKAGE, RELEASE_BUILD])
    assert [c for c, _ in pre] == [c for c, _ in post] == [0, 0]
    assert _shift_markdown(pre[0], markdown_delta(*STORY_COMMITS["1.2c"])) == post[0]

    def shape(env: dict[str, Any]) -> dict[str, Any]:
        env = {k: v for k, v in env.items() if k not in TOP_CONTENT_KEYS}
        env["artifacts"] = {n: {k: v for k, v in a.items() if k not in ARTIFACT_CONTENT_KEYS} for n, a in env["artifacts"].items()}
        return env

    assert shape(pre[1][1]) == shape(post[1][1])


@needs_git
@pytest.mark.history_parity
def test_story_1_2c_build_function_of_old_and_new_code_gives_identical_sha256sums(code_roots, tmp_path: Path) -> None:
    # AC: same fixed source tree (a clone at the pre-story commit), same version and commitSha, only the code differs.
    pre, post = STORY_COMMITS["1.2c"]
    source = code_root_at(pre, tmp_path / "source")
    sums = []
    for commit, module in ((pre, "uxui_cli.release_builder"), (post, "uxui_cli.release")):
        out = tmp_path / f"out-{commit[:7]}"
        program = (
            "import sys\nfrom pathlib import Path\n"
            f"from {module} import build_release_bundle\n"
            "build_release_bundle(Path(sys.argv[1]), Path(sys.argv[2]), version=sys.argv[3], commit_sha=sys.argv[4])\n"
        )
        r = run_python(code_roots(commit), ["-c", program, str(source), str(out), BUILD_VERSION, pre], cwd=tmp_path)
        assert r.returncode == 0, r.stdout + r.stderr
        sums.append((out / "SHA256SUMS.txt").read_bytes())
    assert sums[0] == sums[1]


@needs_git
@pytest.mark.history_parity
def test_story_1_6b_status_verify_init_dry_run_skills_list_match_pre_story_code(code_roots, tmp_path: Path) -> None:
    pre, post = _both(code_roots, "1.6b", tmp_path, [STATUS, VERIFY_PACKAGE, INIT_DRY_RUN, SKILLS_LIST], payload=True)
    assert [c for c, _ in pre] == [c for c, _ in post] == [0, 0, 0, 0]
    assert markdown_delta(*STORY_COMMITS["1.6b"]) == 0
    assert pre[:3] == post[:3]
    # The one deliberate change: `runtimeRoot` names the payload Runtime the skills are read from (AD-3).
    before, after = copy.deepcopy(pre[3][1]), copy.deepcopy(post[3][1])
    assert before.pop("runtimeRoot").endswith(CODE_TOKEN), before
    # An absolute path in the OS spelling (backslashes on Windows); its tail is compared in POSIX form.
    assert after.pop("runtimeRoot").replace(os.sep, "/").endswith(CODE_TOKEN + PAYLOAD_RUNTIME_REL), after
    assert before == after
