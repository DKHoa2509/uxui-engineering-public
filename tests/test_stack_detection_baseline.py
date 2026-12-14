"""MV-11 regression (Story 5.2; FR-24): stack detection read the first 500 files of a sorted walk and only the root
`package.json`, so a build directory of 5,000 `.js` files capped the scan (`boundedScanCapped: true`) and a monorepo
showed no framework.

`baseline-cli` proof: only `tests.ledger` helpers, the fixture builder (standard library) and the alpha.1 command
`init --project --agents --json` (dry run: no file written). No `uxui_cli` import.
"""
from __future__ import annotations

import json
from pathlib import Path

from tests.fixtures.stack_monorepo import build_monorepo
from tests.ledger.cli import run_cli
from tests.ledger.constants import finding_marker

BUILD_DIR = "public/assets"  # build output that is not on the skip list
BUILD_FILES = 5000


def test_mv11_build_output_never_caps_detection_and_workspaces_are_read(tmp_path: Path) -> None:
    repo = build_monorepo(tmp_path / "mono")
    for i in range(BUILD_FILES):
        out = repo / BUILD_DIR / f"chunk{i:04d}.js"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text("x\n", encoding="utf-8")
    proc = run_cli("init", "--project", repo, "--agents", "claude", "--json")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    stack = json.loads(proc.stdout)["detectedStack"]
    marker = finding_marker("MV-11")
    assert stack.get("boundedScanCapped") is not True, f"{marker} the scan was capped: {stack}"
    assert {"react", "vite", "next"} <= set(stack["frameworks"]), f"{marker} workspace frameworks missing: {stack}"
