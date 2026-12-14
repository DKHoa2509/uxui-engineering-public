"""Isolated doctor PATH: only the named command stubs can answer a local version probe."""
from __future__ import annotations

import os
from pathlib import Path


def write_stub(bin_dir: Path, name: str) -> Path:
    bin_dir.mkdir(exist_ok=True)
    windows = os.name == "nt"
    stub = bin_dir / (name + ".cmd" if windows else name)
    stub.write_text(("@echo off\n" if windows else "#!/bin/sh\n") + "echo fixture-host 1.0\n", encoding="ascii")
    stub.chmod(0o755)
    return stub


def doctor_path(bin_dir: Path) -> dict[str, str]:
    env = {"PATH": str(bin_dir)}
    if os.name == "nt":
        env["PATHEXT"] = ".COM;.EXE;.BAT;.CMD"
    return env
