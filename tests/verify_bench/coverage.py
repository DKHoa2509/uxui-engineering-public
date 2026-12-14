"""The SM-2 File UI coverage ratio of a verify Envelope (Story 6.10b; FR-22, TR-21).

Numerator: File UI a Source adapter ran on (`checkedFiles`, partly checked ones included, minus `notRunFiles`).
Denominator: the File UI of the project as PRD §3 defines them, built by `config.select_ui_files` (the one definition
of the selection) from the project paths, never from the Envelope and never from a list the caller picks:
- Framework test/story glob files count only when product code imports them (`imports`, the static import graph);
- `vendor/rulebook/` counts only without a trusted Lock;
- File UI the config leaves out (`SCOPE_EXCLUDED`) and File UI no Source adapter reads (`UNSUPPORTED`) stay in it.
The sweep reading a file does not make it checked (`raw-literal-sweep` is no Source adapter).
Story 7.6 follow-up: the helper used to take the denominator from the caller and test the suffix only, so the 7.6
measurement counted test/story files nothing imports.
"""
from __future__ import annotations

import json
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from typing import Any

from uxui_cli.config import ImportGraph, convert_config, select_ui_files
from uxui_cli.frameworkdata import lock_file
from uxui_cli.verify import build_import_graph

SM2_MIN_COVERAGE = Fraction(95, 100)  # SM-2: at least 95% of the project's File UI checked by a Source adapter
CONFIG_FILE = "design.config.json"


@dataclass(frozen=True)
class Coverage:
    checked: int
    total: int
    partial: int  # of `checked`: files with `PARSE_ERROR_RECOVERED` / `CLASS_EXPRESSION_UNANALYZED`

    @property
    def meets_sm2(self) -> bool:
        return self.total > 0 and Fraction(self.checked, self.total) >= SM2_MIN_COVERAGE


def project_ui_files(paths: Iterable[str], cfg: Mapping[str, Any], *, trusted_lock: bool,
                     imports: ImportGraph | None = None) -> frozenset[str]:
    """Every File UI of the project (PRD §3): checked by some App scope, `UNSUPPORTED`, or left out by the config."""
    sel = select_ui_files(paths, cfg, trusted_lock=trusted_lock, imports=imports)
    return frozenset(sel.uncovered_files) | {p for s in sel.scopes for p in s.files}


def ui_coverage(env: Mapping[str, Any], paths: Iterable[str], cfg: Mapping[str, Any], *, trusted_lock: bool,
                imports: ImportGraph | None = None) -> Coverage:
    """SM-2 coverage of `env` over `project_ui_files(paths, cfg, ...)` (the caller never picks the denominator)."""
    ui = project_ui_files(paths, cfg, trusted_lock=trusted_lock, imports=imports)
    not_run = {e["file"] for e in env.get("notRunFiles") or []}
    checked = {f for f in env.get("checkedFiles") or [] if f in ui and f not in not_run}
    partial = {e["file"] for e in env.get("partialFiles") or []} & checked
    return Coverage(len(checked), len(ui), len(partial))


def repo_coverage(env: Mapping[str, Any], repo: Path) -> Coverage:
    """`ui_coverage` of a test project without git (every file but `.git/`), its config, Lock and import graph."""
    paths = sorted(p.relative_to(repo).as_posix() for p in repo.rglob("*") if p.is_file() and ".git" not in p.parts)
    cfg = convert_config(json.loads((repo / CONFIG_FILE).read_text(encoding="utf-8")))[0]
    graph = build_import_graph(paths, lambda rel: (repo / rel).read_text(encoding="utf-8"))
    assert graph.complete, "parser not loaded: the import graph is not known"
    return ui_coverage(env, paths, cfg, trusted_lock=lock_file(repo).is_file(), imports=graph.graph)
