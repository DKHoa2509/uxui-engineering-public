"""Story 6.9 (FR-25; audit CT-20): structural lengths are no raw-length Issue; the list
`checks.raw-length-value.structuralValues` (default `0`, `1px`, `-1px`, `100%`) may only shrink (direction `subset`)."""
from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

import pytest

from tests.config.helpers import alpha1_config
from tests.regression import build_fixtures
from uxui_cli.config import DEFAULT_STRUCTURAL_VALUES, check_config
from uxui_cli.kernel import InvalidError
from uxui_cli.main import main
from uxui_cli.verify import VERIFY_CHECKS, CheckContext, css_facts, structural_keys

ROOT = Path(__file__).resolve().parents[1]
SR_ONLY_CSS = (".sr-only { position:absolute; width:1px; height:1px; margin:-1px; padding:0; overflow:hidden;"
               " clip:rect(0 0 0 0); }\n.full { width:100%; }\n")
CONSUMER_CSS = ("consumers/enterprise/src/app.css", "consumers/marketing/src/app.css")
TOKEN_FOR_ONE_PIXEL = "var(--ds-semantic-border-control-width)"  # CT-20: a border token used for 1px


def _issues(css: str, values: tuple[str, ...] = DEFAULT_STRUCTURAL_VALUES) -> list[dict[str, Any]]:
    source = css_facts(css, "src/a.css")
    check = next(c for c in VERIFY_CHECKS if c.check_id == "css-design-values")
    ctx = CheckContext(Path(), Path("src/a.css"), known=frozenset(), structural=structural_keys(values))
    return check.run(source.of_kinds(check.fact_kinds), source.diagnostics, ctx)


def test_story_6_9_ac_ct20_sr_only_pattern_and_full_width_have_no_raw_length_issue() -> None:
    assert _issues(SR_ONLY_CSS) == []


def test_story_6_9_ac_ct20_other_lengths_keep_alpha1_behaviour() -> None:
    issues = _issues(".a { padding:13px; margin:2px; top:0px; width:50%; }\n")
    assert [i["value"] for i in issues] == ["13px", "2px"] and all(i["literal"] for i in issues)


def test_story_6_9_ac_values_dropped_from_the_list_become_issues() -> None:
    issues = _issues(SR_ONLY_CSS, ("0", "1px"))
    assert sorted((i["property"], i["literal"]) for i in issues) == [("margin", "-1px"), ("width", "100%")]


def test_story_6_9_ac_ct20_consumers_write_structural_1px_not_a_border_token() -> None:
    for rel in CONSUMER_CSS:
        sr_only = [line for line in (ROOT / rel).read_text(encoding="utf-8").splitlines() if "position" in line
                   and "absolute" in line and "clip-path" in line]
        assert sr_only and all(TOKEN_FOR_ONE_PIXEL not in line and "1px" in line for line in sr_only), rel


def _v2(values: list[str]) -> dict[str, Any]:
    cfg = {k: v for k, v in alpha1_config().items() if k != "rulebookVersion"}
    return cfg | {"schemaVersion": 2, "checks": {"raw-length-value": {"structuralValues": values}}}


@pytest.mark.parametrize("extra", ["13px", "#123456"])
def test_story_6_9_ac_adding_a_structural_value_is_config_invalid_naming_it(extra: str) -> None:
    with pytest.raises(InvalidError) as info:
        check_config(_v2(["0", "1px", extra]))
    assert info.value.reason_code == "CONFIG_INVALID" and extra in str(info.value)


def test_story_6_9_ac_subset_of_structural_values_loads() -> None:
    check_config(_v2(["0", "1px"]))


@pytest.fixture(scope="module")
def enterprise(tmp_path_factory: pytest.TempPathFactory) -> Path:
    _dist, fixtures = build_fixtures(ROOT, tmp_path_factory.mktemp("s69sv"))
    return fixtures / "enterprise"


def _run(capsys: pytest.CaptureFixture[str], enterprise: Path, dest: Path, checks: dict[str, Any]) -> tuple[int, Any]:
    repo = Path(shutil.copytree(enterprise, dest))
    cfg = json.loads((repo / "design.config.json").read_text(encoding="utf-8"))
    cfg = {k: v for k, v in cfg.items() if k != "rulebookVersion"} | {"schemaVersion": 2, "checks": checks}
    (repo / "design.config.json").write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
    app = repo / "src" / "app.css"
    app.write_text(app.read_text(encoding="utf-8") + SR_ONLY_CSS, encoding="utf-8")
    code = main(["verify", "--project", str(repo), "--json"])
    return code, json.loads(capsys.readouterr().out)


def test_story_6_9_ac_cli_subset_list_flags_dropped_values(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, env = _run(capsys, enterprise, tmp_path / "a", {})
    assert (code, env["status"], env["issues"]) == (0, "PASS", []), env
    code, env = _run(capsys, enterprise, tmp_path / "b", {"raw-length-value": {"structuralValues": ["0", "1px"]}})
    assert (code, env["status"]) == (1, "FAIL")
    assert {i["literal"] for i in env["issues"]} == {"-1px", "100%"}  # the fixture writes 100% elsewhere too
    assert any(i["literal"] == "-1px" and i["property"] == "margin" for i in env["issues"])


def test_story_6_9_ac_cli_extra_structural_value_is_config_invalid(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    checks = {"raw-length-value": {"structuralValues": [*DEFAULT_STRUCTURAL_VALUES, "13px"]}}
    code, env = _run(capsys, enterprise, tmp_path / "c", checks)
    assert (code, env["status"], env["reasonCode"]) == (2, "ERROR", "CONFIG_INVALID")
    assert "13px" in env["error"]
