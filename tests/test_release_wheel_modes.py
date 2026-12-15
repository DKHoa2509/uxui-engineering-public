"""Regression: file modes inherited from checkout umask changed the published wheel checksum.

Exercise the real build wrapper with a stand-in build backend; avoid needing PyPA build in test jobs.
"""
from __future__ import annotations

import importlib
import stat
import subprocess
import zipfile
from pathlib import Path

import pytest

from uxui_cli.kernel import VERSION
from uxui_cli.release import FIXED_ZIP_DATE, wheel_file_name

CONTENTS = {
    "uxui_cli/main.py": b"# regular\n",
    "bin/launcher": b"#!/bin/sh\n",
    "example.dist-info/RECORD": b"example.dist-info/RECORD,,\r\n",
}


@pytest.fixture
def tool(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "tools"))
    module = importlib.import_module("build_release_wheel")
    monkeypatch.setattr(module, "export_wheel_source", lambda root, export, version: export.mkdir())
    return module


def _simulate_backend(out: Path, mask: int, *, nonregular: bool = False):
    def run(args, **kwargs):
        out.mkdir()
        with zipfile.ZipFile(out / wheel_file_name(VERSION), "w") as archive:
            for name, data in CONTENTS.items():
                info = zipfile.ZipInfo(name, FIXED_ZIP_DATE)
                info.create_system = 3
                mode = 0o777 if name.startswith("bin/") else 0o666
                kind = stat.S_IFLNK if nonregular else stat.S_IFREG
                info.external_attr = (kind | (mode & ~mask)) << 16
                archive.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED)
        return subprocess.CompletedProcess(args, 0)
    return run


def test_wheel_build_ignores_umask_but_keeps_executability_order_and_record(tool, monkeypatch, tmp_path):
    builds = []
    for mask in (0o077, 0o022):
        out = tmp_path / str(mask)
        monkeypatch.setattr(tool.subprocess, "run", _simulate_backend(out, mask))
        builds.append(tool.build_wheel(out, VERSION))
    assert builds[0].read_bytes() == builds[1].read_bytes()
    with zipfile.ZipFile(builds[0]) as archive:
        assert archive.namelist() == list(CONTENTS)
        for member in archive.infolist():
            assert archive.read(member) == CONTENTS[member.filename]
            assert member.date_time == FIXED_ZIP_DATE
            assert member.create_system == 3
            assert member.external_attr >> 16 == (0o100755 if member.filename.startswith("bin/") else 0o100644)


def test_wheel_build_refuses_symlink_instead_of_disguising_it_as_regular(tool, monkeypatch, tmp_path):
    out = tmp_path / "invalid"
    monkeypatch.setattr(tool.subprocess, "run", _simulate_backend(out, 0o022, nonregular=True))
    with pytest.raises(RuntimeError, match="non-regular"):
        tool.build_wheel(out, VERSION)


def test_duplicate_wheel_path_is_rejected_without_partially_rewriting_the_input(tool, tmp_path):
    wheel = tmp_path / wheel_file_name(VERSION)
    with zipfile.ZipFile(wheel, "w") as archive:
        archive.writestr("entry.txt", b"one")
        with pytest.warns(UserWarning, match="Duplicate"):
            archive.writestr("entry.txt", b"two")
    original = wheel.read_bytes()
    with pytest.raises(RuntimeError, match="Duplicate"):
        tool._normalize_wheel_modes(wheel)
    assert wheel.read_bytes() == original
