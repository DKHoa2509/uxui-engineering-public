"""E2E-03 regression, `init` half (Story 5.3; FR-24): on a Next.js app whose File UI are all `.tsx`, alpha.1 `init`
proposed `adapters: ["css-html"]`, a Source adapter that reads none of its files, and said nothing about it.

`baseline-cli` proof: only `tests.ledger` helpers and the alpha.1 command `init --project --agents --json` (dry run: no
file written); the proposed config is read back from the Envelope's `configDiff` (alpha.1 format). No `uxui_cli`
import. The `doctor` half of E2E-03 belongs to a later story.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from tests.ledger.cli import run_cli
from tests.ledger.constants import finding_marker

CSS_HTML = "css-html"
TSX_FILES = ("src/app/page.tsx", "src/app/layout.tsx", "src/components/Button.tsx")


def _next_tsx_app(root: Path) -> Path:
    root.mkdir(parents=True)
    manifest = {"name": "next-tsx", "dependencies": {"next": "^16.0.0", "react": "^19.2.3", "react-dom": "^19.2.3"}}
    (root / "package.json").write_text(json.dumps(manifest) + "\n", encoding="utf-8")
    (root / "next.config.js").write_text("module.exports = {}\n", encoding="utf-8")
    for rel in TSX_FILES:
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("export default function C() { return <main className='p-4' /> }\n", encoding="utf-8")
    return root


def _proposed_config(config_diff: str) -> dict[str, Any]:
    """The fresh config of a `configDiff` (`+` lines after the two file headers)."""
    lines = [ln[1:] for ln in config_diff.splitlines() if ln.startswith("+") and not ln.startswith("+++")]
    cfg: dict[str, Any] = json.loads("\n".join(lines))
    return cfg


def _scope_adapters(cfg: dict[str, Any], source_root: str) -> list[str]:
    """Source adapters the config enables for the App scope reading `source_root` (implicit scope: root keys)."""
    for scope in cfg.get("scopes") or []:
        if source_root in scope.get("sourceRoots", []):
            return list(scope.get("adapters", cfg.get("adapters", [])))
    return list(cfg.get("adapters", [])) if source_root in cfg.get("sourceRoots", []) else []


def test_e2e_03_init_never_seeds_a_source_adapter_that_reads_none_of_the_app_files(tmp_path: Path) -> None:
    repo = _next_tsx_app(tmp_path / "next-tsx")
    proc = run_cli("init", "--project", repo, "--agents", "claude", "--json")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    env = json.loads(proc.stdout)
    cfg = _proposed_config(env["configDiff"])
    marker = finding_marker("E2E-03")
    assert CSS_HTML not in _scope_adapters(cfg, "src"), f"{marker} css-html seeded for a .tsx-only App scope: {cfg}"
