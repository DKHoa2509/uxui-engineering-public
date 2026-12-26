"""`verify`: typed `VerifyRequest` → `verify` service; Verify gói (`release`) is wired in here (AD-1)."""
from __future__ import annotations

import argparse

from ...context import request_from
from ...frameworkdata import source_checkout_root
from ...kernel import InvalidError
from ...release import run_package_verify
from ...verify import FULL_PART, SUMMARY_PART, VerifyRequest, envelope_part, run_verify_request
from ..output import SARIF_FORMAT, SUMMARY_FORMAT, emit, emit_review, emit_sarif
from .lifecycle import trust_catalog_of


def verify_cmd(args: argparse.Namespace, as_json: bool) -> int:
    req = request_from(VerifyRequest, vars(args))
    output_format = getattr(args, "format", None)
    if output_format == SARIF_FORMAT and req.part is not None:
        raise InvalidError("--part has no SARIF form; use --format json")
    res, code = run_verify_request(req,
                                   package_verify=lambda: run_package_verify(source_checkout_root()),
                                   trust_catalog=trust_catalog_of(args))
    part = req.part or (SUMMARY_PART if output_format == SUMMARY_FORMAT else FULL_PART)
    if output_format == SARIF_FORMAT:
        emit_sarif(res, code)  # Story 3.7: same run, same exit code, SARIF document on stdout
    else:
        emit(envelope_part(res, part, req.page), as_json=as_json)
        if not as_json and part == FULL_PART:
            emit_review(res)  # a person at a terminal: the signals are lost in the JSON
    return code
