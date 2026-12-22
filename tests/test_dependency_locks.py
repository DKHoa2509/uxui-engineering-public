"""Audit 2026-12-22 items 78-80 (TP-12, FR-20, AD-18): one place chooses versions, every CI install is hash-locked,
and the SBOM lists the packages a user really installs."""
from __future__ import annotations

import importlib.metadata
import re
import tomllib

import pytest

from tests.ci import ROOT, load_workflow, run_text, workflow_files
from uxui_cli.kernel import VERSION, InvalidError
from uxui_cli.release import RUNTIME_REQUIREMENTS_REL, build_sbom, parse_locked_requirements

LOCKS = {
    RUNTIME_REQUIREMENTS_REL: ((), ()),
    "tools/locks/ci.txt": (("dev",), ("release",)),
    "tools/locks/browser.txt": (("browser", "dev"), ("release",)),
}
PIN_RE = re.compile(r"([A-Za-z0-9._-]+)==([^\s;,]+)")
# They rebuild the published 4.0.0-alpha.4 from its fixed commit and compare SHA-256 values, so they keep the
# versions that release was built with.
FROZEN_WORKFLOWS = {"public-alpha4-rehearsal.yml", "public-alpha4-release-proof.yml"}
PIP_INSTALL_RE = re.compile(r"pip install ([^\n]+)")
LOCKED_OPTIONS = "--require-hashes --only-binary :all: -r "
# The checkout itself, or a wheel the job built; never with dependencies.
OWN_CODE_INSTALLS = ("--no-deps --no-build-isolation -e .", "--no-deps --no-index ")


def _normalized(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def _pins(requirements: list[str]) -> dict[str, str]:
    matches = [PIN_RE.fullmatch(r.split(";")[0].strip()) for r in requirements]
    assert all(matches), f"every version in pyproject.toml is exact: {requirements}"
    return {_normalized(m[1]): m[2] for m in matches if m}


def _locked(rel: str) -> dict[str, set[str]]:
    out: dict[str, set[str]] = {}
    for req in parse_locked_requirements((ROOT / rel).read_text(encoding="utf-8")):
        out.setdefault(req.name, set()).add(req.version)
    return out


@pytest.fixture(scope="module")
def pyproject() -> dict:
    return tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))


@pytest.mark.parametrize("rel", sorted(LOCKS))
def test_audit78_every_version_of_pyproject_is_in_the_lock(pyproject: dict, rel: str) -> None:
    extras, groups = LOCKS[rel]
    project = pyproject["project"]
    wanted = _pins(project["dependencies"])
    for extra in extras:
        wanted |= _pins(project["optional-dependencies"][extra])
    for group in groups:
        wanted |= _pins(pyproject["dependency-groups"][group])
    locked = _locked(rel)
    stale = {n: (v, locked.get(n)) for n, v in wanted.items() if locked.get(n) != {v}}
    assert stale == {}, "run `python tools/lock_dependencies.py`"


def test_audit78_locks_agree_on_every_shared_package() -> None:
    runtime, ci, browser = (_locked(rel) for rel in (RUNTIME_REQUIREMENTS_REL, "tools/locks/ci.txt", "tools/locks/browser.txt"))
    assert runtime.items() <= ci.items() and ci.items() <= browser.items()


@pytest.mark.parametrize("line", ["demo==1.0", "demo>=1.0 --hash=sha256:" + "a" * 64, "demo==1.0 --hash=md5:" + "a" * 32, "-e ."])
def test_audit78_a_line_without_exact_version_and_sha256_is_refused(line: str) -> None:
    with pytest.raises(InvalidError, match="not pinned"):
        parse_locked_requirements(line + "\n")


def test_audit78_every_pip_install_of_a_workflow_is_hash_locked() -> None:
    errors, checked = [], 0
    for path in workflow_files():
        if path.name in FROZEN_WORKFLOWS:
            continue
        for name, job in load_workflow(path)["jobs"].items():
            for args in PIP_INSTALL_RE.findall(run_text(job)):
                checked += 1
                if not args.startswith((LOCKED_OPTIONS, *OWN_CODE_INSTALLS)):
                    errors.append(f"{path.name}: {name}: pip install {args}")
    assert checked and errors == []


def _requirements_of(name: str) -> list[str]:
    """Names a package installed here needs in this environment (extras left out)."""
    markers = pytest.importorskip("packaging.requirements")
    parsed = [markers.Requirement(r) for r in importlib.metadata.requires(name) or []]
    return [_normalized(r.name) for r in parsed if r.marker is None or r.marker.evaluate({"extra": ""})]


def test_audit79_runtime_lock_holds_every_transitive_package(pyproject: dict) -> None:
    todo, seen = list(_pins(pyproject["project"]["dependencies"])), set()
    while todo:
        name = todo.pop()
        if name not in seen:
            seen.add(name)
            todo += _requirements_of(name)
    assert seen <= set(_locked(RUNTIME_REQUIREMENTS_REL))
    assert "webencodings" in seen, "a package only another package needs is followed"


def test_audit79_sbom_lists_every_locked_package_with_its_hashes() -> None:
    text = (ROOT / RUNTIME_REQUIREMENTS_REL).read_text(encoding="utf-8")
    locked = parse_locked_requirements(text)
    sbom = build_sbom(VERSION, text)
    assert sbom["metadata"]["component"]["version"] == VERSION
    assert [(c["name"], c["version"]) for c in sbom["components"]] == [(r.name, r.version) for r in locked]
    for component, req in zip(sbom["components"], locked, strict=True):
        assert component["purl"] == f"pkg:pypi/{req.name}@{req.version}"
        assert component["licenses"][0]["license"]["id"]
        (reference,) = component["externalReferences"]
        assert [h["content"] for h in reference["hashes"]] == list(req.sha256) and req.sha256


def test_audit79_a_package_only_some_interpreters_install_names_its_marker() -> None:
    lock = f"typing-extensions==4.16.0 ; python_full_version < '3.13' --hash=sha256:{'a' * 64}\n"
    (component,) = build_sbom(VERSION, lock)["components"]
    assert component["properties"][0]["value"] == "python_full_version < '3.13'"


def test_audit79_a_dependency_without_a_recorded_license_stops_the_build() -> None:
    with pytest.raises(InvalidError, match="No license recorded for the locked dependency demo"):
        build_sbom(VERSION, f"demo==1.0 --hash=sha256:{'a' * 64}\n")
