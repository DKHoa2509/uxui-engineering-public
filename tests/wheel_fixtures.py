"""A stand-in for the wheel setuptools builds: the same `.dist-info` files, written with `zipfile` (no build tools)."""
from __future__ import annotations

import base64
import hashlib
import tomllib
import zipfile
from pathlib import Path
from typing import Iterable, Mapping

from uxui_cli.kernel import pep440_version

DIST_NAME = "uxui_engineering"


def dist_info(version: str) -> str:
    return f"{DIST_NAME}-{pep440_version(version)}.dist-info"


def dist_info_files(source: Path, version: str) -> dict[str, bytes]:
    """Everything setuptools 80.9.0 writes there for `pyproject.toml` of `source`, except `RECORD`."""
    project = tomllib.loads((source / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    head = ["Metadata-Version: 2.4", f"Name: {project['name']}", f"Version: {pep440_version(version)}",
            f"Summary: {project['description']}", f"License-Expression: {project['license']}",
            f"Requires-Python: {project['requires-python']}", *(f"License-File: {f}" for f in project["license-files"]),
            *(f"Requires-Dist: {d}" for d in project["dependencies"])]
    for extra, deps in project["optional-dependencies"].items():
        head += [f"Provides-Extra: {extra}", *(f'Requires-Dist: {d}; extra == "{extra}"' for d in deps)]
    texts = {
        "METADATA": "\n".join([*head, "Dynamic: license-file"]) + "\n",
        "WHEEL": "Wheel-Version: 1.0\nGenerator: setuptools (80.9.0)\nRoot-Is-Purelib: true\nTag: py3-none-any\n\n",
        "entry_points.txt": "[console_scripts]\n" + "".join(f"{k} = {v}\n" for k, v in project["scripts"].items()),
        "top_level.txt": "uxui_cli\n",
    }
    prefix = dist_info(version)
    return {**{f"{prefix}/{name}": text.encode("utf-8") for name, text in texts.items()},
            **{f"{prefix}/licenses/{f}": (source / f).read_bytes() for f in project["license-files"]}}


def record(files: Mapping[str, bytes], name: str) -> bytes:
    rows = [f"{n},sha256={base64.urlsafe_b64encode(hashlib.sha256(d).digest()).rstrip(b'=').decode()},{len(d)}"
            for n, d in files.items() if n != name]
    return ("\n".join([*rows, f"{name},,"]) + "\n").encode("utf-8")


def with_record(files: Mapping[str, bytes], version: str) -> dict[str, bytes]:
    name = f"{dist_info(version)}/RECORD"
    return {**files, name: record(files, name)}


def write_wheel(path: Path, members: Iterable[tuple[str | zipfile.ZipInfo, bytes]]) -> Path:
    with zipfile.ZipFile(path, "w") as zf:
        for name, data in members:
            info = name if isinstance(name, zipfile.ZipInfo) else zipfile.ZipInfo(name)
            if isinstance(name, str):
                info.filename = name  # as given: on Windows `ZipInfo` changes each `\` to `/`
            zf.writestr(info, data)
    return path
