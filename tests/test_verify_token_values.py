"""Story 7.2 (FR-51; AD-5, AD-10, AD-14): Consumer token values in a verify run.

Fixtures copy the Reference consumer `enterprise` (`tests/token_bridge_fixtures.py`, App scope `web` = `src`). This
module's name starts with `test_verify`, so `exec_guard` blocks every process but `git`.
- AC 1: a `tokenSources` file outside every App scope (`packages/ui/...`) is parsed; `bridgedTokenUsageCount` is in
  the Envelope at every status (0 on `PASS`).
- AC 4: `TOKEN_UNRESOLVED` is a `check` code, Check `NOT_RUN`, no exit code; a Check carrying it makes the run
  `PARTIAL` while File UI was checked.
- AC 6: a mapping whose resolved value kind differs from the role's `$type` stops the run: `ERROR`, exit 2,
  `TOKEN_BRIDGE_INVALID`, each entry naming token, role, `$type` and value kind; `--radius` -> `semantic.radius.control`
  stays valid.
"""
from __future__ import annotations

from pathlib import Path

from tests.test_verify_jsx_run import _verify, enterprise  # noqa: F401  (module fixture)
from tests.token_bridge_fixtures import bridge_doc, bridged_project, full_bridge_doc
from uxui_cli.kernel import Level, ReasonCode, Status
from uxui_cli.verify import CheckOutcome, FileOutcome, aggregate_run

PACKAGE_CSS = "packages/ui/src/styles/index.css"
PLAIN = "export const A = () => <div />;\n"
TOKENS = ":root { --muted-foreground: 215 16% 47%; --radius: 0.5rem; }\n"
SWAPPED = {"--muted-foreground": "semantic.radius.control", "--radius": "semantic.color.border.divider"}


def test_story_7_2_type_mismatch_is_token_bridge_invalid(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    doc = bridge_doc(SWAPPED, tokenSources=[PACKAGE_CSS])
    repo = bridged_project(enterprise, tmp_path, {PACKAGE_CSS: TOKENS, "src/a.tsx": PLAIN}, doc)
    env, code = _verify(repo)
    assert (env["status"], code, env["reasonCode"]) == ("ERROR", 2, "TOKEN_BRIDGE_INVALID")
    entries = [{k: e[k] for k in ("path", "token", "role", "roleType", "valueType")} for e in env["tokenBridgeErrors"]]
    assert entries == [
        {"path": "/mappings/--muted-foreground", "token": "--muted-foreground", "role": "semantic.radius.control",
         "roleType": "dimension", "valueType": "color"},
        {"path": "/mappings/--radius", "token": "--radius", "role": "semantic.color.border.divider",
         "roleType": "color", "valueType": "dimension"}]
    assert all(e["token"] in e["message"] and e["role"] in e["message"] for e in env["tokenBridgeErrors"])


def test_story_7_2_matching_types_and_package_source_run(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    doc = full_bridge_doc({"--radius": "semantic.radius.control"}, tokenSources=[PACKAGE_CSS])  # Story 7.3a: all roles
    repo = bridged_project(enterprise, tmp_path, {PACKAGE_CSS: TOKENS, "src/a.tsx": PLAIN}, doc)
    env, code = _verify(repo)
    assert (env["status"], code) == ("NO_NEW_ISSUES", 0) and env["bridgedTokenUsageCount"] == 0
    # `packages/ui/...` lies outside every App scope (SCOPE_EXCLUDED), yet its tokens were read and resolved.
    assert {"code": "TOKEN_BRIDGE_ACTIVE", "count": 1} in env["conformanceGaps"] and "tokenBridgeErrors" not in env


def test_story_7_2_pass_envelope_carries_a_zero_usage_count(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    env, code = _verify(bridged_project(enterprise, tmp_path, {"src/a.tsx": PLAIN}, bridge_doc(), tailwind=None))
    assert (env["status"], code) == ("PASS", 0) and env["bridgedTokenUsageCount"] == 0


def test_story_7_2_token_unresolved_is_a_check_code_making_the_run_partial() -> None:
    code = ReasonCode.TOKEN_UNRESOLVED
    assert (code.level, code.status, code.exit_code) == (Level.CHECK, Status.NOT_RUN, None)
    out = aggregate_run(files=[FileOutcome("src/a.css", checked=True)],
                        checks=(CheckOutcome("token-contrast", ran=False, reason_code=code.code),),
                        issue_count=0, gaps=(), selected_app_scopes=None, run_codes=[])
    assert (out.status.value, out.reason_code, out.exit_code(False), out.exit_code(True)) == (
        "PARTIAL", "TOKEN_UNRESOLVED", 0, 3)
