"""TR-09 and TR-12 regression (Story 5.5; FR-54; AD-5, AD-9): Project rules rank after the floor, a Check the repo's
own gate replaces is disabled with a reason instead of reported twice.

`baseline-cli` proof: only `tests.ledger` helpers and alpha.1 commands and flags (`init --project --artifact --sha256
--apply --json`, `context --project --json`, `verify --project --json`). The Release artifact is an alpha.1-format ZIP
of the consumer content of the Framework under test (see `tests/test_verify_changed_scope_baseline.py`).

alpha.1 accepted `projectRules` and `checks` in a schema v2 config and ignored both: `uxui context` kept its five
precedence items with no Project rules tier, and `uxui verify` still ran a disabled Check (the repo's ESLint rule and
the Framework both reported the same raw color, TR-12).
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

from tests.ledger.cli import run_cli
from tests.ledger.constants import finding_marker
from tests.ledger.fake_release import build_fake_consumer_zip
from tests.test_verify_changed_scope_baseline import APP_CSS, INDEX_HTML, RAW_COLOR_CSS, VERSION, _release_source

PROJECT_RULES = [{"path": "DESIGN-SYSTEM.md", "section": "Colors", "summary": "Only semantic color tokens"}]
CSS_CHECK = "css-design-values"
# Story 6.9b: `raw-literal-sweep` reports the same raw colour; a repo gate replacing raw-value checks disables both.
SWEEP_CHECK = "raw-literal-sweep"
DISABLED = {"enabled": False, "reason": "eslint no-hardcoded-hex-colors reports raw colors",
            "replacedBy": "pnpm ui:governance"}


def _envelope(proc: subprocess.CompletedProcess[str]) -> dict[str, Any]:
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError:
        return {"stdout": proc.stdout, "stderr": proc.stderr}


def _installed(tmp_path: Path, extra: dict[str, Any]) -> tuple[Path, Path]:
    artifact, digest = build_fake_consumer_zip(tmp_path / "dist", VERSION, source=_release_source(tmp_path / "src"))
    project = tmp_path / "web-app"
    (project / "src").mkdir(parents=True)
    (project / "src/index.html").write_text(INDEX_HTML, encoding="utf-8", newline="\n")
    (project / "src/app.css").write_text(APP_CSS, encoding="utf-8", newline="\n")
    init = run_cli("init", "--project", project, "--artifact", artifact, "--sha256", digest, "--apply", "--json")
    assert init.returncode == 0, init.stdout + init.stderr
    cfg_file = project / "design.config.json"
    cfg = json.loads(cfg_file.read_text(encoding="utf-8"))
    cfg_file.write_text(json.dumps({**cfg, **extra}, indent=2) + "\n", encoding="utf-8", newline="\n")
    return project, artifact


def test_tr09_context_ranks_project_rules_after_the_mandatory_floor(tmp_path: Path) -> None:
    project, artifact = _installed(tmp_path, {"projectRules": PROJECT_RULES})
    proc = run_cli("context", "--project", project, "--json", trust_zips=(artifact,))
    env = _envelope(proc)
    precedence = env.get("policyPrecedence") or []
    observed = (proc.returncode, len(precedence), [p.split(" ", 2)[1:2] for p in precedence], env.get("projectRules"))
    assert observed == (0, 3, [["Mandatory"], ["Project"], ["Other"]], PROJECT_RULES), (
        f"{finding_marker('TR-09')} {observed}")


def test_tr12_check_replaced_by_the_repo_gate_is_disabled_with_reason(tmp_path: Path) -> None:
    project, artifact = _installed(tmp_path, {"checks": {CSS_CHECK: DISABLED, SWEEP_CHECK: DISABLED}})
    (project / "src/bad.css").write_text(RAW_COLOR_CSS, encoding="utf-8", newline="\n")
    proc = run_cli("verify", "--project", project, "--json", trust_zips=(artifact,))
    env = _envelope(proc)
    observed = (env.get("status"), env.get("reasonCode"), proc.returncode, env.get("issues"),
                [d.get("checkId") for d in env.get("checksDisabled") or []])
    assert observed == ("NO_NEW_ISSUES", "CHECKS_DISABLED", 0, [], [CSS_CHECK, SWEEP_CHECK]), (
        f"{finding_marker('TR-12')} {observed} {env}")
