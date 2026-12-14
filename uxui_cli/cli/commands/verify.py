"""`verify`: typed `VerifyRequest` → `verify` service; Verify gói (`release`) is wired in here (AD-1)."""
from __future__ import annotations

import argparse

from ...context import request_from
from ...frameworkdata import source_checkout_root
from ...release import run_package_verify
from ...verify import VerifyRequest, run_verify_request
from ..output import SARIF_FORMAT, emit, emit_sarif
from .lifecycle import trust_catalog_of


def verify_cmd(args: argparse.Namespace, as_json: bool) -> int:
    res, code = run_verify_request(request_from(VerifyRequest, vars(args)),
                                   package_verify=lambda: run_package_verify(source_checkout_root()),
                                   trust_catalog=trust_catalog_of(args))
    if getattr(args, "format", None) == SARIF_FORMAT:
        emit_sarif(res, code)  # Story 3.7: same run, same exit code, SARIF document on stdout
    else:
        emit(res, as_json=as_json)
    return code
