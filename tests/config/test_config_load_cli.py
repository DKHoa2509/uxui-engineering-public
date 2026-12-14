"""Story 5.1 (FR-53; AD-9, AD-5): every command that loads `design.config.json` stops with `ERROR`, exit 2,
`CONFIG_INVALID` and the JSON Pointers of the keys in error (`configPaths`); a v2 config using `paths` instead of the
alpha.1 `*Ref` names verifies like the `*Ref` one. Runs `uxui_cli.main` in process."""
from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

import pytest

from tests.config.helpers import alpha1_config
from tests.regression import build_fixtures
from uxui_cli.main import main

ROOT = Path(__file__).resolve().parents[2]
EXIT_CONFIG_INVALID = 2


@pytest.fixture(scope="module")
def enterprise(tmp_path_factory: pytest.TempPathFactory) -> Path:
    _dist, fixtures = build_fixtures(ROOT, tmp_path_factory.mktemp("config-load"))
    return fixtures / "enterprise"


def _run(capsys: pytest.CaptureFixture[str], *argv: str) -> tuple[int, dict[str, Any]]:
    code = main([*argv, "--json"])
    env: dict[str, Any] = json.loads(capsys.readouterr().out)
    return code, env


def _project(tmp_path: Path, cfg: Any) -> Path:
    (tmp_path / "src").mkdir()
    (tmp_path / "design.config.json").write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
    return tmp_path


BAD_CONFIGS = {
    "adapters-object": ({**alpha1_config(), "adapters": {"jsx": {}}}, ["/adapters"]),
    "duplicate-scope-name": ({**alpha1_config(), "scopes": [{"name": "w", "sourceRoots": ["a"]},
                                                            {"name": "w", "sourceRoots": ["b"]}]},
                             ["/scopes/0/name", "/scopes/1/name"]),
    "ref-and-paths-differ": ({**alpha1_config(), "paths": {"exceptions": "x.json"}},
                             ["/exceptionRegisterRef", "/paths/exceptions"]),
    "array": ([1, 2], [""]),
}


@pytest.mark.parametrize("case", sorted(BAD_CONFIGS))
def test_story_5_1_verify_stops_with_config_invalid_and_json_pointers(
        tmp_path: Path, capsys: pytest.CaptureFixture[str], case: str) -> None:
    cfg, pointers = BAD_CONFIGS[case]
    code, env = _run(capsys, "verify", "--project", str(_project(tmp_path, cfg)))
    assert (code, env["status"], env["reasonCode"]) == (EXIT_CONFIG_INVALID, "ERROR", "CONFIG_INVALID"), env
    if case != "array":  # Story 2.12: a non-object stops before the load checks (no key to name)
        assert env["configPaths"] == pointers


def test_story_5_1_context_stops_with_config_invalid(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    cfg, pointers = BAD_CONFIGS["duplicate-scope-name"]
    code, env = _run(capsys, "context", "--project", str(_project(tmp_path, cfg)))
    assert (code, env["status"], env["reasonCode"], env["configPaths"]) == (
        EXIT_CONFIG_INVALID, "ERROR", "CONFIG_INVALID", pointers), env


def test_story_5_1_init_on_existing_invalid_config_is_config_invalid(
        tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    cfg, pointers = BAD_CONFIGS["ref-and-paths-differ"]
    repo = _project(tmp_path, cfg)
    before = (repo / "design.config.json").read_bytes()
    code, env = _run(capsys, "init", "--project", str(repo))
    assert (code, env["reasonCode"], env["configPaths"]) == (EXIT_CONFIG_INVALID, "CONFIG_INVALID", pointers), env
    assert (repo / "design.config.json").read_bytes() == before


def test_story_5_1_bad_cli_argument_stays_invalid_input(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _project(tmp_path, alpha1_config())
    code, env = _run(capsys, "verify", "--project", str(repo), "--base", "HEAD")  # --base needs a narrow scope
    assert env["reasonCode"] != "CONFIG_INVALID", env


def test_story_5_1_paths_instead_of_ref_names_verifies_the_same(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    results = []
    for name, use_paths in (("refs", False), ("paths", True)):
        repo = Path(shutil.copytree(enterprise, tmp_path / name))
        cfg = json.loads((repo / "design.config.json").read_text(encoding="utf-8"))
        cfg = {k: v for k, v in cfg.items() if k != "rulebookVersion"} | {"schemaVersion": 2}
        if use_paths:
            refs = {"performanceBudgetRef": "performanceBudget", "supportMatrixRef": "supportMatrix",
                    "exceptionRegisterRef": "exceptions"}
            cfg = {k: v for k, v in cfg.items() if k not in refs} | {"paths": {refs[k]: cfg[k] for k in refs}}
        (repo / "design.config.json").write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
        code, env = _run(capsys, "verify", "--project", str(repo))
        results.append((code, env["status"], env["reasonCode"], env["issues"], env["conformanceGaps"], env.get("error")))
    assert results[0][1] != "ERROR", results[0]
    assert results[0] == results[1]
