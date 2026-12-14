"""Story 1.9b AC 1 (FR-16, FR-20, AD-18; audit TP-11): the release wheel and ZIPs come from the git export of
the commit, never from the checkout with its editable install, and `SHA256SUMS.txt` has a line for the wheel.

The real wheel build (`python -m build`) runs in the release workflow; here a stand-in wheel is laid out
from the same export with `zipfile`, so the checks of `uxui release build --wheel` are exercised without
build tools."""
from __future__ import annotations

import json
import re
import zipfile
from pathlib import Path

import pytest

from tests.ci import RELEASE_WORKFLOW, load_workflow, run_text
from tests.generated.workspace import copy_tracked
from tests.ledger.cli import clone_framework
from uxui_cli.frameworkdata import ARTIFACT_MANIFEST_NAME, DATA_DIR_REL, RUNTIME_DIR_NAME, artifact_manifest_from_tree, tree_bytes
from uxui_cli.kernel import VERSION, ConflictError, InvalidError, dump_json, pep440_version
from uxui_cli.release import WHEEL_DIST_NAME, build_release_bundle, build_runtime_tree, export_wheel_source, wheel_file_name

WHEEL_LINE_RE = re.compile(r"^[0-9a-f]{64}  uxui_engineering-\S+-py3-none-any\.whl$", re.MULTILINE)


@pytest.fixture(scope="module")
def tree(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return copy_tracked(tmp_path_factory.mktemp("framework-tree"))


def _stand_in_wheel(tree: Path, dest_dir: Path, *, version: str = VERSION, edit: dict[str, bytes] | None = None) -> Path:
    """A wheel laid out like setuptools does from `tree`: code, `_data` payload, dist-info."""
    files: dict[str, bytes] = {}
    for p in sorted((tree / "uxui_cli").rglob("*")):
        rel = p.relative_to(tree).as_posix()
        if p.is_file() and not p.name.endswith(".md") and "__pycache__" not in p.parts and not rel.startswith(DATA_DIR_REL + "/" + RUNTIME_DIR_NAME):
            files[rel] = p.read_bytes()
    runtime = build_runtime_tree(tree, dest_dir / "runtime-src", version=version)
    files.update({f"{DATA_DIR_REL}/{RUNTIME_DIR_NAME}/{rel}": data for rel, data in tree_bytes(runtime).items()})
    files[f"{DATA_DIR_REL}/{ARTIFACT_MANIFEST_NAME}"] = dump_json(artifact_manifest_from_tree(runtime, version=version)).encode("utf-8")
    dist_info = f"{WHEEL_DIST_NAME}-{pep440_version(version)}.dist-info"
    files[f"{dist_info}/METADATA"] = f"Metadata-Version: 2.4\nName: uxui-engineering\nVersion: {pep440_version(version)}\n".encode()
    files.update(edit or {})
    wheel = dest_dir / wheel_file_name(version)
    with zipfile.ZipFile(wheel, "w") as zf:
        for name, data in sorted(files.items()):
            zf.writestr(name, data)
    return wheel


def test_tp11_wheel_and_zips_come_from_the_git_export_and_sha256sums_lists_the_wheel() -> None:
    script = run_text(load_workflow(RELEASE_WORKFLOW)["jobs"]["build"])
    for side in ("a", "b"):
        wheel = f'WHEEL_{side.upper()}="$(python tools/build_release_wheel.py --version="$RELEASE_VERSION" --out "$RUNNER_TEMP/wheel-{side}")"'
        build = f'uxui release build --version="$RELEASE_VERSION" --wheel "$WHEEL_{side.upper()}" --out "$RUNNER_TEMP/build-{side}" --json'
        assert wheel in script and build in script and script.index(wheel) < script.index(build)
    assert "python -m build" not in script and "pip wheel" not in script, "no wheel is built from the checkout"
    assert "grep -E '^[0-9a-f]{64}  uxui_engineering-[^ ]+-py3-none-any\\.whl$' \"$RUNNER_TEMP/build-a/SHA256SUMS.txt\"" in script
    tool = (RELEASE_WORKFLOW.parents[2] / "tools/build_release_wheel.py").read_text(encoding="utf-8")
    assert "export_wheel_source(root, export" in tool and '"--no-isolation", "--outdir", str(out), str(export)]' in tool


def test_tp11_release_build_lists_a_wheel_built_from_the_commit(tree: Path, tmp_path: Path) -> None:
    wheel = _stand_in_wheel(tree, tmp_path)
    out = tmp_path / "out"
    res = build_release_bundle(tree, out, wheel=wheel)
    name = wheel_file_name(VERSION)
    assert (out / name).read_bytes() == wheel.read_bytes()
    assert res["artifacts"][name]["kind"] == "wheel"
    sums = (out / "SHA256SUMS.txt").read_text(encoding="utf-8")
    assert WHEEL_LINE_RE.findall(sums) == [f"{res['artifacts'][name]['sha256']}  {name}"]
    assert name in json.loads((out / "release-manifest.json").read_text(encoding="utf-8"))["artifacts"]


@pytest.mark.parametrize(
    "edit",
    [{"uxui_cli/main.py": b"# not the commit\n"}, {"uxui_cli/extra.py": b""}, {f"{DATA_DIR_REL}/{RUNTIME_DIR_NAME}/RULEBOOK.md": b"stale"}],
    ids=["code-edited", "extra-module", "payload-stale"],
)
def test_tp11_release_build_refuses_a_wheel_not_built_from_the_commit(tree: Path, tmp_path: Path, edit: dict[str, bytes]) -> None:
    wheel = _stand_in_wheel(tree, tmp_path, edit=edit)
    with pytest.raises(ConflictError) as e:
        build_release_bundle(tree, tmp_path / "out", wheel=wheel)
    assert e.value.reason_code == "MANIFEST_MISMATCH" and next(iter(edit)) in str(e.value)
    assert not list((tmp_path / "out").glob("*")), "nothing is written when the wheel is refused"


def test_tp11_release_build_refuses_a_wheel_of_another_version(tree: Path, tmp_path: Path) -> None:
    other = _stand_in_wheel(tree, tmp_path, version="4.0.0-alpha.9")
    with pytest.raises(InvalidError) as e:
        build_release_bundle(tree, tmp_path / "out", wheel=other)
    assert e.value.reason_code == "RELEASE_VERSION_MISMATCH" and not (tmp_path / "out").exists()


def test_tp11_wheel_source_is_the_commit_export_with_its_payload(tmp_path: Path) -> None:
    clone = clone_framework(tmp_path / "framework")
    (clone / "uxui_cli/__pycache__").mkdir(exist_ok=True)
    (clone / "uxui_cli/__pycache__/ignored.pyc").write_bytes(b"\0")  # ignored: not dirty, not exported
    export = tmp_path / "export"
    export_wheel_source(clone, export)
    assert not (export / "uxui_cli/__pycache__").exists()
    assert (export / DATA_DIR_REL / ARTIFACT_MANIFEST_NAME).is_file() and (export / DATA_DIR_REL / RUNTIME_DIR_NAME / "RULEBOOK.md").is_file()
    (clone / "README.md").write_bytes(b"edited\n")
    with pytest.raises(ConflictError) as e:
        export_wheel_source(clone, tmp_path / "export-dirty")
    assert e.value.reason_code == "WORKTREE_DIRTY"
