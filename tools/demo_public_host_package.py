#!/usr/bin/env python3
"""Eight paired Host/package observations from exact public sources, not a release gate."""
from __future__ import annotations

import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
from dataclasses import dataclass
from importlib.metadata import version as distribution_version
from pathlib import Path
from tempfile import TemporaryDirectory

from paired_host_contracts import host_contracts, host_inputs
from paired_package_contracts import package_contracts

ROOT = Path(__file__).resolve().parents[1]
ANCHORS = (
    ("4.0.0-alpha.3", "39f90254783b71681509bc3da743abca681ae501", "07d398da42218ee70e44c2d2599768c0a0ad0433"),
    ("4.0.0-alpha.4", "cbb4ce1ea68f175e192d730f434ad77d321ae824", "7064b8775424ba1bd7714d5410f17a818a2bde45"),
)
ENTRY = "import uxui_cli.main as m; raise SystemExit(m.main())"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def files(root: Path) -> dict[str, str]:
    return {p.relative_to(root).as_posix(): digest(p) for p in sorted(root.rglob("*")) if p.is_file()}


@dataclass(frozen=True)
class Side:
    version: str
    commit: str
    tree: str
    source: Path
    work: Path
    env: dict[str, str]

    def run(self, *args, code=0, cwd=None, import_from=None):
        env = dict(self.env, PYTHONPATH=str(import_from or self.source))
        p = subprocess.run(list(map(str, args)), env=env, cwd=cwd or self.work, timeout=180,
                           capture_output=True, encoding="utf-8", umask=0o022)
        assert p.returncode == code, (args, p.returncode, p.stderr, p.stdout)
        return p.stdout.strip()

    def git(self, *args):
        return self.run("git", *args, cwd=self.source)

    def python(self, *args, **kwargs):
        return self.run(sys.executable, "-B", *args, **kwargs)

    def tool(self, name, *args):
        return self.python(f"tools/{name}.py", *args, cwd=self.source)

    def cli(self, *args, **kwargs):
        return json.loads(self.python("-c", ENTRY, *args, "--json", **kwargs))

    def normalize(self, value, *, project=None, extra=None, stamp=True):
        if isinstance(value, dict):
            return {k: ("<volatile>" if k in {"runId", "timestamp", "generatedAt"} else
                        self.normalize(v, project=project, extra=extra, stamp=stamp)) for k, v in value.items()}
        if isinstance(value, list):
            return [self.normalize(v, project=project, extra=extra, stamp=stamp) for v in value]
        if not isinstance(value, str):
            return value
        for path, token in [(project, "<project>"), (extra, "<bundle>"), (self.source, "<source>")]:
            if path is not None:
                value = value.replace(str(path), token)
        return value.replace(self.version, "<version>").replace(self.version.replace("-alpha.", "a"), "<version>") if stamp else value


def prepare(base, version, commit, tree):
    work = base / version
    work.mkdir()
    source, home = work / "source", work / "home"
    source.mkdir()
    home.mkdir(mode=0o700)
    scratch = work / "tmp"
    scratch.mkdir(mode=0o700)
    env = {
        "PATH": str(Path(sys.executable).parent) + os.pathsep + os.defpath,
        "HOME": str(home), "TMPDIR": str(scratch), "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_TERMINAL_PROMPT": "0", "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1",
    }
    side = Side(version, commit, tree, source, work, env)
    side.git("init", "--quiet")
    side.git("-c", "protocol.file.allow=always", "fetch", "--no-tags", "--no-recurse-submodules", str(ROOT), commit)
    side.git("checkout", "--quiet", "--detach", commit)
    assert side.git("show", "-s", "--format=%H %T").split() == [commit, tree]
    assert not side.git("status", "--porcelain") and not side.git("remote")
    imported = side.python("-c", "import uxui_cli; print(uxui_cli.__file__)")
    assert Path(imported).resolve().is_relative_to(source)
    side.tool("build_runtime_payload")
    side.tool("trust_catalog", "check", "--version", version)
    return side


def main():
    if not __debug__ or os.name != "posix":
        raise SystemExit("Run on POSIX Python without -O")
    expected = {"build": "1.2.2", "setuptools": "80.9.0"}
    assert {name: distribution_version(name) for name in expected} == expected, expected
    uv = shutil.which("uv")
    if not uv:
        raise SystemExit("uv is required for offline, isolated wheel installation")
    with TemporaryDirectory(prefix="uxui-public-paired-host-package-") as tmp:
        sides = tuple(prepare(Path(tmp), *anchor) for anchor in ANCHORS)
        host_config = host_inputs(sides)
        packages, old_zip, old_sha = package_contracts(sides, uv, files, digest, host_config[0])
        hosts = host_contracts(sides, files, old_zip, old_sha, host_config)
        assert all(not side.git("status", "--porcelain") for side in sides)
        print(json.dumps({
            "kind": "PUBLIC_PAIRED_BEHAVIOR_NOT_LEGACY_PROOF",
            "origin": [dict(version=s.version, commit=s.commit, tree=s.tree) for s in sides],
            "platform": platform.platform(), "python": platform.python_version(),
            "buildInputs": {"umask": "022", **expected},
            "observations": {**hosts, **packages},
            "legacyHistoryStatus": "NOT_REPRODUCED", "legacyBaselineStatus": "NOT_REPRODUCED",
            "releaseEligibility": "NOT_EVALUATED", "nativeHostApps": "NOT_RUN", "crossOS": "NOT_RUN",
        }, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
