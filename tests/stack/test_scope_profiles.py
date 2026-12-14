"""Story 5.2 (FR-24; AD-9): `context` and `doctor` report Profiles per App scope through `config.detect_profiles`."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from tests.config.helpers import alpha1_config
from tests.fixtures.stack_monorepo import build_monorepo
from uxui_cli.context import project_doctor, resolve_context

FIELD = "appScopeProfiles"


def _by_name(rows: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    return {r["name"]: r for r in rows}


def test_story_5_2_context_and_doctor_report_profiles_of_the_proposed_app_scopes(tmp_path: Path) -> None:
    repo = build_monorepo(tmp_path / "mono")
    ctx = _by_name(resolve_context(repo, strict_pin=False)[FIELD])
    doc = _by_name(project_doctor(repo)[FIELD])
    assert ctx == doc
    assert ctx["web"]["detectedProfiles"] == ["saas-erp-crm"] and ctx["web"]["profileDetection"] == "signals"
    assert ctx["site"]["profileDetection"] == "none"


def test_story_5_2_configured_app_scopes_get_their_profiles(tmp_path: Path) -> None:
    repo = build_monorepo(tmp_path / "mono")
    cfg = alpha1_config()
    for key in ("rulebookVersion", "packagePath", "packageManifestSha256"):
        cfg.pop(key, None)
    cfg["schemaVersion"] = 2
    cfg["scopes"] = [{"name": "admin", "sourceRoots": ["apps/web/src"]}, {"name": "site", "sourceRoots": ["apps/site/src"]}]
    (repo / "design.config.json").write_text(json.dumps(cfg), encoding="utf-8")
    ctx = resolve_context(repo, strict_pin=False)
    rows = _by_name(ctx[FIELD])
    assert sorted(rows) == ["admin", "site"]
    assert rows["admin"]["detectedProfiles"] == ["saas-erp-crm"]
    assert _by_name(project_doctor(repo)[FIELD]) == rows
