"""Regression tests for verifier contrast hardening, reduced-transparency glass tokens, and visual presets (`clarity`)."""
from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

import pytest

from tests.test_verify_jsx_run import _verify, enterprise  # noqa: F401
from uxui_cli.kernel import InvalidError, Status
from uxui_cli.tokens import (
    RUNTIME_CSS,
    build_preset_css,
    export_files,
    framework_colors,
    preset_catalog,
    preset_names,
    token_set_from_dir,
    verify_presets,
)
from uxui_cli.verify import DECLARATION_CONTRAST_CHECK_ID, css_issues

ROOT = Path(__file__).resolve().parents[1]
TOKEN_DIR = ROOT / "tokens"


def _of(env: dict[str, Any], check_id: str) -> list[dict[str, Any]]:
    return [i for i in env["issues"] if i["checkId"] == check_id]


def _copy_enterprise(enterprise: Path, tmp_path: Path, css: str, *, modes: dict[str, Any] | None = None) -> Path:  # noqa: F811
    repo = Path(shutil.copytree(enterprise, tmp_path / "repo"))
    (repo / "src/app.css").write_text(css, encoding="utf-8")
    if modes is not None:
        cfg_path = repo / "design.config.json"
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        cfg["modes"] = modes
        cfg_path.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    return repo


# --- Part 1: Verifier contrast & CSS hardening --------------------------------------------------------------


def test_component_color_same_fg_bg_is_caught_by_declaration_contrast(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    css = ".btn { color: var(--ds-component-button-primary-bg); background-color: var(--ds-component-button-primary-bg); }\n"
    repo = _copy_enterprise(enterprise, tmp_path, css)
    env, code = _verify(repo)
    issues = _of(env, DECLARATION_CONTRAST_CHECK_ID)
    assert len(issues) == 1 and issues[0]["ratio"] == 1.0 and code == 1


def test_background_shorthand_same_fg_bg_is_caught_by_declaration_contrast(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    css = ".card { color: var(--ds-semantic-color-text-primary); background: var(--ds-semantic-color-text-primary); }\n"
    repo = _copy_enterprise(enterprise, tmp_path, css)
    env, code = _verify(repo)
    issues = _of(env, DECLARATION_CONTRAST_CHECK_ID)
    assert len(issues) == 1 and issues[0]["ratio"] == 1.0 and code == 1


def test_framework_colors_resolves_non_default_brand_and_component_aliases() -> None:
    default_cols = framework_colors(TOKEN_DIR, brands=["default"])
    emerald_cols = framework_colors(TOKEN_DIR, brands=["emerald"])
    multi_cols = framework_colors(TOKEN_DIR, brands=["default", "emerald"])
    assert "--ds-component-button-primary-bg" in default_cols["light"]
    assert default_cols["light"]["--ds-component-button-primary-bg"][0] == "semantic.color.action.primary.bg"
    assert default_cols["light"]["--ds-semantic-color-action-primary-bg"][1] != (
        emerald_cols["light"]["--ds-semantic-color-action-primary-bg"][1]
    )
    assert {"default/light", "default/dark", "emerald/light", "emerald/dark"} == set(multi_cols)


def test_color_mix_srgb_transparent_is_composited_and_complex_mix_is_partial(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    css_low = (
        ".fade { color: color-mix(in srgb, var(--ds-semantic-color-text-primary) 30%, transparent); "
        "background-color: var(--ds-semantic-color-bg-page); }\n"
    )
    repo_low = _copy_enterprise(enterprise, tmp_path / "low", css_low)
    env_low, code_low = _verify(repo_low)
    issues_low = _of(env_low, DECLARATION_CONTRAST_CHECK_ID)
    assert len(issues_low) == 1 and issues_low[0]["ratio"] < 4.5 and code_low == 1

    css_complex = (
        ".mix { color: var(--ds-semantic-color-text-primary); "
        "background-color: color-mix(in oklch, var(--ds-semantic-color-bg-surface) 60%, var(--ds-semantic-color-bg-page)); }\n"
    )
    repo_complex = _copy_enterprise(enterprise, tmp_path / "complex", css_complex)
    env_complex, _ = _verify(repo_complex)
    assert env_complex["status"] == Status.PARTIAL.value
    assert env_complex["classContrastNotEvaluated"] == 1
    assert "TOKEN_UNRESOLVED" in env_complex["reasonCodes"]


def test_backdrop_filter_raw_blur_is_fnd001_while_blur_token_passes() -> None:
    known = {"--ds-semantic-blur-glass", "--ds-semantic-color-surface-glass"}
    bad = css_issues(".nav { backdrop-filter: blur(20px); }\n", known, "src/app.css")
    assert any(i["ruleId"] == "FND-001" and i["property"] == "backdrop-filter" for i in bad)
    good = css_issues(
        ".nav { background: var(--ds-semantic-color-surface-glass); backdrop-filter: blur(var(--ds-semantic-blur-glass)); }\n",
        known,
        "src/app.css",
    )
    assert good == []


def test_runtime_css_includes_reduced_transparency_and_forced_colors_glass_fallback() -> None:
    assert "prefers-reduced-transparency: reduce" in RUNTIME_CSS
    assert "[data-ds-glass]" in RUNTIME_CSS
    assert "backdrop-filter: none !important" in RUNTIME_CSS
    assert (TOKEN_DIR / "runtime.css").read_text(encoding="utf-8") == RUNTIME_CSS


def _media_block(condition: str) -> str:
    return RUNTIME_CSS.split(f"@media ({condition}) {{", 1)[1].split("\n}\n", 1)[0]


def test_reduced_motion_stops_delays_iterations_and_the_dialog_backdrop() -> None:
    block = _media_block("prefers-reduced-motion: reduce")
    selector, declarations = block.split("{", 1)
    assert {s.strip() for s in selector.split(",")} == {"*", "*::before", "*::after", "*::backdrop"}
    for declaration in ("animation-duration: 0ms", "animation-delay: 0ms", "animation-iteration-count: 1",
                        "transition-duration: 0ms", "transition-delay: 0ms"):
        assert f"{declaration} !important;" in declarations


def test_forced_colors_control_border_wins_over_app_classes() -> None:
    control = next(x for x in _media_block("forced-colors: active").splitlines() if x.strip().startswith("button,"))
    assert "border-style: solid !important;" in control
    assert "border-width: var(--ds-semantic-border-control-width) !important;" in control


def test_forced_colors_leave_native_marks_and_show_what_is_selected() -> None:
    lines = [x.strip() for x in _media_block("forced-colors: active").splitlines()]
    control = next(x for x in lines if x.startswith("button,"))
    # `:where()` keeps the weight of a plain `input`: the border color stays the app's to change.
    assert 'input:where(:not([type="checkbox"], [type="radio"], [type="range"], [type="file"], [type="color"]))' in control
    [rest, focused] = [x for x in lines if x.startswith(":where([aria-pressed")]
    for state in ('[aria-pressed="true"]', '[aria-selected="true"]', '[aria-checked="true"]', "[aria-current]"):
        assert state in rest and state in focused
    assert "outline: 3px solid Highlight !important; outline-offset: -3px !important;" in rest
    assert ":where(:focus-visible)" in focused and "outline: 6px double Highlight !important;" in focused


# --- Part 2: Build-time visual presets (`clarity`) ----------------------------------------------------------


def test_clarity_preset_catalog_contrast_and_generated_css() -> None:
    assert "default" in preset_names(TOKEN_DIR)
    assert "clarity" in preset_names(TOKEN_DIR)
    cat = preset_catalog(TOKEN_DIR)
    assert cat["clarity"]["name"] == "clarity"
    summary = verify_presets(TOKEN_DIR)
    assert summary["clarity"]["modes"] == 12
    assert summary["clarity"]["contrastChecks"] == 1920
    assert summary["clarity"]["lowestContrast"] >= 3.0
    preset_css_path = TOKEN_DIR / "presets/clarity/preset.css"
    assert preset_css_path.read_text(encoding="utf-8") == build_preset_css(TOKEN_DIR, "clarity")


def test_clarity_preset_consumer_achieves_pass_and_unknown_preset_is_config_invalid(
    enterprise: Path, tmp_path: Path  # noqa: F811
) -> None:
    css = (
        "body { color: var(--ds-semantic-color-text-primary); background: var(--ds-semantic-color-bg-page); }\n"
        ".cta { color: var(--ds-component-button-primary-fg); background: var(--ds-component-button-primary-bg); "
        "border-radius: var(--ds-semantic-radius-control); }\n"
        ".glass-bar { background: var(--ds-semantic-color-surface-glass); "
        "border: var(--ds-semantic-border-control-width) solid var(--ds-semantic-color-surface-glass-border); "
        "backdrop-filter: blur(var(--ds-semantic-blur-glass)); }\n"
    )
    modes_ok = {"preset": "clarity", "brands": ["default"], "themes": ["light", "dark"], "densities": ["comfortable", "compact"]}
    repo_ok = _copy_enterprise(enterprise, tmp_path / "ok", css, modes=modes_ok)
    env_ok, code_ok = _verify(repo_ok)
    assert env_ok["status"] == Status.PASS.value and code_ok == 0 and env_ok["conformanceGaps"] == []

    modes_bad = {**modes_ok, "preset": "nonexistent-preset"}
    repo_bad = _copy_enterprise(enterprise, tmp_path / "bad", css, modes=modes_bad)
    env_bad, code_bad = _verify(repo_bad)
    assert env_bad["status"] == Status.ERROR.value and code_bad == 2 and env_bad["reasonCode"] == "CONFIG_INVALID"


def test_tokens_export_ts_reflects_clarity_preset_values() -> None:
    default_ts = next(iter(export_files(token_set_from_dir(TOKEN_DIR), "ts", "src/design").values()))
    clarity_ts = next(iter(export_files(token_set_from_dir(TOKEN_DIR, preset="clarity"), "ts", "src/design").values()))
    assert "#0066cc" in clarity_ts
    assert "#0066cc" not in default_ts


def test_preset_validation_rejects_unknown_token_override(tmp_path: Path) -> None:
    td = Path(shutil.copytree(TOKEN_DIR, tmp_path / "tokens"))
    bad_dir = td / "presets/broken"
    bad_dir.mkdir(parents=True)
    (bad_dir / "manifest.json").write_text(json.dumps({
        "name": "broken",
        "description": "Invalid test preset",
        "provenance": "Test",
        "files": ["semantic.json"],
    }), encoding="utf-8")
    (bad_dir / "semantic.json").write_text(json.dumps({
        "semantic": {"radius": {"does-not-exist": {"$description": "x", "$type": "dimension", "$value": "{primitive.radius.8}"}}}
    }), encoding="utf-8")
    with pytest.raises(InvalidError, match="Invalid preset semantic override"):
        verify_presets(td)
