"""Audit 2026-12-22 item 77 (FR-20, AD-18): a wheel whose own description differs from the commit is refused.

The code and payload of these stand-in wheels are the commit's; only the archive or its `.dist-info` differs. A wheel
built by the pinned setuptools is checked in CI (`tools/check_wheel.py contents`, `uxui release build --wheel`).
"""
from __future__ import annotations

import importlib
import os
import warnings
import zipfile
from pathlib import Path

import pytest

from tests.generated.workspace import copy_tracked
from tests.test_release_wheel import stand_in_files
from tests.wheel_fixtures import dist_info, with_record, write_wheel
from uxui_cli.kernel import VERSION
from uxui_cli.release import build_runtime_tree, read_wheel, requirement_key, wheel_problems

INFO = dist_info(VERSION)
METADATA, RECORD, POINTS = f"{INFO}/METADATA", f"{INFO}/RECORD", f"{INFO}/entry_points.txt"


@pytest.fixture(scope="module")
def tree(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return copy_tracked(tmp_path_factory.mktemp("framework-tree"))


@pytest.fixture(scope="module")
def runtime(tree: Path, tmp_path_factory: pytest.TempPathFactory) -> Path:
    return build_runtime_tree(tree, tmp_path_factory.mktemp("runtime") / "tree", version=VERSION)


@pytest.fixture(scope="module")
def good(tree: Path, runtime: Path) -> dict[str, bytes]:
    return stand_in_files(tree, runtime, VERSION)


def _problems(tmp_path: Path, tree: Path, runtime: Path, members: list[tuple[str | zipfile.ZipInfo, bytes]]) -> list[str]:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)  # zipfile warns when the test writes a name twice
        wheel = write_wheel(tmp_path / "w.whl", members)
    return wheel_problems(wheel, tree, runtime, VERSION)


def test_audit77_wheel_as_setuptools_writes_it_is_accepted(tmp_path: Path, tree: Path, runtime: Path, good: dict[str, bytes]) -> None:
    assert _problems(tmp_path, tree, runtime, list(with_record(good, VERSION).items())) == []


def test_audit77_wording_another_setuptools_may_change_is_accepted(tmp_path: Path, tree: Path, runtime: Path, good: dict[str, bytes]) -> None:
    text = good[METADATA].decode().replace('; extra == "dev"', " ; extra == 'dev'").replace("Dynamic: license-file\n", "")
    wheel = good[f"{INFO}/WHEEL"].replace(b"80.9.0", b"81.0.0")
    edited = {**good, METADATA: text.encode(), f"{INFO}/WHEEL": wheel}
    assert _problems(tmp_path, tree, runtime, list(with_record(edited, VERSION).items())) == []


@pytest.mark.parametrize("member,old,new,named", [
    (METADATA, "Name: uxui-engineering", "Name: other-name", "Name"),
    (METADATA, "Version: 4", "Version: 5", "Version"),
    (METADATA, "Requires-Python: >=3.11", "Requires-Python: >=3.8", "Requires-Python"),
    (METADATA, "Requires-Dist: pyyaml==6.0.2\n", "", "Requires-Dist"),
    (METADATA, "Requires-Dist: pyyaml==6.0.2", "Requires-Dist: pyyaml==6.0.1", "Requires-Dist"),
    (METADATA, "Requires-Dist: pyyaml==6.0.2", "Requires-Dist: pyyaml==6.0.2\nRequires-Dist: another-package", "Requires-Dist"),
    (METADATA, '; extra == "dev"', "", "Requires-Dist"),
    (METADATA, "Provides-Extra: dev", "Provides-Extra: more", "Provides-Extra"),
    (POINTS, "uxui_cli.main:main", "uxui_cli.other:main", "entry_points.txt"),
    (POINTS, "[console_scripts]\n", "[console_scripts]\nmore = uxui_cli.main:main\n", "entry_points.txt"),
    (f"{INFO}/WHEEL", "Root-Is-Purelib: true", "Root-Is-Purelib: false", "WHEEL"),
    (f"{INFO}/top_level.txt", "uxui_cli", "uxui_cli\nother", "top_level.txt"),
    (f"{INFO}/licenses/LICENSE", "Apache", "Other", "licenses/LICENSE"),
], ids=["name", "version", "python", "dependency-missing", "dependency-version", "dependency-added", "extra-made-required",
        "extra", "command-target", "command-added", "wheel-file", "top-level", "license"])
def test_audit77_description_other_than_pyproject_is_refused(tmp_path: Path, tree: Path, runtime: Path, good: dict[str, bytes],
                                                             member: str, old: str, new: str, named: str) -> None:
    text = good[member].decode("utf-8")
    assert old in text
    edited = with_record({**good, member: text.replace(old, new).encode("utf-8")}, VERSION)  # RECORD agrees with the edit
    problems = _problems(tmp_path, tree, runtime, list(edited.items()))
    assert len(problems) == 1 and named in problems[0], problems


@pytest.mark.parametrize("name", [METADATA, POINTS, RECORD, f"{INFO}/WHEEL", f"{INFO}/licenses/NOTICE"])
def test_audit77_missing_dist_info_file_is_refused(tmp_path: Path, tree: Path, runtime: Path, good: dict[str, bytes], name: str) -> None:
    kept = {n: d for n, d in good.items() if n != name}
    members = kept if name == RECORD else with_record(kept, VERSION)
    assert any("missing" in p and name.rsplit("/", 1)[1] in p for p in _problems(tmp_path, tree, runtime, list(members.items())))


def test_audit77_extra_dist_info_file_is_refused(tmp_path: Path, tree: Path, runtime: Path, good: dict[str, bytes]) -> None:
    members = with_record({**good, f"{INFO}/extra.py": b""}, VERSION)
    assert any("unexpected extra.py" in p for p in _problems(tmp_path, tree, runtime, list(members.items())))


@pytest.mark.parametrize("change", ["hash", "row-missing", "row-extra", "row-twice"])
def test_audit77_record_must_describe_every_file(tmp_path: Path, tree: Path, runtime: Path, good: dict[str, bytes], change: str) -> None:
    members = with_record(good, VERSION)
    rows = members[RECORD].decode().splitlines()
    first = next(i for i, r in enumerate(rows) if r.startswith("uxui_cli/main.py,"))
    if change == "hash":
        rows[first] = "uxui_cli/main.py,sha256=AAAA," + rows[first].rsplit(",", 1)[1]
    elif change == "row-missing":
        del rows[first]
    else:
        rows.append("uxui_cli/gone.py,sha256=AAAA,1" if change == "row-extra" else rows[first])
    members[RECORD] = "\n".join(rows).encode()
    problems = _problems(tmp_path, tree, runtime, list(members.items()))
    assert len(problems) == 1 and "RECORD" in problems[0], problems


def test_audit77_unsafe_or_repeated_members_are_refused(tmp_path: Path, tree: Path, runtime: Path, good: dict[str, bytes]) -> None:
    link = zipfile.ZipInfo("uxui_cli/link")
    link.create_system, link.external_attr = 3, 0o120777 << 16
    added: list[tuple[str | zipfile.ZipInfo, bytes, str]] = [
        ("uxui_cli/main.py", good["uxui_cli/main.py"], "duplicate member"), ("/abs.py", b"", "unsafe member name"),
        ("uxui_cli/../up.py", b"", "unsafe member name"), ("uxui_cli\\back.py", b"", "unsafe member name"),
        ("uxui_cli/folder/", b"", "not a regular file"), (link, b"main.py", "not a regular file")]
    for name, data, expected in added:
        problems = _problems(tmp_path, tree, runtime, [*with_record(good, VERSION).items(), (name, data)])
        assert len(problems) == 1 and expected in problems[0], (name, problems)


def test_audit77_a_backslash_is_unsafe_where_it_separates_folders(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """`zipfile` on Windows shows `uxui_cli\\main.py` as `uxui_cli/main.py`."""
    wheel = write_wheel(tmp_path / "w.whl", [("uxui_cli\\main.py", b"")])
    monkeypatch.setattr(os, "sep", "\\")
    files, problems = read_wheel(wheel)
    assert files == {} and problems == ["unsafe member name uxui_cli\\main.py"]


def test_audit77_check_wheel_tool_applies_the_same_checks(tmp_path: Path, tree: Path, good: dict[str, bytes],
                                                          monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "tools"))
    tool = importlib.import_module("check_wheel")
    monkeypatch.setattr(tool, "_payload_problems", lambda _files: [])  # the payload check has its own test
    assert tool.wheel_problems(write_wheel(tmp_path / "good.whl", with_record(good, VERSION).items()), tree) == []
    edited = with_record({**good, METADATA: good[METADATA].replace(b"Name: uxui-engineering", b"Name: other-name")}, VERSION)
    problems = tool.wheel_problems(write_wheel(tmp_path / "edited.whl", edited.items()), tree)
    assert len(problems) == 1 and "Name" in problems[0]
    other = with_record({**good, "another-1.dist-info/METADATA": b""}, VERSION)
    assert any("outside" in p for p in tool.wheel_problems(write_wheel(tmp_path / "other.whl", other.items()), tree))


@pytest.mark.parametrize("written,built", [
    ("Foo[b,a] >=1, <2", "Foo[a,b]<2,>=1"),
    ("foo==1; python_version < '3.12'", 'foo==1 ; python_version < "3.12"'),
])
def test_audit77_requirement_spelling_does_not_matter(written: str, built: str) -> None:
    assert requirement_key(written) == requirement_key(built)
    assert requirement_key(written) != requirement_key(built.replace("1", "3"))
