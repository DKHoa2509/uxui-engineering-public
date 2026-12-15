"""Two detached, exact public CLI sources and an isolated test-process envelope."""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
EARLIER = ("39f90254783b71681509bc3da743abca681ae501", "07d398da42218ee70e44c2d2599768c0a0ad0433",
           "4.0.0-alpha.3", "fca6a4e056b3c72be64830d0f545fda2b1857c561536876ce7124a6bb47d2fd2")
LATER = ("cbb4ce1ea68f175e192d730f434ad77d321ae824", "7064b8775424ba1bd7714d5410f17a818a2bde45",
         "4.0.0-alpha.4", "5e438f10b3f0e2fbec88c06d52be8f2466afe68831419ec2e7f1808af650aab5")
ARC = tuple(f"ARC-{n:03d}" for n in range(1, 6))
CLI = (
    "import sys; from pathlib import Path; from uxui_cli import main; "
    "assert Path(main.__file__).resolve().is_relative_to(Path.cwd()), main.__file__; "
    "sys.exit(main.main(sys.argv[1:]))"
)


@dataclass(frozen=True)
class Side:
    name: str
    code: Path
    pin: tuple[str, str, str, str]
    env: dict[str, str]

    def in_case(self, root: Path) -> Side:
        temp = root / (self.name + "-tmp")
        temp.mkdir(mode=0o700)
        return replace(self, env={**self.env, "TMPDIR": str(temp)})

    @property
    def version(self) -> str:
        return self.pin[2]

    def python(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, *args], cwd=self.code, env=self.env, timeout=180,
                              capture_output=True, encoding="utf-8")

    def cli(self, *args: str) -> subprocess.CompletedProcess:
        return self.python("-c", CLI, *args)

    def json(self, cmd: str, project: Path, *args: str) -> tuple[int, dict]:
        result = self.cli(cmd, "--project", str(project), *args, "--json")
        assert result.stdout.strip(), (self.name, cmd, result.returncode, result.stderr)
        assert not result.stderr.strip(), (self.name, cmd, result.stderr)
        return result.returncode, json.loads(result.stdout)


def _git(env: dict[str, str], cwd: Path, *args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=cwd, env=env, timeout=90, encoding="utf-8").strip()


def prepare(root: Path) -> tuple[Side, Side]:
    home = root / "home"
    home.mkdir(mode=0o700)
    binary = root / "uxui"
    binary.write_text("#!/bin/sh\nexit 89\n", encoding="utf-8")
    binary.chmod(0o700)  # doctor only locates it; all tested commands use verified source instead
    template = {
        "PATH": os.defpath + os.pathsep + str(Path(sys.executable).parent),
        "HOME": str(home), "PYTHONUTF8": "1", "PYTHONDONTWRITEBYTECODE": "1", "UXUI_BIN": str(binary),
        "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull, "GIT_TERMINAL_PROMPT": "0",
    }
    def side(name: str, pin: tuple[str, str, str, str]) -> Side:
        code = root / name
        code.mkdir()
        env = {**template, "PYTHONPATH": str(code)}
        _git(env, code, "init", "--quiet")
        _git(env, code, "-c", "protocol.file.allow=always", "fetch", "--quiet", "--no-tags",
             "--no-recurse-submodules", str(ROOT), pin[0])
        _git(env, code, "checkout", "--quiet", "--detach", pin[0])
        assert _git(env, code, "show", "-s", "--format=%H %T").split() == list(pin[:2])
        assert not _git(env, code, "status", "--porcelain")
        built = Side(name, code, pin, env)
        result = built.python("tools/build_runtime_payload.py")
        assert result.returncode == 0, (name, result.stderr)
        artifact = json.loads(result.stdout)
        assert (artifact["version"], artifact["runtimeDigest"]) == pin[2:], artifact
        return built

    return side("before", EARLIER), side("after", LATER)


def fingerprint(project: Path) -> dict[str, str]:
    return {p.relative_to(project).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(project.rglob("*")) if p.is_file()}


def consumers(sides: tuple[Side, Side], root: Path, name: str, install: bool) -> tuple[Path, Path]:
    fixture = sides[0].code / "consumers" / name
    left, right = (Path(shutil.copytree(fixture, root / side.name / name)) for side in sides)
    assert fingerprint(left) == fingerprint(right) == fingerprint(fixture)
    if install:
        for side, project in zip(sides, (left, right)):
            code, env = side.json("init", project, "--apply")
            assert code == 0, (side.name, env)
            lock = json.loads((project / ".uxui" / "lock.json").read_text(encoding="utf-8"))
            assert (lock["runtimeVersion"], lock["runtimeDigest"]) == side.pin[2:]
            assert lock["manifestSha256"] == hashlib.sha256(
                (project / "vendor/rulebook/MANIFEST.json").read_bytes()).hexdigest()
    return left, right


def normalize(value: Any, side: Side, project: Path, root: Path) -> Any:
    """Normalizes only volatile fields, named identities and paths; exact comparisons follow."""
    pairs = [(str(side.code), "<SOURCE>"), (str(project), "<PROJECT>"),
             (str(root), "<RUN>"), (side.version, "<VERSION>"), (side.pin[3], "<RUNTIME_DIGEST>")]
    if (project / ".uxui" / "lock.json").is_file():
        lock = json.loads((project / ".uxui" / "lock.json").read_text(encoding="utf-8"))
        # Independently checked from installed bytes by consumers(), not guessed from a hash pattern.
        pairs.append((lock["manifestSha256"], "<OWN_MANIFEST_DIGEST>"))
    return _normalized(value, pairs)


def _normalized(value: Any, pairs: list[tuple[str, str]]) -> Any:
    if isinstance(value, dict):
        return {k: ("<VOLATILE>" if k in ("runId", "timestamp") else v if k == "rulebookVersion" else _normalized(v, pairs))
                for k, v in value.items()}
    if isinstance(value, (tuple, list)):
        return type(value)(_normalized(v, pairs) for v in value)
    if isinstance(value, str):
        for old, new in pairs:
            value = value.replace(old, new)
    return value


def equal(a: Any, b: Any, label: str) -> None:
    if a == b:
        return
    if isinstance(a, dict) and isinstance(b, dict):
        assert a.keys() == b.keys(), (label, sorted(a.keys() - b.keys()), sorted(b.keys() - a.keys()))
        for k in a:
            equal(a[k], b[k], f"{label}.{k}")
    elif isinstance(a, (list, tuple)) and type(a) is type(b):
        assert len(a) == len(b), (label, len(a), len(b))
        for i, (left, right) in enumerate(zip(a, b)):
            equal(left, right, f"{label}[{i}]")
    else:
        raise AssertionError((label, str(a)[:500], str(b)[:500]))
