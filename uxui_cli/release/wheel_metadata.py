"""What a wheel says about itself, checked against the source it was built from (audit 2026-12-22 item 77; FR-20, AD-18).

`uxui release build --wheel` and `tools/check_wheel.py contents` share these checks, so a wheel whose code matches the
commit but whose name, dependencies, commands or file list do not is refused:

- `read_wheel`: archive members are plain files under safe relative names, each name once.
- `dist_info_problems`: the `.dist-info` directory holds exactly the files setuptools writes for `pyproject.toml`; the
  fields pip acts on (Name, Version, Requires-Python, Requires-Dist, Provides-Extra, entry points, tag) equal
  `pyproject.toml`; `RECORD` lists every file once with its SHA-256 and size.

Free text setuptools may word differently between versions (Generator, Dynamic, Metadata-Version) is not compared.
"""
from __future__ import annotations

import base64
import csv
import hashlib
import io
import re
import stat
import tomllib
import zipfile
from collections import Counter
from email.message import Message
from email.parser import Parser
from pathlib import Path, PurePosixPath
from typing import Any, Mapping

from uxui_cli.kernel import pep440_version

# Distribution name as it appears in wheel file names (PEP 427 escapes `-` of `uxui-engineering`).
WHEEL_DIST_NAME = "uxui_engineering"
# The wheel is pure Python for every supported interpreter.
WHEEL_TAG = "py3-none-any"
PACKAGE_DIR = "uxui_cli"
PYPROJECT_FILE = "pyproject.toml"
METADATA, WHEEL, RECORD = "METADATA", "WHEEL", "RECORD"
ENTRY_POINTS, TOP_LEVEL = "entry_points.txt", "top_level.txt"
LICENSES_DIR = "licenses"  # PEP 639: where the wheel keeps `license-files`
# `[project]` tables that become fixed entry point groups (packaging.python.org, pyproject.toml specification).
SCRIPT_GROUPS = {"scripts": "console_scripts", "gui-scripts": "gui_scripts"}
# `name[extras]specifiers` of a dependency without a direct URL.
_REQUIREMENT_RE = re.compile(r"([A-Za-z0-9._-]+)(\[[^\]]*\])?([^;@]*)")


def dist_info_dir(version: str) -> str:
    """`uxui_engineering-<PEP 440 version>.dist-info/`, with the slash."""
    return f"{WHEEL_DIST_NAME}-{pep440_version(version)}.dist-info/"


def _unsafe_name(name: str) -> bool:
    path = PurePosixPath(name)
    return "\\" in name or ":" in name or path.is_absolute() or ".." in path.parts or path.as_posix() != name


def read_wheel(wheel: Path) -> tuple[dict[str, bytes], list[str]]:
    """(member name -> bytes, problems of the archive itself). A refused member is left out of the mapping."""
    files: dict[str, bytes] = {}
    problems: list[str] = []
    with zipfile.ZipFile(wheel) as zf:
        for info in zf.infolist():
            name = info.orig_filename  # as stored: on Windows `filename` has each `\` changed to `/`
            if info.is_dir() or stat.S_IFMT(info.external_attr >> 16) not in (0, stat.S_IFREG):
                problems.append(f"not a regular file {name}")
            elif _unsafe_name(name):
                problems.append(f"unsafe member name {name}")
            elif name in files:
                problems.append(f"duplicate member {name}")
            else:
                files[name] = zf.read(info)
    return files, problems


def _specifiers(text: str) -> tuple[str, ...]:
    return tuple(sorted("".join(part.split()) for part in text.split(",") if part.strip()))


def requirement_key(text: str) -> tuple[Any, ...]:
    """A dependency in a form that does not depend on spacing, quotes or the order of its version specifiers."""
    spec, _, marker = text.partition(";")
    marker_key = "".join(marker.split()).replace("'", '"')
    m = _REQUIREMENT_RE.fullmatch(spec.strip())
    if m is None:  # a direct URL: compared as written
        return ("".join(spec.split()), (), (), marker_key)
    return (m[1].lower(), _specifiers((m[2] or "").strip("[]")), _specifiers(m[3]), marker_key)


def _expected_requirements(project: Mapping[str, Any]) -> list[str]:
    """`Requires-Dist` values of `[project]`: dependencies, then each extra's with its `extra ==` marker."""
    out = list(project.get("dependencies", []))
    for extra, requirements in project.get("optional-dependencies", {}).items():
        for text in requirements:
            spec, _, marker = (part.strip() for part in text.partition(";"))
            own = f"({marker}) and " if " or " in marker else f"{marker} and " if marker else ""
            out.append(f'{spec}; {own}extra == "{extra}"')
    return out


def _expected_entry_points(project: Mapping[str, Any]) -> list[str]:
    """Lines of `entry_points.txt` (groups and names sorted, as setuptools writes them)."""
    groups = {group: project[table] for table, group in SCRIPT_GROUPS.items() if project.get(table)}
    groups.update(project.get("entry-points", {}))
    return [line for group in sorted(groups)
            for line in (f"[{group}]", *(f"{name} = {target}" for name, target in sorted(groups[group].items())))]


def _lines(data: bytes) -> list[str]:
    return [line.strip() for line in data.decode("utf-8", errors="replace").splitlines() if line.strip()]


def _headers(data: bytes) -> Message:
    return Parser().parsestr(data.decode("utf-8", errors="replace"), headersonly=True)


def _metadata_problems(data: bytes, project: Mapping[str, Any], version: str) -> list[str]:
    msg = _headers(data)

    def values(field: str) -> list[str]:
        return [str(v).strip() for v in msg.get_all(field, [])]

    requires_python = project.get("requires-python")
    same = {
        "Name": values("Name") == [project["name"]],
        "Version": values("Version") == [pep440_version(version)],
        "Requires-Python": [_specifiers(v) for v in values("Requires-Python")]
        == ([_specifiers(requires_python)] if requires_python else []),
        "Provides-Extra": sorted(values("Provides-Extra")) == sorted(project.get("optional-dependencies", {})),
        "Requires-Dist": sorted(map(requirement_key, values("Requires-Dist")))
        == sorted(map(requirement_key, _expected_requirements(project))),
    }
    return [f"{METADATA} {field} differs from {PYPROJECT_FILE}: {values(field)}" for field, ok in same.items() if not ok]


def _wheel_file_problems(data: bytes) -> list[str]:
    msg = _headers(data)
    ok = msg.get_all("Tag") == [WHEEL_TAG] and msg.get_all("Root-Is-Purelib") == ["true"]
    return [] if ok else [f"{WHEEL} is not a pure {WHEEL_TAG} wheel"]


def record_problems(files: Mapping[str, bytes], record_name: str) -> list[str]:
    """`RECORD` lists every file of the wheel exactly once, with its SHA-256 and size (its own line has neither)."""
    rows = list(csv.reader(io.StringIO(files[record_name].decode("utf-8", errors="replace"))))
    listed = [row[0] for row in rows if row]
    problems = [f"{RECORD} lists {name} more than once" for name, count in sorted(Counter(listed).items()) if count > 1]
    problems += [f"{RECORD} does not list {name}" for name in sorted(set(files) - set(listed))]
    for row in rows:
        if not row:
            continue
        name = row[0]
        if name not in files:
            problems.append(f"{RECORD} lists {name}, which is not in the wheel")
            continue
        digest = base64.urlsafe_b64encode(hashlib.sha256(files[name]).digest()).rstrip(b"=").decode("ascii")
        expected = [name, "", ""] if name == record_name else [name, f"sha256={digest}", str(len(files[name]))]
        if row != expected:
            problems.append(f"{RECORD} hash or size differs for {name}")
    return problems


def dist_info_problems(files: Mapping[str, bytes], source_root: Path, version: str) -> list[str]:
    """Every difference between the wheel's own description and `pyproject.toml` of `source_root` (see the module text)."""
    root = Path(source_root)
    project = tomllib.loads((root / PYPROJECT_FILE).read_text(encoding="utf-8"))["project"]
    prefix = dist_info_dir(version)
    actual = {name[len(prefix):]: data for name, data in files.items() if name.startswith(prefix)}
    licenses = {f"{LICENSES_DIR}/{p.relative_to(root).as_posix()}": p.read_bytes()
                for pattern in project.get("license-files", []) for p in root.glob(pattern) if p.is_file()}
    entry_points = _expected_entry_points(project)
    allowed = {METADATA, WHEEL, RECORD, TOP_LEVEL, *licenses, *([ENTRY_POINTS] if entry_points else [])}
    problems = [f"missing {name}" for name in sorted(allowed - set(actual))]
    problems += [f"unexpected {name}" for name in sorted(set(actual) - allowed)]
    problems += [f"{name} differs from the source" for name, data in sorted(licenses.items()) if actual.get(name, data) != data]
    if METADATA in actual:
        problems += _metadata_problems(actual[METADATA], project, version)
    if WHEEL in actual:
        problems += _wheel_file_problems(actual[WHEEL])
    if entry_points and ENTRY_POINTS in actual and _lines(actual[ENTRY_POINTS]) != entry_points:
        problems.append(f"{ENTRY_POINTS} differs from {PYPROJECT_FILE}")
    if TOP_LEVEL in actual and _lines(actual[TOP_LEVEL]) != [PACKAGE_DIR]:
        problems.append(f"{TOP_LEVEL} is not {PACKAGE_DIR}")
    if RECORD in actual:
        problems += record_problems(files, prefix + RECORD)
    return [f"{prefix}: {p}" for p in problems]
