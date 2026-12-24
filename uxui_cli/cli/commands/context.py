"""`status`, `doctor`, `context`, `rules`, `skills list`: typed request → `context` / `hosts` service (AD-23)."""
from __future__ import annotations

import argparse

from ...context import (ContextRequest, DoctorRequest, RulesRequest, StatusRequest, doctor_is_healthy, request_from,
                        run_context, run_doctor, run_rules, run_status)
from ...hosts import SkillsListRequest, run_skills_list
from ...kernel import Status, exit_code
from ..output import emit, emit_context
from .lifecycle import trust_catalog_of


def status_cmd(args: argparse.Namespace, as_json: bool) -> int:
    emit(run_status(request_from(StatusRequest, vars(args))), as_json=as_json)
    return exit_code(Status.PASS)


def doctor_cmd(args: argparse.Namespace, as_json: bool) -> int:
    res = run_doctor(request_from(DoctorRequest, vars(args)))
    emit(res, as_json=as_json)
    return exit_code(Status.PASS if doctor_is_healthy(res) else Status.FAIL)


def context_cmd(args: argparse.Namespace, as_json: bool) -> int:
    emit_context(run_context(request_from(ContextRequest, vars(args)), trust_catalog=trust_catalog_of(args)),
                 as_json=as_json)
    return exit_code(Status.PASS)


def rules_cmd(args: argparse.Namespace, as_json: bool) -> int:
    emit(run_rules(request_from(RulesRequest, vars(args)), trust_catalog=trust_catalog_of(args)), as_json=as_json)
    return exit_code(Status.PASS)


def skills_list_cmd(args: argparse.Namespace, as_json: bool) -> int:
    emit(run_skills_list(request_from(SkillsListRequest, vars(args)), trust_catalog=trust_catalog_of(args)), as_json=as_json)
    return exit_code(Status.PASS)
