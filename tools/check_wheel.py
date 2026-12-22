#!/usr/bin/env python3
"""CI job `wheel-install` (Story 1.7, FR-19, AD-3): the wheel ships everything and runs every command.

  python tools/check_wheel.py contents --wheel <file.whl>
      The wheel holds only `uxui_cli` (plus its dist-info), every source module of `uxui_cli`, and a
      `_data/runtime` that matches its Artifact manifest and the checkout's payload. Archive members and
      dist-info pass the checks of `uxui release build --wheel` (`release.dist_info_problems`).
  python tools/check_wheel.py smoke --venv <venv with the wheel installed> [--remove-payload]
      From an empty temporary directory, without PYTHONPATH: the module is loaded from the venv, not
      from this checkout; `uxui verify --package`, `init --dry-run` and `skills list` exit 0, Verify gói
      is PASS with the checkout's Rule and contrast counts, and `skills list` lists the payload's Skill
      catalog; `release build` stops with NOT_A_FRAMEWORK_CHECKOUT, exit 3, and writes nothing (Story 1.8). `--remove-payload` then deletes `_data/runtime` from the venv and expects every command
      to stop with FRAMEWORK_DATA_MISSING, exit 3.

Exit status: 0 = all checks hold, 1 = a check failed, 2 = the check could not run.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from fnmatch import fnmatchcase
from pathlib import Path

from common import ROOT, VERSION, Invalid
from uxui_cli import frameworkdata as fd
from uxui_cli.kernel import UxuiError
from uxui_cli.release import build_runtime_tree, dist_info_dir, dist_info_problems, read_wheel, verify_package

EXIT_OK, EXIT_FAILED, EXIT_UNUSABLE = 0, 1, 2
# Exit code and Reason code of a command run without its payload (Story 1.6b).
EXIT_UNAVAILABLE = 3
# `uxui release build` outside a git checkout of the Framework (Story 1.8): NOT_RUN, exit 3.
NOT_A_CHECKOUT_CODE = "NOT_A_FRAMEWORK_CHECKOUT"
PACKAGE = fd.DATA_PACKAGE.split(".")[0]
# Files in `uxui_cli/` that are maintainer notes, not shipped (no package-data pattern names them).
UNSHIPPED_SUFFIXES = (".md", ".pyc")
CACHE_DIR = "__pycache__"
SKILL_ENTRY = "skills/*/SKILL.md"
# Verify gói counts that must equal the checkout's (Story 1.7 AC).
COUNT_FIELDS = ("rules", "contrastChecks")
# One CLI call; the Windows runners are the slowest.
COMMAND_TIMEOUT_SEC = 300


def source_modules(repo: Path = ROOT) -> list[str]:
    """Paths (relative to `uxui_cli/`) of every source file the wheel must ship; built payload excluded."""
    pkg = Path(repo) / PACKAGE
    out = []
    for p in sorted(pkg.rglob("*")):
        rel = p.relative_to(repo).as_posix()
        if p.is_file() and CACHE_DIR not in p.parts and not p.name.endswith(UNSHIPPED_SUFFIXES) and not fd.is_built_payload_path(rel):
            out.append(p.relative_to(pkg).as_posix())
    return out


def _payload_problems(files: dict[str, bytes]) -> list[str]:
    prefix = fd.DATA_DIR_REL + "/"
    manifest_name = prefix + fd.ARTIFACT_MANIFEST_NAME
    if manifest_name not in files:
        return [f"missing {manifest_name}"]
    manifest = fd.load_artifact_manifest(files[manifest_name].decode("utf-8"))
    problems = []
    if fd.runtime_digest(manifest) != fd.runtime_digest(fd.bundled_artifact_manifest()):
        problems.append("bundled Artifact manifest differs from the checkout payload")
    runtime_prefix = prefix + fd.RUNTIME_DIR_NAME + "/"
    with tempfile.TemporaryDirectory(prefix="uxui-wheel-") as tmp:
        runtime = Path(tmp) / fd.RUNTIME_DIR_NAME
        for name, data in files.items():
            if name.startswith(runtime_prefix):
                target = runtime / name[len(runtime_prefix):]
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
        try:
            fd.check_runtime_tree(runtime, manifest)
        except (UxuiError, OSError) as e:
            problems.append(f"{runtime_prefix} does not match its Artifact manifest: {e}")
    return problems


def wheel_problems(wheel: Path, repo: Path = ROOT) -> list[str]:
    """Everything wrong with the contents of `wheel` (empty list = complete)."""
    files, problems = read_wheel(wheel)
    own = (f"{PACKAGE}/", dist_info_dir(VERSION))
    problems += [f"file outside {PACKAGE}: {n}" for n in files if not n.startswith(own)]
    problems += [f"missing module {PACKAGE}/{rel}" for rel in source_modules(repo) if f"{PACKAGE}/{rel}" not in files]
    problems += _payload_problems(files)
    problems += dist_info_problems(files, repo, VERSION)
    return problems


def _venv_bin(venv: Path, name: str) -> Path:
    if os.name == "nt":
        return venv / "Scripts" / (name + ".exe")
    return venv / "bin" / name


def _run(argv: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "PYTHONHOME")}
    return subprocess.run(argv, cwd=str(cwd), env=env, capture_output=True, encoding="utf-8", timeout=COMMAND_TIMEOUT_SEC)


def _probe(python: Path, cwd: Path, code: str) -> str:
    proc = _run([str(python), "-c", code], cwd)
    if proc.returncode != 0:
        raise Invalid(f"probe failed: {proc.stderr.strip()}")
    return proc.stdout.strip()


def _commands(project: Path) -> list[list[str]]:
    return [
        ["verify", "--package", "--json"],
        ["init", "--project", str(project), "--agents", "codex", "--dry-run", "--json"],
        ["skills", "list", "--json", "--project", str(project)],
    ]


def release_build_problems(uxui: Path, cwd: Path, out: Path) -> list[str]:
    """Story 1.8: a wheel install is no Framework checkout, so `release build` stops before writing."""
    proc = _run([str(uxui), "release", "build", "--out", str(out), "--json"], cwd)
    code = _json(proc).get("reasonCode")
    if proc.returncode != EXIT_UNAVAILABLE or code != NOT_A_CHECKOUT_CODE or out.exists():
        return [f"release build: exit {proc.returncode}, reasonCode {code!r}, out written {out.exists()}"]
    return []


def _json(proc: subprocess.CompletedProcess[str]) -> dict:
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError:
        return {"unparsed": proc.stdout, "stderr": proc.stderr}


def smoke_problems(venv: Path, repo: Path = ROOT, *, remove_payload: bool = False) -> list[str]:
    python, uxui = _venv_bin(venv, "python"), _venv_bin(venv, "uxui")
    problems: list[str] = []
    with tempfile.TemporaryDirectory(prefix="uxui-wheel-smoke-") as tmp:
        cwd, project = Path(tmp) / "cwd", Path(tmp) / "consumer"
        cwd.mkdir()
        project.mkdir()
        module = Path(_probe(python, cwd, f"import os, {PACKAGE}; print(os.path.realpath({PACKAGE}.__file__))"))
        if module.is_relative_to(Path(repo).resolve()):
            problems.append(f"{PACKAGE} loaded from the checkout: {module}")
        files = json.loads(_probe(python, cwd, "import json; from uxui_cli.frameworkdata import bundled_artifact_manifest as m; print(json.dumps(sorted(m()['files'])))"))
        catalog = sum(1 for f in files if fnmatchcase(f, SKILL_ENTRY))
        runtime_dir = _probe(python, cwd, "from uxui_cli.frameworkdata import bundled_runtime_dir as d; print(d())")
        # Reference counts from a Runtime tree generated from the checkout now: `python -m build` leaves
        # build/ copies in the checkout itself, which the doc check would scan.
        expected = verify_package(build_runtime_tree(Path(repo), Path(tmp) / "reference"), version=VERSION)
        verify_argv, init_argv, skills_argv = _commands(project)
        results = {tuple(a): _run([str(uxui), *a], cwd) for a in (verify_argv, init_argv, skills_argv)}
        for argv, proc in results.items():
            if proc.returncode != 0:
                problems.append(f"uxui {' '.join(argv)}: exit {proc.returncode}: {proc.stdout[-2000:]}{proc.stderr[-2000:]}")
        envelope = _json(results[tuple(verify_argv)])
        result = envelope.get("result", {})
        if envelope.get("status") != "PASS" or result.get("installMode") != "wheel":
            problems.append(f"verify --package: status {envelope.get('status')!r}, installMode {result.get('installMode')!r}")
        problems += [f"verify --package: {k} {result.get(k)!r} != checkout {expected.get(k)!r}" for k in COUNT_FIELDS if result.get(k) != expected.get(k)]
        if "schema" in str(_json(results[tuple(init_argv)]).get("error", "")).lower():
            problems.append("init --dry-run reports a missing schema")
        count = _json(results[tuple(skills_argv)]).get("count")
        if not catalog or count != catalog:
            problems.append(f"skills list: count {count!r} != payload Skill catalog {catalog}")
        problems += release_build_problems(uxui, cwd, Path(tmp) / "release")
        if remove_payload and not problems:
            shutil.rmtree(runtime_dir)
            for argv in _commands(project):
                proc = _run([str(uxui), *argv], cwd)
                if proc.returncode != EXIT_UNAVAILABLE or _json(proc).get("reasonCode") != fd.DATA_MISSING_CODE:
                    problems.append(f"without payload, uxui {' '.join(argv)}: exit {proc.returncode}, {proc.stdout[-500:]}")
    return problems


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python tools/check_wheel.py")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("contents").add_argument("--wheel", type=Path, required=True)
    sm = sub.add_parser("smoke")
    sm.add_argument("--venv", type=Path, required=True)
    sm.add_argument("--remove-payload", action="store_true")
    a = ap.parse_args(argv)
    try:
        problems = wheel_problems(a.wheel) if a.cmd == "contents" else smoke_problems(a.venv, remove_payload=a.remove_payload)
    except (UxuiError, Invalid, OSError, ValueError, zipfile.BadZipFile, subprocess.TimeoutExpired) as e:
        print("ERROR:", e, file=sys.stderr)
        return EXIT_UNUSABLE
    for p in problems:
        print("FAIL:", p)
    print(f"{a.cmd}: {'OK' if not problems else f'{len(problems)} problem(s)'}")
    return EXIT_FAILED if problems else EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
