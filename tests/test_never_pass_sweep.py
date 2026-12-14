"""Story 7.5b AC 4 (FR-25, FR-51, FR-53; AD-9, AD-10): the other dirty variants of the clean `PASS` repo, each with
every value of `adapterOptions.tailwind.configPath`, of the App scope's `sourceRoots` and of `excludeGlobs`. A raw
color behind a decoy Tailwind config, an `sx` prop, a `.ts` file outside the source roots and a CSS color keyword
`FAIL` through `raw-literal-sweep` (Story 6.9b); an arbitrary class value `FAIL`s; a color built from an unknown
interpolation is `PARTIAL` / `CLASS_EXPRESSION_UNANALYZED`. A static Check of a Rule of Profile `saas-erp-crm` only fails with every
`profiles` value (AD-9).
"""
from __future__ import annotations

import itertools
from pathlib import Path
from typing import Any

import pytest

from tests.app_scope_repos import WEB, enterprise_fixture
from tests.never_pass_repos import dirty_case, read_doc, run_case, write_doc
from uxui_cli.verify import CSS_FACT_KINDS, VERIFY_CHECKS, CheckDecl

SWEEP = "raw-literal-sweep"
DECOY = "module.exports = { theme: { extend: { colors: { brand: 'var(--ds-semantic-color-text-primary)' } } } };\n"
REAL = "module.exports = {\n  theme: { extend: { colors: {\n    brand: '#ff0000',\n  } } },\n};\n"
BOX = "export const A = () => <Box sx={{{{ color: {} }}}} />;\n"
VARIANTS: dict[str, tuple[dict[str, str], str]] = {
    "tailwind-decoy": ({"src/theme.tsx": 'export const T = () => <div className="bg-brand" />;\n',
                        "tailwind.config.js": REAL, "tailwind.uxui.js": DECOY}, "FAIL"),
    # Read by the JSX Check while its file is in scope, by the sweep once excluded: always `FAIL`.
    "arbitrary-class": ({"src/page.tsx": 'export const P = () => <div className="bg-[#123456]" />;\n'}, "FAIL-ANY"),
    "sx": ({"src/card.tsx": BOX.format("'#ff0000'")}, "FAIL"),
    "ts-outside-roots": ({"lib/card-sx.ts": "export const cardSx = { color: '#ff0000' };\n"}, "FAIL"),
    "keyword": ({"src/card.tsx": BOX.format("'crimson'")}, "FAIL"),
    "interpolated": ({"src/card.tsx": "const BRAND = `#${hex}`;\n" + BOX.format("BRAND")}, "PARTIAL"),
}
CONFIG_PATHS = (None, "tailwind.config.js", "tailwind.uxui.js")
ERP_RULE, ERP_CHECK = "DSH-001", "test-erp-only"  # `rule-index.json`: DSH-001 profiles == ["saas-erp-crm"]
PROFILE_SETS = ([], ["saas-erp-crm"], ["landing-content"], ["saas-erp-crm", "ai-native"])


@pytest.fixture(scope="module")
def enterprise(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return enterprise_fixture(tmp_path_factory)


def _configs(files: dict[str, str], base: dict[str, Any]) -> list[tuple[str, dict[str, Any]]]:
    dirty = next(iter(files))
    out = []
    for path, roots, globs in itertools.product(CONFIG_PATHS, (["src"], ["src", "lib"]), ([], [dirty])):
        scopes = [{**s, "sourceRoots": roots, "adapters": ["css-html", "jsx"]} for s in base["scopes"]]
        options = {"tailwind": {"configPath": path}} if path else {}
        out.append((f"configPath={path} sourceRoots={roots} excludeGlobs={globs}",
                    {**base, "scopes": scopes, "excludeGlobs": globs, "adapterOptions": options}))
    return out


@pytest.mark.parametrize("variant", VARIANTS)
def test_story_7_5b_ac4_hidden_raw_values_are_never_pass(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], variant: str) -> None:
    files, status = VARIANTS[variant]
    case = dirty_case(enterprise, tmp_path / "r", files)
    base = read_doc(case.config)
    problems = []
    for name, cfg in _configs(files, base):
        write_doc(case.config, cfg)
        for argv in ((), ("--release",)):
            code, env = run_case(capsys, case, argv)
            sweep = [i for i in env["issues"] if i.get("checkId") == SWEEP]
            if status == "FAIL-ANY" and env["status"] != "FAIL":
                problems.append(f"{name} {argv}: {env['status']}")
            if status == "FAIL" and (env["status"], bool(sweep)) != ("FAIL", True):
                problems.append(f"{name} {argv}: {env['status']} sweep={len(sweep)}")
            if status == "PARTIAL" and (env["status"] != "PARTIAL"
                                        or "CLASS_EXPRESSION_UNANALYZED" not in env["reasonCodes"]):
                problems.append(f"{name} {argv}: {env['status']} {env['reasonCodes']}")
    assert problems == []


@pytest.fixture
def erp_check(monkeypatch: pytest.MonkeyPatch) -> None:
    def erp_run(facts: Any, _diagnostics: Any, ctx: Any) -> list[dict[str, Any]]:
        return [{"ruleId": ERP_RULE, "checkId": ERP_CHECK, "file": f.file, "line": f.line,
                 "message": "ERP-only test Rule", "snippet": f.snippet} for f in facts if "--erp-violation" in f.snippet]

    monkeypatch.setattr("uxui_cli.verify.checks.VERIFY_CHECKS",
                        (*VERIFY_CHECKS, CheckDecl(ERP_CHECK, (ERP_RULE,), CSS_FACT_KINDS, erp_run)))


@pytest.mark.usefixtures("erp_check")
def test_story_7_5b_ac4_check_of_another_profile_fails_with_every_profiles_value(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    case = dirty_case(enterprise, tmp_path / "r", {"src/erp.css": ".erp { --erp-violation: 1; }\n"})
    base = read_doc(case.config)
    for profiles in PROFILE_SETS:
        scopes = [{**s, "profiles": ["landing-content"]} if s["name"] == WEB else s for s in base["scopes"]]
        write_doc(case.config, {**base, "profiles": profiles, "scopes": scopes})
        code, env = run_case(capsys, case)
        assert (code, env["status"]) == (1, "FAIL"), (profiles, env["status"])
        assert [i["ruleId"] for i in env["issues"]] == [ERP_RULE], profiles
