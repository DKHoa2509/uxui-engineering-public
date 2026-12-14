"""Story 3.6 AC 5 (FR-12; AD-5, AD-15): `runtimeVersion` is the Runtime used; older Pins warn, too old ones block.

The CLI of release 5.0.0 is a copy of the `two_releases` Framework clone at its last release commit (payload built
there); it trusts the fixture-released r3 and 5.0.0 from its own Trust catalog (alpha.2 only on its release commit). Consumers run through the Story 2.10b runner.
"""
from __future__ import annotations

from pathlib import Path

from tests.generated.workspace import git, run_python
from tests.lifecycle_guards.consumer import build_release
from tests.runtime_trust.project import install_release, sample_repo, verify
from uxui_cli.kernel import MIN_SUPPORTED_RUNTIME

OLDER = {"code": "RUNTIME_OLDER_THAN_CLI", "count": 1}
PAYLOAD_BUILDER = "tools/build_runtime_payload.py"
# A version below `MIN_SUPPORTED_RUNTIME` (4.0.0-alpha.1): the oldest Runtime the CLI still reads.
TOO_OLD = "4.0.0-alpha.0"


def _cli_of_r5(tmp_path: Path, two_releases: dict) -> Path:
    fw = tmp_path / "cli-5"
    git(tmp_path, "clone", "-q", two_releases["r5"]["frameworkClone"], str(fw))
    built = run_python(fw, PAYLOAD_BUILDER)
    assert built.returncode == 0, built.stdout + built.stderr
    return fw


def test_story_3_6_ac5_older_pin_warns_and_keeps_status_and_exit(tmp_path: Path, two_releases: dict) -> None:
    cli = _cli_of_r5(tmp_path, two_releases)
    runs = {}
    for key in ("r3", "r5"):
        repo = sample_repo(tmp_path, key)
        install_release(repo, two_releases[key], code_root=cli)
        runs[key] = verify(repo, code_root=cli)
    (old_code, old), (new_code, new) = runs["r3"], runs["r5"]
    assert (old["runtimeVersion"], new["runtimeVersion"]) == (two_releases["r3"]["version"], two_releases["r5"]["version"])
    assert old["runtimeTrust"] == new["runtimeTrust"] == "catalog", (old, new)
    assert OLDER in old["warnings"] and OLDER not in new["warnings"], (old["warnings"], new["warnings"])
    assert (old_code, old["status"], old["reasonCode"]) == (new_code, new["status"], new["reasonCode"]), (old, new)


def test_story_3_6_ac5_trusted_runtime_below_min_supported_is_runtime_unsupported(tmp_path: Path) -> None:
    assert MIN_SUPPORTED_RUNTIME == "4.0.0-alpha.1"
    rel = build_release(tmp_path / "rel", TOO_OLD, new_skill=False)
    repo = sample_repo(tmp_path, "old")
    release = {"version": TOO_OLD, "consumerZip": str(rel.zip_path), "consumerZipSha256": rel.sha256}
    install_release(repo, release)
    code, env = verify(repo, trust_zips=(rel.zip_path,))
    assert (code, env["status"], env["reasonCode"]) == (4, "BLOCKED", "RUNTIME_UNSUPPORTED"), env
    assert env["runtimeTrust"] is None and env["runtimeVersion"] is None, env
