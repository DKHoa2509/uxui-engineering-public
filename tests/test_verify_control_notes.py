"""Feedback on alpha.11, points 40 and 46: the notes `largeControlSizes` (CMP-007) and `dangerTextOffStatus` (FND-002).
Neither is an Issue nor changes the status."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tests.test_verify_jsx_run import _project, _verify, enterprise  # noqa: F401  (module fixture)

LARGE = "var(--ds-semantic-size-control-large)"
SIZES = f""".page button {{ min-height: {LARGE}; }}
@media (pointer: coarse) {{ .page button {{ min-height: {LARGE}; }} }}
@media (max-width: 1024px) {{ .page button {{ min-height: {LARGE}; }} }}
.avatar {{ height: {LARGE}; }}
.page input {{ height: calc(3 * {LARGE}); }}
.btn-save {{ block-size: {LARGE}; }}
button::after {{ height: {LARGE}; }}
button {{ width: {LARGE}; }}
@layer components {{ select {{ height: {LARGE}; }} }}
"""
FG, BADGE_FG = "var(--ds-semantic-color-status-danger-fg)", "var(--ds-component-badge-danger-fg)"
BG = "var(--ds-semantic-color-status-danger-bg)"
DANGER = f""".err {{ color: {FG}; }}
.err-b {{ color: {FG}; background: var(--ds-semantic-color-bg-surface); }}
.err-c {{ color: {FG}; background: {BG}; }}
.alert {{ background: {BG}; }}
.alert.x {{ color: {FG}; }}
.warn {{ color: var(--ds-semantic-color-status-warning-fg); }}
.good {{ color: var(--ds-semantic-color-text-danger); }}
.image {{ color: {FG}; background-image: url("a.png"); }}
.badge-d {{ color: {BADGE_FG}; background: var(--ds-component-badge-danger-bg); }}
button.quiet {{ color: {BADGE_FG}; }}
"""
TSX = f"""export const A = () => (<>
  <p style={{{{ color: '{FG}' }}}}>a</p>
  <p style={{{{ color: '{FG}', background: '{BG}' }}}}>b</p>
  <div style={{{{ background: '{BG}' }}}}><p style={{{{ color: '{FG}' }}}}>c</p></div>
</>);
"""


def _notes(env: dict[str, Any], note: str) -> dict[str, list[int]]:
    return {i["file"]: i["lines"] for i in env["consistencySignals"][note] if i["file"] != "src/app.css"}


def _with_densities(repo: Path, densities: list[str]) -> Path:
    config = repo / "design.config.json"
    cfg = json.loads(config.read_text(encoding="utf-8"))
    cfg["modes"] = {"themes": ["light", "dark"], "brands": ["default"], "densities": densities}
    config.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
    page = repo / "src/index.html"  # its density has to be a declared one
    html = page.read_text(encoding="utf-8")
    assert 'data-density="comfortable"' in html
    page.write_text(html.replace('data-density="comfortable"', f'data-density="{densities[0]}"'), encoding="utf-8")
    return repo


@pytest.mark.parametrize(("densities", "found"), [
    (["compact"], {"src/x.css": [1, 6, 9]}), (["compact", "comfortable"], {}), (["comfortable"], {}),
], ids=["compact", "both", "comfortable"])
def test_large_controls_are_listed_in_a_compact_app(enterprise: Path, tmp_path: Path,  # noqa: F811
                                                    densities: list[str], found: dict[str, list[int]]) -> None:
    env, _ = _verify(_with_densities(_project(enterprise, tmp_path, {"src/x.css": SIZES}), densities))
    assert env["issues"] == [] and _notes(env, "largeControlSizes") == found


def test_danger_status_text_off_its_background_is_listed(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    env, _ = _verify(_project(enterprise, tmp_path, {"src/x.css": DANGER, "src/a.tsx": TSX}))
    assert env["issues"] == []
    assert _notes(env, "dangerTextOffStatus") == {"src/a.tsx": [2], "src/x.css": [1, 2, 10]}
