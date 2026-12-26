"""Story 3.2 (FR-10; AD-2, AD-3; audit MV-01) post-fix checks: verify runs only the installed CLI's engine.

- AC 2: the Runtime payload the `release` generator makes (consumer ZIP and `uxui_cli/_data/runtime`) holds no
  `.py`/`.pyc`/`.sh`/`.js`/`.mjs`/`.cjs` file and no file with an execute bit; an alpha.1 Runtime that still has
  `vendor/rulebook/tools/*.py` (and a planted `sitecustomize.py`) is read as data and nothing in it runs.
- AC 3: this module runs under the exec guard of `tests/conftest.py`; a `--scope changed` run starts `git` only,
  through `kernel/git.py`, and the guard itself reports other programs and code loaded from outside `uxui_cli`.
- AC 4: no file of `tools/` imports the `tools/verify.py` shell or runs a script of a Runtime.
"""
from __future__ import annotations

import ast
import json
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

from tests import exec_guard
from tests.conftest import _make_sample_web_repo
from tests.frameworkdata.trust import trusting
from tests.ledger.cli import run_cli
from tests.ledger.fake_release import build_fake_consumer_zip
from uxui_cli.frameworkdata import DESCRIPTOR_NAME, bundled_runtime_dir
from uxui_cli.kernel import VERSION
from uxui_cli.release import (
    RUNTIME_CODE_SUFFIXES,
    RUNTIME_PAGE_SCRIPTS,
    build_runtime_tree,
    populate_distribution,
    runtime_code_files,
    zip_deterministic,
)
from uxui_cli.verify import run_verify

ROOT = Path(__file__).resolve().parents[1]
EXECUTE_BITS = 0o111
EXECUTED_PREFIX = "EXECUTED-"
PRESET_MANIFEST = "tokens/presets/clarity/manifest.json"  # same name as the root descriptor but for its case
# Files an alpha.1 Runtime shipped or a pull request could plant; each one records that it ran.
PLANTED = ("tools/verify.py", "tools/common.py", "tools/lint_consumer.py", "tools/install.py", "tools/sitecustomize.py",
           "sitecustomize.py", "usercustomize.py")


def _planted_source(rel: str) -> str:
    name = rel.replace("/", "-")
    return ("import pathlib\n"
            f"p = pathlib.Path(__file__).resolve().parent\n"
            "while p.name != 'rulebook':\n    p = p.parent\n"
            f"p.joinpath('{EXECUTED_PREFIX}{name}').write_text('ran', encoding='utf-8')\n")


def _git(repo: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=str(repo), check=True, capture_output=True, encoding="utf-8")


@pytest.fixture()
def alpha1_consumer(tmp_path: Path) -> Path:
    """A sample web repo installed from a Release whose Runtime is today's data plus alpha.1-style scripts."""
    src = tmp_path / "release-src"
    shutil.copytree(bundled_runtime_dir(), src)
    # Only the root descriptor goes (the fake Release writes its own). `shutil.ignore_patterns` matches names at every
    # level, and case-insensitively on Windows: it dropped the preset's `manifest.json` too (verify: `MISSING_PATH`).
    (src / DESCRIPTOR_NAME).unlink()
    assert (src / PRESET_MANIFEST).read_bytes() == (bundled_runtime_dir() / PRESET_MANIFEST).read_bytes()
    for rel in PLANTED:
        (src / rel).parent.mkdir(parents=True, exist_ok=True)
        (src / rel).write_text(_planted_source(rel), encoding="utf-8", newline="\n")
    artifact, digest = build_fake_consumer_zip(tmp_path / "dist", VERSION, source=src)
    repo = _make_sample_web_repo(tmp_path)
    init = run_cli("init", "--project", repo, "--artifact", artifact, "--sha256", digest, "--apply", "--json")
    assert init.returncode == 0, init.stdout + init.stderr
    assert all((repo / "vendor/rulebook" / rel).is_file() for rel in PLANTED)
    return repo


# --- AC 2: the payload is data only ---------------------------------------------------------------

def test_mv01_bundled_runtime_and_consumer_zip_hold_no_code_or_executable_file(tmp_path: Path) -> None:
    data = bundled_runtime_dir()
    assert runtime_code_files(data) == []
    tree = build_runtime_tree(ROOT, tmp_path / "consumer")
    zip_path = tmp_path / "consumer.zip"
    zip_deterministic(tree, zip_path, prefix="consumer")
    with zipfile.ZipFile(zip_path) as zf:
        infos = zf.infolist()
    assert infos, "the consumer ZIP is not empty"
    # alpha.13: the browser probes, by exact path, are the only files with a code suffix.
    assert {i.filename.split("/", 1)[1] for i in infos if Path(i.filename).suffix.lower() in RUNTIME_CODE_SUFFIXES} == RUNTIME_PAGE_SCRIPTS
    assert [i.filename for i in infos if (i.external_attr >> 16) & EXECUTE_BITS] == []
    assert sorted(p.relative_to(tree).as_posix() for p in tree.rglob("*") if p.is_file()) == sorted(
        i.filename.split("/", 1)[1] for i in infos)


def test_mv01_generator_leaves_code_files_out_of_a_consumer_tree(tmp_path: Path) -> None:
    src = tmp_path / "src"
    for rel in ("core/a.md", "adapters/eslint.config.mjs", "adapters/x.cjs", "templates/run.sh", "tools/verify.py",
                "tokens/t.js", "schemas/s.pyc", "skills/x/SKILL.md"):
        (src / rel).parent.mkdir(parents=True, exist_ok=True)
        (src / rel).write_text("x\n", encoding="utf-8")
    out = populate_distribution(src, tmp_path / "out", kind="consumer", version=VERSION)
    shipped = sorted(p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file())
    assert shipped == ["MANIFEST.json", "core/a.md", "skills/x/SKILL.md"]


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX execute bits")
def test_mv01_runtime_code_check_reports_execute_bits_and_code_suffixes(tmp_path: Path) -> None:
    (tmp_path / "a.md").write_text("x", encoding="utf-8")
    (tmp_path / "run.md").write_text("x", encoding="utf-8")
    (tmp_path / "run.md").chmod(0o755)
    (tmp_path / "m.MJS").write_text("x", encoding="utf-8")
    assert runtime_code_files(tmp_path) == ["m.MJS", "run.md"]


def _release_zip(tmp_path: Path) -> Path:
    """The fake Release `alpha1_consumer` was installed from; Story 3.3: verify reads only a trusted Runtime."""
    (artifact,) = (tmp_path / "dist").glob("*.zip")
    return artifact


def test_mv01_alpha1_runtime_scripts_and_sitecustomize_never_run(alpha1_consumer: Path, tmp_path: Path) -> None:
    vendor = alpha1_consumer / "vendor/rulebook"
    artifact = _release_zip(tmp_path)
    env, code = run_verify(alpha1_consumer, trust_catalog=trusting(artifact))  # in process, under the exec guard
    cli = run_cli("verify", "--project", alpha1_consumer, "--json", trust_zips=(artifact,))
    cli_env = json.loads(cli.stdout)
    assert sorted(p.name for p in vendor.iterdir() if p.name.startswith(EXECUTED_PREFIX)) == []
    assert (env["status"], code, env["runtimeRoot"]) == ("PASS", 0, str(vendor)), env
    assert (cli_env["status"], cli.returncode, cli_env["runtimeRoot"]) == ("PASS", 0, str(vendor)), cli_env


# --- AC 3: only git, only through kernel.git ----------------------------------------------------------

def test_mv01_changed_scope_starts_only_git_through_kernel_git(alpha1_consumer: Path, tmp_path: Path,
                                                                _verify_exec_guard: exec_guard.GuardRecord) -> None:
    _git(alpha1_consumer, "init", "-q")
    _git(alpha1_consumer, "add", "-A")
    _git(alpha1_consumer, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-qm", "installed")
    (alpha1_consumer / "src/app.css").write_text(".x { color: #abcdef; }\n", encoding="utf-8")
    env, _code = run_verify(alpha1_consumer, scope="changed", trust_catalog=trusting(_release_zip(tmp_path)))
    assert env["scope"] == "changed", env
    assert _verify_exec_guard.processes, "the changed scope asks git for the changed files"
    git_py = str(Path(exec_guard._PACKAGE_DIR or "", "kernel", "git.py"))
    assert {(program, origin) for _event, program, origin in _verify_exec_guard.processes} <= {("git", git_py), ("git.exe", git_py)}
    assert exec_guard.violations(_verify_exec_guard) == []


def test_mv01_exec_guard_reports_other_programs_launchers_and_outside_code(tmp_path: Path) -> None:
    pkg = exec_guard._PACKAGE_DIR
    assert pkg is not None
    record = exec_guard.GuardRecord(
        processes=[("subprocess.Popen", "git", str(pkg / "kernel/git.py")),
                   ("subprocess.Popen", "node", str(pkg / "verify/run.py")),
                   ("subprocess.Popen", "git", str(pkg / "verify/run.py")),
                   ("os.posix_spawn", "python3", str(pkg / "verify/run.py"))],
        code_loads=[("exec", str(pkg / "verify/run.py")),
                    ("exec", str(tmp_path / "vendor/rulebook/tools/verify.py")),
                    ("compile", str(tmp_path / "sitecustomize.py"))],
    )
    found = exec_guard.violations(record)
    assert len(found) == 5 and not any("kernel" in f for f in found), found


# --- AC 4: tools/ call the CLI and the release barrel, never a Runtime script -------------------------

def test_mv01_no_tool_imports_the_verify_shell_or_runs_a_runtime_script() -> None:
    offenders = []
    for path in sorted((ROOT / "tools").glob("*.py")):
        text = path.read_text(encoding="utf-8")
        for node in ast.walk(ast.parse(text)):
            if isinstance(node, ast.ImportFrom) and node.module == "verify" and node.level == 0:
                offenders.append(f"{path.name}: from verify import")
            elif isinstance(node, ast.Import) and any(a.name == "verify" for a in node.names):
                offenders.append(f"{path.name}: import verify")
        if "from verify import" in text or "rulebook/tools/" in text:
            offenders.append(f"{path.name}: text")
    assert offenders == []
