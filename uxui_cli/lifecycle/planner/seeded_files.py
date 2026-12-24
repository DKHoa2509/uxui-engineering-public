"""Where `init` drafts the user files it seeds (FR-55; AD-7, AD-8, AD-9; Story 5.6, audit TR-19). Pure.

A `paths` key (or `paths.root`) moves a seeded file. The Framework zone stays fixed in code (AD-7: its `seeded`
files are the default paths, `zone.SEEDED_ALLOWLIST`), so a seeded file is drafted in one of two ways:
- at its Framework default path: inside the Transaction, as before (Story 2.7);
- at a path the repo declared: never inside the Transaction. The plan lists it in `WritePlan.seeded_drafts`; the
  committer creates it after the commit, under the project lock, only while nothing is at that path
  (`lifecycle/seeded_drafts.py`, exclusive create). No Journal lists it, so recovery and `repair` never delete or
  overwrite a file at a repo-declared path: a forged Journal naming one is `UNTRUSTED_JOURNAL` (outside the zone).
A declared path that is not a normal project-relative path, or that lies inside the Framework zone (the Runtime
directory, `.uxui/`, a Host Skill directory, an instruction file), is neither drafted nor recorded.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping

from ...config import config_path
from ...kernel import dump_json
from ..zone import SEEDED_ALLOWLIST, framework_zone, is_normal_rel
from .snapshot import Snapshot

PROJECT_CONTEXT_REL = ".uxui/project-context.md"
# `paths` keys of the user files `init` creates when absent (alpha.1 `_ensure_supporting_customer_files`); Story 5.1:
# read through `config.config_path` (`paths.<key>`, its alpha.1 `*Ref` name, or `<paths.root>/<default name>`).
SUPPORT_PATH_KEYS = ("performanceBudget", "supportMatrix", "exceptions")
# Story 7.1a (AD-8, AD-22): `paths` keys of the seeded files whose content the caller passes (`lifecycle` does not
# import the domain that owns their format: the Token bridge comes from `tokens.seed_token_bridge` through `cli`).
SEED_DOCUMENT_KEYS = ("tokenBridge",)


@dataclass(frozen=True)
class SeededPlan:
    in_transaction: dict[str, bytes] = field(default_factory=dict)  # default paths, written by the Transaction
    drafts: dict[str, bytes] = field(default_factory=dict)  # repo-declared paths, created after the commit
    recorded: frozenset[str] = frozenset()  # support paths recorded as `seeded` in the Ownership manifest
    existing: frozenset[str] = frozenset()  # seeded targets already on disk: never written (`skip-seeded`)


def declared_draftable(rel: str) -> bool:
    """A repo-declared seeded path `init` may draft: normal, relative and outside the Framework zone."""
    return is_normal_rel(rel) and not framework_zone().contains(rel)


def support_paths(cfg: Mapping[str, Any]) -> list[str]:
    return [config_path(cfg, k) for k in (*SUPPORT_PATH_KEYS, *SEED_DOCUMENT_KEYS)]


def _drafts(cfg: Mapping[str, Any]) -> dict[str, Any]:
    return {
        config_path(cfg, "performanceBudget"): {
            "owner": cfg["owner"],
            "scope": cfg["accessibility"]["scope"],
            "metrics": [
                {"metric": "LCP", "maximum": 2500, "unit": "ms", "method": "field-p75-or-lab"},
                {"metric": "CLS", "maximum": 0.1, "unit": "score", "method": "field-p75-or-lab"},
            ],
        },
        config_path(cfg, "supportMatrix"): {
            "owner": cfg["owner"],
            "targets": [
                {"browser": "Chromium", "os": "macOS/Linux/Windows", "status": "baseline"},
                {"browser": "WebKit (Safari)", "os": "iOS/macOS", "status": "planned"},  # phones: RSP-003, A11Y-003
            ],
        },
        config_path(cfg, "exceptions"): [],
    }


def plan_seeded(snap: Snapshot, cfg: Mapping[str, Any], documents: Mapping[str, Any] | None = None) -> SeededPlan:
    """Minimal draft user files, ONLY where nothing exists yet (never overwrite); `.uxui/project-context.md` too.
    `documents`: `SEED_DOCUMENT_KEYS` key -> the document the caller drafts there (Story 7.1a)."""
    in_tx: dict[str, bytes] = {}
    drafts: dict[str, bytes] = {}
    recorded: set[str] = set()
    existing: set[str] = set()
    passed = {config_path(cfg, k): doc for k, doc in (documents or {}).items() if k in SEED_DOCUMENT_KEYS}
    for rel, obj in {**_drafts(cfg), **passed}.items():
        default = rel in SEEDED_ALLOWLIST
        if not default and not declared_draftable(rel):
            continue
        recorded.add(rel)
        if snap.file(rel).exists:
            existing.add(rel)
        else:
            (in_tx if default else drafts)[rel] = dump_json(obj).encode("utf-8")
    if snap.file(PROJECT_CONTEXT_REL).exists:
        existing.add(PROJECT_CONTEXT_REL)
    else:
        in_tx[PROJECT_CONTEXT_REL] = (
            f"# Project UX/UI Context — {cfg['product']}\n\n"
            "Customer-owned notes (preserved across updates and uninstall).\n"
        ).encode("utf-8")
    return SeededPlan(in_tx, drafts, frozenset(recorded), frozenset(existing))
