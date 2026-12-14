"""Story 7.3a AC 3 (FR-57; AD-14): `uxui doctor --json` lists, per App scope using the Token bridge, the contrast
pair roles its effective mapping leaves out (`tokenRolesUnmapped`); an App scope not using the bridge is absent.

The «bảng shadcn» project of `test_verify_token_contrast.py` (`web` maps 15 pair roles, `admin` uses no bridge). PATH
is an empty fixture directory, so no Host CLI is found and nothing is run.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from tests.contrast_fixtures import SHADCN_TABLE, TOKEN_DIR
from tests.test_verify_jsx_run import enterprise  # noqa: F401  (module fixture)
from tests.test_verify_token_contrast import _shadcn_project
from tests.token_bridge_fixtures import full_bridge_doc, write_bridge
from uxui_cli.kernel import load_source_json
from uxui_cli.main import main
from uxui_cli.tokens import contrast_pairs, required_roles

MISSING = sorted(required_roles(contrast_pairs(load_source_json(TOKEN_DIR / "contrast-pairs.json")))
                 - set(SHADCN_TABLE.values()))


def _doctor(capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch, tmp_path: Path,
            repo: Path) -> dict[str, list[str]]:
    empty = tmp_path / "bin"
    empty.mkdir(exist_ok=True)
    monkeypatch.setenv("PATH", str(empty))
    main(["doctor", "--project", str(repo), "--json"])
    return json.loads(capsys.readouterr().out)["tokenRolesUnmapped"]


def test_story_7_3a_doctor_lists_the_unmapped_roles_of_web_only(
        enterprise: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,  # noqa: F811
        capsys: pytest.CaptureFixture[str]) -> None:
    unmapped = _doctor(capsys, monkeypatch, tmp_path, _shadcn_project(enterprise, tmp_path))
    assert unmapped == {"web": MISSING} and len(MISSING) == 39


def test_story_7_3a_doctor_lists_nothing_for_a_full_role_bridge(
        enterprise: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,  # noqa: F811
        capsys: pytest.CaptureFixture[str]) -> None:
    repo = _shadcn_project(enterprise, tmp_path)
    write_bridge(repo, full_bridge_doc())
    assert _doctor(capsys, monkeypatch, tmp_path, repo) == {"web": [], "admin": []}
