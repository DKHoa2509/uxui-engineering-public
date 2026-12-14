"""`context` service functions: one typed request in, the Envelope's result part out (AD-23, Story 4.1a).

`cli` (and from Story 4.1b `mcp`) build the request from their arguments and call these; neither holds
status, doctor, context or Rule lookup logic.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from ..frameworkdata import RUNTIME_TRUST_FIELD, OpenedRuntime, TrustCatalog, open_runtime
from ..kernel import find_repo_root
from .agent_context import resolve_context
from .doctor import project_doctor
from .requests import ContextRequest, DoctorRequest, RulesRequest, StatusRequest
from .rule_page import paginate_rules
from .rule_query import query_rules
from .rule_summary import shape_rules
from .status import project_status

# `doctor` result value meaning no finding (alpha.1: exit PASS; anything else exits FAIL).
DOCTOR_HEALTHY = "HEALTHY"


def run_status(req: StatusRequest) -> dict[str, Any]:
    return project_status(req.project)


def run_doctor(req: DoctorRequest) -> dict[str, Any]:
    return project_doctor(req.project, req.config_rel)


def doctor_is_healthy(result: dict[str, Any]) -> bool:
    return result["status"] == DOCTOR_HEALTHY


def run_context(req: ContextRequest, *, trust_catalog: TrustCatalog | None = None) -> dict[str, Any]:
    """`trust_catalog` (Story 3.3, AD-4): wiring from the console entry point, not a request parameter.

    Story 9.4: Rule entries are summarized unless `req.full` (`rule_summary.shape_rules`), and so are the per App
    scope entries of `config` / `detectedStack` (`scope_trim.trim_app_scopes`)."""
    result = resolve_context(req.project, task=req.task, strict_pin=req.strict_pin, trust_catalog=trust_catalog,
                             app_scope=req.app_scope, full=req.full)
    return shape_rules(result, full=req.full)


def rules_runtime(root: Path, trust_catalog: TrustCatalog | None = None) -> OpenedRuntime:
    """The project's verified Runtime data (Story 3.3, AD-4: `frameworkdata.open_runtime`; None trusts no catalog)."""
    return open_runtime(root, trust_catalog or TrustCatalog(()))


def run_rules(req: RulesRequest, *, trust_catalog: TrustCatalog | None = None) -> dict[str, Any]:
    rt = rules_runtime(find_repo_root(req.project), trust_catalog)
    result = query_rules(runtime=rt, profile=req.profile, task=req.task, level=req.level, rule_id=req.rule_id)
    result[RUNTIME_TRUST_FIELD] = rt.trust  # Story 4.4: the trust of the Runtime these Rules came from
    return paginate_rules(result, cursor=req.cursor, page_size=req.page_size)  # Story 4.4: pages, never cut
