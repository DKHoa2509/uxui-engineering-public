"""SA-14 regressions (Story 8.7; FR-32; AD-16): the Managed block is complete and each Host loads it once.

`baseline-cli` proof: only `tests.ledger` helpers and alpha.1 commands and flags (`init` with `--project`, `--agents`,
`--artifact`, `--sha256`, `--apply`, `--json`); the Release is a fake alpha.1-format ZIP. No `uxui_cli` import. On
a1e18fb: `init --agents gemini,antigravity` writes the block into `AGENTS.md` and `GEMINI.md`, both of which
Antigravity reads, and the block is six lines without the CLI order, the Skill table or the no-UI rule. Each marked
assertion fails there.
"""
from __future__ import annotations

from pathlib import Path

from tests.ledger.cli import run_cli
from tests.ledger.constants import finding_marker
from tests.ledger.fake_release import build_fake_consumer_zip

VERSION = "4.0.0-alpha.1"
START_MARKER = '<!-- uxui:managed:start id="uxui-core" -->'
END_MARKER = '<!-- uxui:managed:end id="uxui-core" -->'
# The headings and sentence of the Story 8.7 body, written out here (no `uxui_cli` import in a baseline-cli test).
SECTIONS = ("### Run the uxui CLI", "### Pick a Skill", "### No UI, no Framework", "### Token bridge")
NO_UI_WORDS = ("backend", "API", "SQL", "infrastructure")
CLI_ORDER_WORDS = ("UXUI_BIN", "on PATH", "~/.local/bin/uxui")


def _init(tmp_path: Path, agents: str) -> Path:
    project = tmp_path / "consumer"
    project.mkdir()
    zip_path, sha = build_fake_consumer_zip(tmp_path / "release", VERSION)
    proc = run_cli("init", "--project", project, "--agents", agents, "--artifact", zip_path, "--sha256", sha,
                   "--apply", "--json")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    return project


def _block(path: Path) -> str | None:
    if not path.is_file():
        return None
    text = path.read_text(encoding="utf-8")
    if START_MARKER not in text:
        return None
    return text[text.index(START_MARKER):text.index(END_MARKER) + len(END_MARKER)]


def test_sa14_init_for_gemini_antigravity_writes_the_block_once(tmp_path: Path) -> None:
    project = _init(tmp_path, "gemini,antigravity")
    assert _block(project / "GEMINI.md") is not None, "GEMINI.md must hold the Managed block"
    assert _block(project / "AGENTS.md") is None, \
        f"{finding_marker('SA-14')} Antigravity reads AGENTS.md and GEMINI.md, yet both got the Managed block"


def test_sa14_block_has_cli_order_skill_table_and_no_ui_rule(tmp_path: Path) -> None:
    project = _init(tmp_path, "codex")
    block = _block(project / "AGENTS.md")
    assert block is not None, "AGENTS.md must hold the Managed block"
    missing = [s for s in SECTIONS if s not in block]
    missing += [w for w in (*NO_UI_WORDS, *CLI_ORDER_WORDS) if w not in block]
    assert not missing, f"{finding_marker('SA-14')} the Managed block lacks {missing}:\n{block}"
