"""context barrel: `status`, `doctor`, agent context and Rule lookup services (AD-1, AD-23; Story 4.1a).

Import only from here: `from uxui_cli.context import ...`. Each `run_*` service takes one typed request
(defaults live on the request type) and returns the result part of the Envelope; `cli` and `mcp` call the
same function. `project_status`, `project_doctor`, `resolve_context`, `query_rules` and `detect_stack` are
the alpha.1 functions the services wrap.
"""
from __future__ import annotations

from .agent_context import resolve_context
from .doctor import project_doctor
from .requests import RULE_LEVELS, RULES_PAGE_SIZE, ContextRequest, DoctorRequest, RulesRequest, StatusRequest, request_from
from .rule_page import NEXT_CURSOR
from .rule_query import TASK_HINT_NO_MATCH, query_rules
from .service import doctor_is_healthy, rules_runtime, run_context, run_doctor, run_rules, run_status
from .stack import detect_stack
from .config_seed import seed_config  # Story 5.3: the stack-derived config `cli` passes to `init_project`
from .status import project_status
from .update_check import check_update

__all__ = [
    "NEXT_CURSOR",
    "RULES_PAGE_SIZE",
    "RULE_LEVELS",
    "ContextRequest",
    "DoctorRequest",
    "RulesRequest",
    "StatusRequest",
    "TASK_HINT_NO_MATCH",
    "check_update",
    "detect_stack",
    "seed_config",
    "doctor_is_healthy",
    "project_doctor",
    "project_status",
    "query_rules",
    "request_from",
    "resolve_context",
    "rules_runtime",
    "run_context",
    "run_doctor",
    "run_rules",
    "run_status",
]
