"""Regression tests for roadmap G-01..G-06:
- G-01/G-06: ARC-006 rule + informational consistencySignals (shellHideRules, multipleShellHeaders, repeatedPagePatterns)
- G-02/G-03: Visual Cross-Route Audit and Shared Layout Primitives First guidance in canonical skills
- G-04(a): Static ternary / logical / array-join className expressions without false PARTIAL
- G-04(b): TypeScript 5.0 `export type *` without false PARSE_ERROR_RECOVERED
- G-04(e): unusedExceptions (full scope) and missingTicketExceptions (EXC-002)
- G-05: Per-scope `scopes[].modes` and dark-mode `:root { color-scheme: light }` signal
"""
from __future__ import annotations

import json
import shutil
from datetime import date, timedelta
from pathlib import Path
from typing import Any

from tests.test_verify_jsx_run import _verify, enterprise  # noqa: F401
from uxui_cli.kernel import Status
from uxui_cli.verify import css_facts, jsx_facts

ROOT = Path(__file__).resolve().parents[1]


def _setup_repo(enterprise: Path, tmp_path: Path, files: dict[str, str], *,  # noqa: F811
                cfg_patch: dict[str, Any] | None = None,
                exceptions: list[dict[str, Any]] | None = None) -> Path:
    repo = Path(shutil.copytree(enterprise, tmp_path / "repo"))
    cfg_path = repo / "design.config.json"
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    cfg["schemaVersion"] = 2
    cfg["adapters"] = ["css-html", "jsx"]
    if cfg_patch:
        cfg.update(cfg_patch)
    cfg_path.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    for rel, content in files.items():
        dest = repo / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(content, encoding="utf-8")
    if exceptions is not None:
        (repo / "governance/exceptions.json").write_text(json.dumps(exceptions, indent=2), encoding="utf-8")
    return repo


# --- G-01 / G-02 / G-03 / G-06 ------------------------------------------------------------------------------


def test_g02_g03_skills_include_visual_cross_route_and_shared_primitives_gates() -> None:
    audit = (ROOT / "skills/uxui-audit/SKILL.md").read_text(encoding="utf-8")
    review = (ROOT / "skills/uxui-review/SKILL.md").read_text(encoding="utf-8")
    design = (ROOT / "skills/uxui-design/SKILL.md").read_text(encoding="utf-8")
    build = (ROOT / "skills/uxui-build/SKILL.md").read_text(encoding="utf-8")
    assert "ARC-006" in audit and "Visual Cross-Route Consistency: NOT_RUN" in audit
    assert "Visual Cross-Route Consistency: NOT_RUN" in review and "consistencySignals" in review
    assert "Shared Layout Primitives First" in design and "PageHero" in design
    assert "Shared Layout Primitives First" in build and "ARC-006" in build


def test_g01_consistency_signals_detect_shell_hide_multiple_headers_and_repeated_patterns(
    enterprise: Path, tmp_path: Path  # noqa: F811
) -> None:
    files = {
        "src/home.css": "body:has(.sage-demo) > .site-header { display: none; }\n.home-intro { color: var(--ds-semantic-color-text-primary); }\n",
        "src/features.css": ".features-intro { color: var(--ds-semantic-color-text-primary); }\n",
        "src/pricing.css": ".pricing-intro { color: var(--ds-semantic-color-text-primary); }\n",
        "src/SiteHeader.tsx": "export const SiteHeader = () => <header><nav>Main</nav></header>;\n",
        "src/HomeHeader.tsx": "export const HomeHeader = () => <header><nav>Alt</nav></header>;\n",
    }
    repo = _setup_repo(enterprise, tmp_path, files)
    env, code = _verify(repo)
    assert code == 0 and env["status"] == Status.PASS.value  # purely informational: never fabricates FAIL
    sig = env["consistencySignals"]
    assert len(sig["shellHideRules"]) == 1 and sig["shellHideRules"][0]["file"] == "src/home.css"
    assert len(sig["multipleShellHeaders"]) == 1
    assert {"src/SiteHeader.tsx", "src/HomeHeader.tsx"} <= set(sig["multipleShellHeaders"][0]["files"])
    assert any(p["suffix"] == "-intro" and len(p["files"]) == 3 for p in sig["repeatedPagePatterns"])


# --- G-04(a): static ternary / logical / array-join className expressions -----------------------------------


def test_g04a_static_ternary_logical_and_array_join_classname_pass_without_false_partial(
    enterprise: Path, tmp_path: Path  # noqa: F811
) -> None:
    tsx = (
        "export const Row = ({ ok, active }: { ok: boolean; active: boolean }) => (\n"
        "  <div>\n"
        "    <span className={ok ? 'chip ok' : 'chip warn'}>s</span>\n"
        "    <span className={active ? 'active' : undefined}>a</span>\n"
        "    <span className={active && 'selected'}>b</span>\n"
        "    <span className={['base', active && 'is-on'].filter(Boolean).join(' ')}>c</span>\n"
        "  </div>\n"
        ");\n"
    )
    repo = _setup_repo(enterprise, tmp_path, {"src/Row.tsx": tsx})
    env, code = _verify(repo)
    assert code == 0 and env["status"] == Status.PASS.value
    assert env["unanalyzedClassExpressions"] == 0 and env["partialFiles"] == []


def test_g04a_static_ternary_still_catches_raw_tailwind_arbitrary_value_and_dynamic_stays_partial(
    enterprise: Path, tmp_path: Path  # noqa: F811
) -> None:
    bad_tsx = "export const Bad = ({ ok }: { ok: boolean }) => <div className={ok ? 'bg-[#123456]' : 'chip'}>x</div>;\n"
    repo_bad = _setup_repo(enterprise, tmp_path / "bad", {"src/Bad.tsx": bad_tsx})
    env_bad, code_bad = _verify(repo_bad)
    assert code_bad == 1 and any(i["ruleId"] == "FND-001" for i in env_bad["issues"])

    dyn_tsx = "export const Dyn = ({ live }: { live: string }) => <div className={`live-status ${live}`}>x</div>;\n"
    repo_dyn = _setup_repo(enterprise, tmp_path / "dyn", {"src/Dyn.tsx": dyn_tsx})
    env_dyn, _ = _verify(repo_dyn)
    assert env_dyn["status"] == Status.PARTIAL.value and env_dyn["unanalyzedClassExpressions"] == 1


# --- G-04(b): TypeScript 5.0 `export type *` ----------------------------------------------------------------


def test_g04b_typescript_export_type_star_does_not_trigger_parse_error_recovered(
    enterprise: Path, tmp_path: Path  # noqa: F811
) -> None:
    ts = "export type * from './types.ts';\nexport type * as Types from './types.ts';\n"
    facts = jsx_facts(ts, "src/api/index.ts")
    assert facts.diagnostics == ()
    repo = _setup_repo(enterprise, tmp_path, {"src/api/index.ts": ts})
    env, code = _verify(repo)
    assert code == 0 and env["status"] == Status.PASS.value and "PARSE_ERROR_RECOVERED" not in env["reasonCodes"]


def test_g04b_real_typescript_syntax_error_still_triggers_parse_error_recovered() -> None:
    broken = "export type * from './types.ts';\nexport const = ;\n"
    facts = jsx_facts(broken, "src/api/broken.ts")
    assert any(d.kind == "recovered-parse-error" for d in facts.diagnostics)


# --- G-04(e): unusedExceptions and missingTicketExceptions --------------------------------------------------


def test_g04e_reports_unused_and_missing_ticket_exceptions(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    exp = (date.today() + timedelta(days=30)).isoformat()
    exceptions = [
        {
            "id": "EX-UNUSED-NO-TICKET",
            "ruleId": "FND-001",
            "reason": "Legacy length exception",
            "owner": "alice",
            "reviewer": "bob",
            "expires": exp,
            "mitigation": "Replace with token",
            "file": "src/app.css",
            "property": "width",
            "value": "777px",
        }
    ]
    repo = _setup_repo(enterprise, tmp_path, {}, exceptions=exceptions)
    env, code = _verify(repo)
    assert code == 0 and env["status"] == Status.NO_NEW_ISSUES.value
    assert env["unusedExceptions"] == ["EX-UNUSED-NO-TICKET"]
    assert env["missingTicketExceptions"] == ["EX-UNUSED-NO-TICKET"]


# --- G-05: Per-scope `scopes[].modes` and dark-mode color-scheme override signal ----------------------------


def test_g05_per_scope_modes_and_dark_color_scheme_override_signal(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    cfg_patch = {
        "sourceRoots": ["apps/site/src", "apps/inbox/src"],
        "scopes": [
            {
                "name": "site",
                "sourceRoots": ["apps/site/src"],
                "adapters": ["css-html"],
                "modes": {"themes": ["light", "dark"], "densities": ["comfortable"], "brands": ["emerald"], "preset": "clarity"},
            },
            {
                "name": "inbox",
                "sourceRoots": ["apps/inbox/src"],
                "adapters": ["css-html"],
                "modes": {"themes": ["light"], "densities": ["compact"], "brands": ["default"]},
            },
        ],
    }
    files = {
        "apps/site/src/site.css": ":root { color-scheme: light; }\n.a { color: var(--ds-semantic-color-text-primary); }\n",
        "apps/inbox/src/inbox.css": ":root { color-scheme: light; }\n.b { color: var(--ds-semantic-color-text-primary); }\n",
    }
    repo = _setup_repo(enterprise, tmp_path, files, cfg_patch=cfg_patch)
    shutil.rmtree(repo / "src")
    env, code = _verify(repo)
    assert code == 0 and env["status"] == Status.PASS.value
    # Only `site` declares `dark`, so only `site` gets flagged for `:root { color-scheme: light }`!
    overrides = env["consistencySignals"]["darkColorSchemeOverrides"]
    assert len(overrides) == 1 and overrides[0]["appScope"] == "site" and overrides[0]["file"] == "apps/site/src/site.css"
    assert css_facts(":root { color-scheme: light; }\n", "apps/site/src/site.css").diagnostics == ()
