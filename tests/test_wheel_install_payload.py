"""Story 1.7 (FR-19, AD-3): wheel install without its payload, install mode detection, wheel contents.

Post-fix tests (they import `uxui_cli` and `tools/`); the TP-01 regression is `tests/test_wheel_install.py`.
"""
from __future__ import annotations

import importlib
import json
import shutil
import tomllib
import zipfile
from pathlib import Path
from types import ModuleType

import pytest

from tests.ledger.cli import PACKAGE_DIR_NAME, install_copy, package_tree_digest, run_cli
from tests.ledger.constants import finding_marker
from tests.ledger.proof import judge
from uxui_cli import frameworkdata as fd
from uxui_cli.kernel import FRAMEWORK_ROOT, VERSION, dump_json
from uxui_cli.release import package_report, run_package_verify

REPO = Path(__file__).resolve().parents[1]
EXIT_UNAVAILABLE = 3
EXIT_FAIL = 1


@pytest.fixture()
def check_wheel(monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    """`tools/check_wheel.py`, imported the way the tools import each other (flat, from tools/)."""
    monkeypatch.syspath_prepend(str(REPO / "tools"))
    return importlib.import_module("check_wheel")


def _commands(project: Path) -> list[list[str]]:
    return [
        ["verify", "--package", "--json"],
        ["init", "--project", str(project), "--agents", "codex", "--dry-run", "--json"],
        ["skills", "list", "--json", "--project", str(project)],
    ]


def test_wheel_install_without_payload_stops_with_framework_data_missing(tmp_path: Path) -> None:
    site = install_copy(tmp_path / "install")
    shutil.rmtree(site / fd.DATA_DIR_REL / fd.RUNTIME_DIR_NAME)
    project, cwd = tmp_path / "consumer", tmp_path / "cwd"
    project.mkdir()
    cwd.mkdir()
    for argv in _commands(project):
        proc = run_cli(*argv, code_root=site, cwd=cwd)
        out = json.loads(proc.stdout)
        assert proc.returncode == EXIT_UNAVAILABLE, (argv, out)
        assert out["reasonCode"] == fd.DATA_MISSING_CODE, (argv, out)
        assert fd.REINSTALL_HINT in json.dumps(out), (argv, out)


def test_source_checkout_detected_and_site_packages_not(tmp_path: Path) -> None:
    assert fd.source_checkout_root() == FRAMEWORK_ROOT
    assert fd.is_source_checkout(REPO)
    assert not fd.is_source_checkout(install_copy(tmp_path / "install"))


def test_wheel_mode_package_verify_checks_payload_against_manifest() -> None:
    envelope, code = run_package_verify(None)
    assert code == 0 and envelope["status"] == "PASS", envelope
    result = envelope["result"]
    assert result["installMode"] == "wheel" and result["payload"]["artifactManifest"] == "match"
    assert result["payload"]["runtimeDigest"] == fd.runtime_digest(fd.bundled_artifact_manifest())
    checkout = package_report(REPO, version=VERSION)
    assert (result["rules"], result["contrastChecks"]) == (checkout["rules"], checkout["contrastChecks"])


def test_wheel_mode_package_verify_fails_on_payload_byte_edit(tmp_path: Path) -> None:
    site = install_copy(tmp_path / "install")
    rulebook = site / fd.DATA_DIR_REL / fd.RUNTIME_DIR_NAME / "RULEBOOK.md"
    rulebook.write_bytes(rulebook.read_bytes() + b"\n")
    proc = run_cli("verify", "--package", "--json", code_root=site, cwd=tmp_path)
    out = json.loads(proc.stdout)
    assert proc.returncode == EXIT_FAIL and out["status"] == "FAIL", out
    assert out["result"]["installMode"] == "wheel"


def test_pyproject_ships_payload_as_package_data() -> None:
    data = tomllib.loads((REPO / "pyproject.toml").read_text(encoding="utf-8"))
    patterns = data["tool"]["setuptools"]["package-data"][fd.DATA_PACKAGE]
    assert fd.ARTIFACT_MANIFEST_NAME in patterns
    assert any(p.startswith(fd.RUNTIME_DIR_NAME + "/") for p in patterns)


def _fake_wheel(path: Path, names: dict[str, bytes]) -> Path:
    with zipfile.ZipFile(path, "w") as zf:
        for name, data in names.items():
            zf.writestr(name, data)
    return path


def _good_entries(check_wheel: ModuleType) -> dict[str, bytes]:
    names = {f"{PACKAGE_DIR_NAME}/{p}": (REPO / PACKAGE_DIR_NAME / p).read_bytes() for p in check_wheel.source_modules(REPO)}
    runtime = fd.bundled_runtime_dir()
    for p in runtime.rglob("*"):
        if p.is_file():
            names[f"{fd.DATA_DIR_REL}/{fd.RUNTIME_DIR_NAME}/{p.relative_to(runtime).as_posix()}"] = p.read_bytes()
    manifest = dump_json(fd.bundled_artifact_manifest()).encode("utf-8")
    names[f"{fd.DATA_DIR_REL}/{fd.ARTIFACT_MANIFEST_NAME}"] = manifest
    names["uxui_engineering-0.dist-info/METADATA"] = b"Name: uxui-engineering\n"
    return names


def test_wheel_contents_check_accepts_complete_wheel_and_rejects_gaps(tmp_path: Path, check_wheel: ModuleType) -> None:
    good = _good_entries(check_wheel)
    assert check_wheel.wheel_problems(_fake_wheel(tmp_path / "good.whl", good), REPO) == []
    extra = dict(good, **{"tools/verify.py": b""})
    assert any("outside" in p for p in check_wheel.wheel_problems(_fake_wheel(tmp_path / "extra.whl", extra), REPO))
    no_data = {k: v for k, v in good.items() if f"/{fd.RUNTIME_DIR_NAME}/skills/" not in k}
    assert check_wheel.wheel_problems(_fake_wheel(tmp_path / "nodata.whl", no_data), REPO) != []
    no_module = {k: v for k, v in good.items() if k != f"{PACKAGE_DIR_NAME}/main.py"}
    assert any("main.py" in p for p in check_wheel.wheel_problems(_fake_wheel(tmp_path / "nomod.whl", no_module), REPO))


def test_proof_accepts_install_copy_of_baseline_code_only(tmp_path: Path) -> None:
    site = install_copy(tmp_path / "install")
    node = "tests/x.py::test_x"
    call = {"test": node, "args": ["--version"], "usageRejected": False,
            "module": str(site / PACKAGE_DIR_NAME / "main.py"), "moduleTreeDigest": package_tree_digest(site / PACKAGE_DIR_NAME)}
    payload = {"outcomes": {node: "failed-assertion"}, "messages": {node: f"{finding_marker('TP-01')} x"}}
    findings = {node: ["TP-01"]}
    assert judge([node], payload, [call], REPO, "failed-assertion", findings=findings) == []
    (site / PACKAGE_DIR_NAME / "main.py").write_text("# edited\n", encoding="utf-8")
    edited = dict(call, moduleTreeDigest=package_tree_digest(site / PACKAGE_DIR_NAME))
    assert judge([node], payload, [edited], REPO, "failed-assertion", findings=findings) != []


def test_installer_bytecode_in_payload_is_not_a_runtime_file(tmp_path: Path) -> None:
    """Byte-code left in the payload (an old wheel's `tools/*.py` compiled by pip) is never copied by `init`.

    Story 3.2 (AD-2): the Runtime ships no `.py` file any more, so the byte-code is planted by hand.
    """
    site = install_copy(tmp_path / "install")
    runtime = site / fd.DATA_DIR_REL / fd.RUNTIME_DIR_NAME
    assert sorted(runtime.rglob("*.py")) == [], "Story 3.2: the Runtime is data only"
    cache = runtime / "tools" / "__pycache__"
    cache.mkdir(parents=True)
    (cache / "verify.cpython-311.pyc").write_bytes(b"\0bytecode")
    project, cwd = tmp_path / "consumer", tmp_path / "cwd"
    project.mkdir()
    cwd.mkdir()
    package = run_cli("verify", "--package", "--json", code_root=site, cwd=cwd)
    assert package.returncode == 0, package.stdout
    init = run_cli("init", "--project", str(project), "--agents", "codex", "--apply", "--json", code_root=site, cwd=cwd)
    assert init.returncode == 0, init.stdout + init.stderr
    assert not list(project.rglob("__pycache__"))
