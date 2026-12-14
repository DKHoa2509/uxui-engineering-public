"""Story 5.7, last AC (owner decision 2026-12-13): where the `paths.*` files of a `--config` live.

With an external config every relative `paths.*` (budget, support matrix, exception register, Baseline, token bridge;
also the alpha.1 `*Ref` names and the `<paths.root>/<name>` defaults) resolves against the directory of the config
file, and an absolute `paths.*` is allowed. The root `design.config.json` keeps the R1 rule: project-relative only.
A missing file is still `MISSING_PATH`, and an external config always carries `EXTERNAL_CONFIG` (never `PASS`).
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

import pytest

from tests.test_verify_external_config import GOVERNANCE_DIRS, _copy_governance, _outside
from tests.test_verify_pass_guarantee import _edit_config, _release_repo, _verify, enterprise
from uxui_cli.config import DEFAULT_SEEDED_NAMES
from uxui_cli.kernel import ConflictError, InvalidError
from uxui_cli.verify import ConfigSource, seeded_file

__all__ = ["enterprise"]  # module fixture shared with the PASS guarantee tests
# alpha.1 `*Ref` names of the fixture config -> their `paths` keys.
REF_KEYS = {"exceptionRegisterRef": "exceptions", "performanceBudgetRef": "performanceBudget",
            "supportMatrixRef": "supportMatrix"}


def _v2_paths(cfg_file: Path, paths: dict[str, str]) -> None:
    """Rewrite `cfg_file` as schema v2 with `paths` instead of the alpha.1 `*Ref` names."""
    cfg: dict[str, Any] = json.loads(cfg_file.read_text(encoding="utf-8"))
    for ref in REF_KEYS:
        cfg.pop(ref, None)
    cfg.update(schemaVersion=2, paths=paths)
    cfg_file.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")


def _ref_paths(repo: Path) -> dict[str, str]:
    cfg: dict[str, Any] = json.loads((repo / "design.config.json").read_text(encoding="utf-8"))
    return {key: cfg[ref] for ref, key in REF_KEYS.items()}


def test_ac_relative_paths_resolve_next_to_the_external_config(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _release_repo(enterprise, tmp_path / "repo")
    external = _outside(tmp_path, repo)
    code, env = _verify(capsys, repo, "--scope", "full", "--config", str(external))
    assert (code, env["status"], env["reasonCode"]) == (0, "NO_NEW_ISSUES", "EXTERNAL_CONFIG"), env
    # The files next to the config are read, not the repo's: an invalid budget there is refused.
    (external.parent / "testing" / "performance-budget.json").write_text("{}", encoding="utf-8")
    code, env = _verify(capsys, repo, "--scope", "full", "--config", str(external))
    assert (code, env["status"], env["reasonCode"]) == (2, "ERROR", "CONFIG_INVALID"), env


def test_ac_missing_file_next_to_the_external_config_is_missing_path(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """The repo still has its governance files; the external folder does not: no fallback to the repo."""
    repo = _release_repo(enterprise, tmp_path / "repo")
    external = _outside(tmp_path, repo)
    for name in GOVERNANCE_DIRS:
        shutil.rmtree(external.parent / name)
    code, env = _verify(capsys, repo, "--scope", "full", "--config", str(external))
    assert env["status"] != "PASS" and env["reasonCode"] == "MISSING_PATH", env
    assert code != 0


def test_ac_paths_root_and_v2_paths_resolve_next_to_the_external_config(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _release_repo(enterprise, tmp_path / "repo")
    review = tmp_path / "review"
    _copy_governance(repo, review / "gov")
    external = review / "design.config.json"
    external.write_bytes((repo / "design.config.json").read_bytes())
    _v2_paths(external, {"root": "gov", "performanceBudget": "gov/testing/performance-budget.json",
                         "supportMatrix": "gov/testing/support-matrix.json"})  # exceptions: <root>/default name
    code, env = _verify(capsys, repo, "--scope", "full", "--config", str(external))
    assert (code, env["status"], env["reasonCode"]) == (0, "NO_NEW_ISSUES", "EXTERNAL_CONFIG"), env
    assert env["conformanceGaps"] == [{"code": "EXTERNAL_CONFIG", "count": 1, "detail": str(external.resolve())}]


def test_ac_absolute_paths_are_allowed_in_an_external_config_never_pass(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _release_repo(enterprise, tmp_path / "repo")
    elsewhere = tmp_path / "shared-governance"
    _copy_governance(repo, elsewhere)
    external = tmp_path / "review" / "design.config.json"
    external.parent.mkdir()
    external.write_bytes((repo / "design.config.json").read_bytes())
    _v2_paths(external, {k: str(elsewhere / v) for k, v in _ref_paths(repo).items()})
    for release, expected in ((False, 0), (True, 1)):
        code, env = _verify(capsys, repo, "--scope", "full", "--config", str(external),
                            *(["--release"] if release else []))
        assert (code, env["status"], env["reasonCode"]) == (expected, "NO_NEW_ISSUES", "EXTERNAL_CONFIG"), env
    shutil.rmtree(elsewhere / "testing")
    code, env = _verify(capsys, repo, "--scope", "full", "--config", str(external), "--redact-paths")
    assert env["reasonCode"] == "MISSING_PATH" and code != 0, env
    assert str(elsewhere) not in json.dumps(env) and str(elsewhere.resolve()) not in json.dumps(env), env


def test_ac_root_design_config_keeps_project_relative_paths_only(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _release_repo(enterprise, tmp_path / "repo")
    relative = _ref_paths(repo)
    absolute = {k: str(repo / v) for k, v in relative.items()}
    _v2_paths(repo / "design.config.json", absolute)
    code, env = _verify(capsys, repo, "--scope", "full")
    assert (env["status"], env["reasonCode"]) == ("BLOCKED", "PATH_TRAVERSAL"), env
    assert code != 0
    _edit_config(repo, paths=relative)  # the same files, project-relative: certified again
    code, env = _verify(capsys, repo, "--scope", "full", "--release")
    assert (code, env["status"], env["conformanceGaps"]) == (0, "PASS", []), env


@pytest.mark.parametrize("key", sorted(DEFAULT_SEEDED_NAMES))
def test_ac_seeded_file_resolves_every_paths_key(tmp_path: Path, key: str) -> None:
    """Every `paths` key (Baseline and token bridge included) follows the same rule."""
    root, review = tmp_path / "repo", tmp_path / "review"
    root.mkdir()
    review.mkdir()
    external = ConfigSource(review / "x.json", external=True)
    project = ConfigSource(root / "design.config.json", external=False)
    relative = {"paths": {key: "g/file.json"}}
    assert seeded_file(root, external, relative, key, exists=False) == review / "g" / "file.json"
    assert seeded_file(root, project, relative, key, exists=False) == (root / "g" / "file.json").resolve()
    assert seeded_file(root, external, {}, key, exists=False) == review / DEFAULT_SEEDED_NAMES[key]
    absolute = {"paths": {key: str(tmp_path / "abs.json")}}
    assert seeded_file(root, external, absolute, key, exists=False) == tmp_path / "abs.json"
    with pytest.raises(ConflictError):
        seeded_file(root, project, absolute, key, exists=False)
    with pytest.raises(InvalidError) as missing:
        seeded_file(root, external, relative, key)
    assert missing.value.reason_code == "MISSING_PATH"
