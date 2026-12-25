"""Feedback on alpha.11, point 51 (CMP-002, ARC-004): `consistencySignals.repeatedComponentBuilds`, and the signals as lines
on stderr for a person who runs `uxui verify` without `--json`."""
from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

import pytest

from tests.test_verify_jsx_run import _verify, enterprise  # noqa: F401  (module fixture)
from uxui_cli.cli import main
from uxui_cli.verify import review_lines

NOTE = "repeatedComponentBuilds"
MODES = {"themes": ["light", "dark"], "densities": ["comfortable"], "brands": ["default"]}


def _build(selector: str, family: str = "badge-danger") -> str:
    return (f"{selector} {{ background: var(--ds-component-{family}-bg); "
            f"border: 1px solid var(--ds-component-{family}-border); }}\n")


def _two_apps(enterprise: Path, tmp_path: Path, a: str, b: str) -> Path:  # noqa: F811
    """Two App scopes, one CSS file each."""
    repo = Path(shutil.copytree(enterprise, tmp_path / "repo"))
    shutil.rmtree(repo / "src")
    config = repo / "design.config.json"
    cfg = json.loads(config.read_text(encoding="utf-8"))
    scopes = [{"name": n, "sourceRoots": [f"apps/{n}/src"], "adapters": ["css-html"], "modes": MODES}
              for n in ("admin", "inbox")]
    cfg.update(schemaVersion=2, adapters=["css-html"], sourceRoots=["apps/admin/src", "apps/inbox/src"], scopes=scopes)
    config.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
    for rel, text in (("apps/admin/src/a.css", a), ("apps/inbox/src/b.css", b)):
        (repo / rel).parent.mkdir(parents=True)
        (repo / rel).write_text(text, encoding="utf-8", newline="\n")
    return repo


def _builds(repo: Path) -> list[dict[str, Any]]:
    env, code = _verify(repo)
    assert (env["status"], code, env["issues"]) == ("PASS", 0, []), env["reasonCodes"]
    return env["consistencySignals"][NOTE]


def test_a_component_built_in_two_apps_is_named(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    a = _build(".chip") + _build(".chip.small")
    assert _builds(_two_apps(enterprise, tmp_path, a, _build(".tag"))) == [{
        "component": "badge", "fileCount": 2, "files": [
            {"appScope": "admin", "file": "apps/admin/src/a.css", "lines": [1, 2], "selectors": [".chip", ".chip.small"]},
            {"appScope": "inbox", "file": "apps/inbox/src/b.css", "lines": [1], "selectors": [".tag"]}]}]


@pytest.mark.parametrize("other", [
    ".tag { color: var(--ds-semantic-color-text-primary); }\n",  # one file only
    ".tag { border: 1px solid var(--ds-component-badge-danger-border); }\n",  # one token of the family
    _build(".tag:hover") + _build(".tag:disabled"),  # a state of a badge built elsewhere
    ".tag { background: var(--ds-component-badge-danger-bg); }\n"
    ".tab { border: 1px solid var(--ds-component-badge-danger-border); }\n",  # two rules
], ids=["one-file", "one-kind", "states", "two-rules"])
def test_other_uses_of_a_family_are_not_a_build(enterprise: Path, tmp_path: Path, other: str) -> None:  # noqa: F811
    assert _builds(_two_apps(enterprise, tmp_path, _build(".chip"), other)) == []


def test_the_focus_family_is_no_component(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    ring = ".{} {{ background: var(--ds-component-focus-ring); border-color: var(--ds-component-focus-ring); }}\n"
    env, _ = _verify(_two_apps(enterprise, tmp_path, ring.format("a"), ring.format("b")))
    assert env["consistencySignals"][NOTE] == []


def test_review_lines_name_each_signal_that_is_not_empty() -> None:
    signals = {"hoverOutsideMedia": [], "handDrawnIcons": [{"file": "a\x1b.tsx", "count": 3, "lines": [1, 2, 3]}],
               "multipleShellHeaders": [{"appScope": "web", "files": ["a.tsx", "b.tsx"]}],
               NOTE: [{"component": "badge", "fileCount": 3, "files": []}, {"component": "card", "fileCount": 2, "files": []}]}
    assert review_lines({"consistencySignals": signals}) == [
        "Review: handDrawnIcons: 3 places in 1 file, first a?.tsx",
        "Review: multipleShellHeaders: 1 place in 2 files, first a.tsx",
        "Review: repeatedComponentBuilds: badge built in 3 CSS files, card built in 2 CSS files "
        "(build it once and import it)"]
    assert review_lines({"status": "ERROR"}) == [] and review_lines({"consistencySignals": None}) == []


def test_the_lines_go_to_stderr_only_without_json_and_format(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:  # noqa: F811
    repo = _two_apps(enterprise, tmp_path, _build(".chip"), _build(".tag"))
    line = "Review: repeatedComponentBuilds: badge built in 2 CSS files"
    for flags, shown in (((), True), (("--json",), False), (("--format", "json"), False), (("--format", "sarif"), False)):
        assert main(["verify", "--project", str(repo), *flags]) == 0
        out, err = capsys.readouterr()
        assert isinstance(json.loads(out), dict) and "Review:" not in out  # stdout: the one document, as before
        assert (line in err) is shown and ("Review:" in err) is shown, flags
