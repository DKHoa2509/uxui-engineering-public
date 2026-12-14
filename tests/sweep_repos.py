"""Fixtures of the Story 6.9b run tests (`tests/test_verify_raw_literal_sweep_*.py`): the staged Reference consumer
`enterprise` (`src/app.css`, `src/app.js`, `src/index.html`, clean) with an R2 config reading `src` with the CSS/HTML
and JSX/TSX adapters, optionally a git root with an approved config and a Lock (`--release`)."""
from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

from tests.app_scope_repos import read_config, release_repo, write_config
from uxui_cli.config import convert_config
from uxui_cli.kernel import verify_envelope_errors
from uxui_cli.verify import run_verify

SWEEP = "raw-literal-sweep"
RAW_RULE = "FND-001"


def sweep_repo(enterprise: Path, dest: Path, files: dict[str, str] | None = None, *, release: bool = False,
               **cfg: Any) -> Path:
    if release:
        repo = release_repo(enterprise, dest)
    else:
        repo = Path(shutil.copytree(enterprise, dest))
    base = convert_config(read_config(repo))[0]
    write_config(repo, {**base, "adapters": ["css-html", "jsx"], "profiles": [], **cfg})
    write(repo, files or {})
    return repo


def write(repo: Path, files: dict[str, str]) -> None:
    for rel, text in files.items():
        path = repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")


def verify(repo: Path, **kw: Any) -> tuple[dict[str, Any], int]:
    env, code = run_verify(repo, **kw)
    assert verify_envelope_errors(env) == [], env
    assert env["exitCode"] == code
    return env, code


def sweep_issues(env: dict[str, Any]) -> list[dict[str, Any]]:
    return [i for i in env["issues"] if i.get("checkId") == SWEEP]


def gap_codes(env: dict[str, Any]) -> list[str]:
    return [g["code"] for g in env["conformanceGaps"]]


def config(repo: Path) -> dict[str, Any]:
    return read_config(repo)


def set_config(repo: Path, **cfg: Any) -> None:
    write_config(repo, {**read_config(repo), **cfg})


def dumps(value: Any) -> str:
    return json.dumps(value, indent=2)
