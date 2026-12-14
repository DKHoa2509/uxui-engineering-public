"""The Baseline content of `uxui baseline` (Stories 7.4, 7.5a; FR-52; AD-6, AD-10, AD-12, AD-13).

`cli` calls `project_baseline` and hands the result to the `lifecycle` planner, which alone writes. The Issues come
from one `uxui verify --scope full` run of this engine (raw Issues -> live exceptions, AD-10) that does not read the
Baseline (`baseline_filter=False`): every current Issue, recorded or not. An Issue an exception accepted is not in it,
and the run-level Issues (`EXCEPTION_EXPIRED`, the strict-tier Issue) have no file, so they never enter the Baseline
(`baseline.recordable`). A run that did not check the project (a `run` Reason code with status `ERROR`, `BLOCKED` or
`NOT_RUN`) records nothing: the command stops with that code. Story 7.5a: `BaselineUpdate.render` takes the Baseline
bytes on disk (validated like verify reads them: `BASELINE_INVALID`) and shrinks it, or rewrites it with `rewrite`.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..config import PROJECT_CONFIG_FILE, app_scopes, convert_config
from ..frameworkdata import TrustCatalog
from ..kernel import Level, UxuiError, find_repo_root, load_json, reason, safe_inside
from .baseline import RenderedBaseline, ScopeOf, render_baseline, scope_of_file
from .baseline_read import baseline_of_bytes
from .project_files import has_trusted_lock
from .run import run_verify

# Statuses of a run that did not check the project; with a `run` Reason code the Baseline command stops on it.
_NOT_CHECKED_STATUSES = ("ERROR", "BLOCKED", "NOT_RUN")
EXISTING_LABEL = "the Baseline on disk"


def _refusal(envelope: dict[str, object]) -> UxuiError | None:
    code = envelope.get("reasonCode")
    if envelope.get("status") not in _NOT_CHECKED_STATUSES or not isinstance(code, str):
        return None
    if reason(code).level is not Level.RUN:
        return None
    return UxuiError(str(envelope.get("error") or f"Verify did not check the project ({code})"), reason_code=code)


@dataclass(frozen=True)
class BaselineUpdate:
    """The current Issues of the project, ready to become a Baseline once the bytes on disk are known."""

    issues: Sequence[Mapping[str, Any]]
    occurrence_limit: int
    app_scopes: Sequence[str]
    scope_of: ScopeOf

    def render(self, existing: bytes | None, *, rewrite: bool = False) -> RenderedBaseline:
        """The new Baseline. `existing`: the Baseline bytes on disk (None: no file); read only to shrink."""
        old = baseline_of_bytes(existing, EXISTING_LABEL) if existing is not None and not rewrite else None
        return render_baseline(self.issues, occurrence_limit=self.occurrence_limit, app_scopes=self.app_scopes,
                               scope_of=self.scope_of, existing=old, rewrite=rewrite)


def project_baseline(project_root: Path, *, trust_catalog: TrustCatalog | None = None) -> BaselineUpdate:
    """The project's current Issues (a full verify run with the project config, not filtered by any Baseline)."""
    envelope, _ = run_verify(project_root, scope="full", trust_catalog=trust_catalog, baseline_filter=False)
    refused = _refusal(envelope)
    if refused is not None:
        raise refused
    root = find_repo_root(project_root)
    cfg = convert_config(load_json(safe_inside(root, PROJECT_CONFIG_FILE)))[0]
    issues = list(envelope.get("issues") or [])
    limit = len(issues) + len(envelope.get("acceptedRisks") or []) + 1
    return BaselineUpdate(issues=issues, occurrence_limit=limit,
                          app_scopes=[s.name for s in app_scopes(cfg) if s.in_scope], scope_of=scope_of_file(cfg, trusted_lock=has_trusted_lock(root)))
