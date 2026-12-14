"""Merge of Epic 7 (Stories 7.1a-7.3b) into feat/r2 (Stories 5.5, 6.9, 6.9b, 6.10a): the contrast Checks run through
the merged pipeline.

- `class-contrast` / `declaration-contrast` give the same Issues with one worker process and several (6.10a): their
  token colors (`ScopePalette`) reach the workers as plain data.
- `checks.<id>.enabled: false` (5.5) skips them: no Issue of theirs, gap `CHECKS_DISABLED`, never `PASS`.
- An exception register entry naming `A11Y-001` (6.9: the mandatory floor holds every `A11Y-*`) stops the run with
  `EXCEPTION_INVALID`: a contrast Issue is never accepted.
- A root Tailwind config (a file no App scope reads, swept by 6.9b) using a repo token the bridge maps in every App
  scope using it is token use; one the bridge does not map is a raw colour.
Module name starts with `test_verify`: `exec_guard` applies.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tests.app_scope_repos import read_config, write_config
from tests.exception_fixtures import live_expires
from tests.test_verify_jsx_run import _verify, enterprise  # noqa: F401  (module fixture)
from tests.token_bridge_fixtures import TAILWIND_CONFIG, bridged_project, full_bridge_doc
from tests.test_verify_use_contrast import SHADCN_TAILWIND
from uxui_cli.config import config_path
from uxui_cli.verify import CLASS_CONTRAST_CHECK_ID, DECLARATION_CONTRAST_CHECK_ID

POOL_THRESHOLD = "uxui_cli.verify.workers.pool.MIN_FILES_PER_WORKER"
WORKERS = 4
VOLATILE = ("runId", "timestamp")
LOW_TSX = 'export const A = () => <p className="text-foreground/50 bg-background">x</p>;\n'
LOW_CSS = ".note { color: hsl(var(--muted-foreground) / 0.5); background-color: hsl(var(--muted)); }\n"
CONTRAST_CHECKS = (CLASS_CONTRAST_CHECK_ID, DECLARATION_CONTRAST_CHECK_ID)
UNMAPPED_TAILWIND = TAILWIND_CONFIG.replace("--chart-1", "--brand-unmapped")  # a token no App scope maps


def _repo(enterprise: Path, tmp_path: Path, n: int = 1) -> Path:  # noqa: F811
    files = {"tailwind.config.js": SHADCN_TAILWIND, **{f"src/a{i}.tsx": LOW_TSX for i in range(n)},
             **{f"src/n{i}.css": LOW_CSS for i in range(n)}}
    return bridged_project(enterprise, tmp_path, files, full_bridge_doc())


def _contrast(env: dict[str, Any]) -> list[tuple[str, str, int]]:
    return sorted((i["checkId"], i["file"], i["line"]) for i in env["issues"] if i["checkId"] in CONTRAST_CHECKS)


def _set(repo: Path, **cfg: Any) -> None:
    write_config(repo, {**read_config(repo), **cfg})


def test_merge_contrast_checks_same_issues_with_one_and_several_workers(
        enterprise: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    monkeypatch.setattr(POOL_THRESHOLD, 1)
    repo = _repo(enterprise, tmp_path, n=WORKERS)
    _set(repo, verify={"workers": 1})
    one, _ = _verify(repo)
    _set(repo, verify={"workers": WORKERS})
    many, _ = _verify(repo)
    assert {c for c, _, _ in _contrast(one)} == set(CONTRAST_CHECKS)
    assert _contrast(one) == _contrast(many)
    assert {k: v for k, v in one.items() if k not in VOLATILE} == {k: v for k, v in many.items() if k not in VOLATILE}


@pytest.mark.parametrize("check_id", CONTRAST_CHECKS)
def test_merge_disabled_contrast_check_is_skipped_and_never_pass(
        enterprise: Path, tmp_path: Path, check_id: str) -> None:  # noqa: F811
    repo = _repo(enterprise, tmp_path)
    _set(repo, checks={check_id: {"enabled": False, "reason": "Reviewed by hand", "replacedBy": "manual-audit"}})
    env, _ = _verify(repo)
    assert check_id not in {c for c, _, _ in _contrast(env)} and check_id not in env["checksRun"]
    assert check_id in env["checksDisabled"] or any(check_id in str(d) for d in env["checksDisabled"])
    assert "CHECKS_DISABLED" in [g["code"] for g in env["conformanceGaps"]] and env["status"] != "PASS"


@pytest.mark.parametrize("check_id", CONTRAST_CHECKS)
def test_merge_exception_for_a_contrast_issue_is_refused(
        enterprise: Path, tmp_path: Path, check_id: str) -> None:  # noqa: F811
    repo = _repo(enterprise, tmp_path)
    entry = {"id": "EX-CONTRAST", "ruleId": "A11Y-001", "checkId": check_id, "glob": "src/**", "value": "x",
             "ticket": "UX-1", "reason": "Brand", "owner": "A", "reviewer": "B", "expires": live_expires(),
             "mitigation": "None"}
    (repo / config_path(read_config(repo), "exceptions")).write_text(json.dumps([entry]) + "\n", encoding="utf-8")
    env, code = _verify(repo)
    assert (env["status"], code, env["reasonCode"]) == ("ERROR", 2, "EXCEPTION_INVALID"), env


def test_merge_shared_tailwind_config_tokens_follow_the_bridge(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    mapped = bridged_project(enterprise, tmp_path / "mapped", {"src/a.tsx": LOW_TSX}, full_bridge_doc(),
                             tailwind=SHADCN_TAILWIND)
    env, _ = _verify(mapped)
    assert [i for i in env["issues"] if i["file"] == "tailwind.config.js"] == []
    unmapped = bridged_project(enterprise, tmp_path / "unmapped", {"src/a.tsx": LOW_TSX}, full_bridge_doc(),
                               tailwind=UNMAPPED_TAILWIND)
    env, _ = _verify(unmapped)
    raw = [i for i in env["issues"] if i["file"] == "tailwind.config.js"]
    assert [(i["checkId"], i["line"]) for i in raw] == [("raw-literal-sweep", 4)] and env["status"] == "FAIL"
