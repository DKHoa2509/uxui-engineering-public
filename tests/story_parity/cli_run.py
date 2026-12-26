"""One `uxui` CLI run of a code root on a Consumer repo, normalized: `runId`, `timestamp` and absolute paths only."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from tests.ledger.cli import run_cli

CODE_TOKEN, RUN_TOKEN = "<CODE>", "<RUN>"  # absolute paths of the code root and of the run directory
VOLATILE_KEYS = frozenset({"runId", "timestamp"})  # differ between two runs of the same code
PLACEHOLDER = "<volatile>"


def normalize(value: Any, roots: dict[str, str]) -> Any:
    if isinstance(value, dict):
        return {k: (PLACEHOLDER if k in VOLATILE_KEYS else normalize(v, roots)) for k, v in value.items()}
    if isinstance(value, list):
        return [normalize(v, roots) for v in value]
    if isinstance(value, str):
        for path, token in roots.items():
            value = value.replace(path, token)
    return value


def path_tokens(code: Path, run_root: Path) -> dict[str, str]:
    paths = {str(code): CODE_TOKEN, str(code.resolve()): CODE_TOKEN, str(run_root): RUN_TOKEN, str(run_root.resolve()): RUN_TOKEN}
    return dict(sorted(paths.items(), key=lambda kv: len(kv[0]), reverse=True))  # longest first (macOS /private)


def _outside_cli(tmp: Path) -> str:
    """Story 8.6: an executable outside the project for `UXUI_BIN` (never started: doctor reads the file system)."""
    cli = tmp / "cli-install" / "uxui"
    cli.parent.mkdir(parents=True, exist_ok=True)
    cli.write_text("#!/bin/sh\n", encoding="utf-8")
    cli.chmod(0o755)
    return str(cli)


def run_normalized(code: Path, run_root: Path, project: Path, argv: tuple[str, ...]) -> tuple[int, Any]:
    proc = run_cli(*[a.replace("{p}", str(project)) for a in argv], cwd=run_root, code_root=code,
                   env={"PYTHONDONTWRITEBYTECODE": "1", "UXUI_BIN": _outside_cli(run_root.parent)})
    try:
        data: Any = json.loads(proc.stdout)
    except json.JSONDecodeError:
        data = {"unparsedStdout": proc.stdout, "stderr": proc.stderr}
    return proc.returncode, normalize(data, path_tokens(code, run_root))
