"""Typed request of `uxui verify` and MCP `uxui_verify` (Story 4.1b, AD-23; moved here from `verifier.py`).

`cli` and `mcp` build a `VerifyRequest` and call `run_verify_request`; neither declares its own defaults.
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, ClassVar

from ..frameworkdata import TrustCatalog
from ..kernel import TRANSPORT_CLI_ONLY_FLAGS, find_repo_root, request_arg
from .config_source import redaction_paths
from .envelope_pages import FIRST_PAGE, VERIFY_PARTS, check_page
from .redact import redact_envelope, redact_error
from .release_blockers import add_release_blockers
from .run import PackageVerify, run_verify

# Values `--scope` / `scope` accept; release verification needs `full` (`--scope staged --release` is
# `INVALID_SCOPE`, Story 3.4a). Story 3.5 resolves `changed` and `staged` through git (`verify.scope`).
VERIFY_SCOPES: tuple[str, ...] = ("changed", "full", "staged")


@dataclass(frozen=True)
class VerifyRequest:
    """Every default of a verify parameter (alpha.1 CLI defaults); `cli` and `mcp` declare none."""

    CLI_ONLY_FLAGS: ClassVar[Mapping[str, str]] = TRANSPORT_CLI_ONLY_FLAGS
    # Story 4.3: names declared here; alpha.1 CLI flags `--project`, `--package`, `--config`, MCP `projectPath`.
    project: Path = field(default=Path("."), metadata=request_arg(mcp_name="projectPath"))
    scope: str = field(default="full", metadata=request_arg(choices=VERIFY_SCOPES))
    release: bool = False
    package_mode: bool = field(default=False, metadata=request_arg(cli_flag="--package"))
    config_rel: str = field(default="design.config.json", metadata=request_arg(
        cli_flag="--config", cli_only="MCP reads only the project's default config file"))
    base: str | None = None  # Story 3.5: `--base` of a `changed`/`staged` Scope (default: upstream fork point or HEAD)
    # Story 3.6 (MV-20): `--redact-paths` / `redactPaths`: every path of the Envelope relative to the project root.
    redact_paths: bool = False
    # Story 5.4 (AD-9, AD-23): `--app-scope` / `appScope`: run the Checks of that App scope only; None runs every App
    # scope in scope. Refused with `--release` (`INVALID_SCOPE`), unknown (`UNKNOWN_APP_SCOPE`) or `inScope: false`
    # (`APP_SCOPE_OUT_OF_SCOPE`).
    app_scope: str | None = None
    # alpha.13: what of the Envelope to return (`envelope_pages`), and which page of a list. None: the whole Envelope on the
    # CLI (scripts read it), the summary over MCP (an agent reads it). The run is the same; the front end takes the part.
    part: str | None = field(default=None, metadata=request_arg(choices=VERIFY_PARTS))
    page: int = FIRST_PAGE


def run_verify_request(req: VerifyRequest, *, package_verify: PackageVerify | None = None,
                       trust_catalog: TrustCatalog | None = None) -> tuple[dict[str, Any], int]:
    """(Envelope, exit code) of one verify run. `package_verify` and `trust_catalog` (Story 3.3, AD-4: from the console
    entry point) are wiring from `cli`, not request parameters."""
    check_page(req.page)
    try:
        envelope, code = run_verify(req.project, scope=req.scope, release=req.release, package_mode=req.package_mode,
                                    config_rel=req.config_rel, package_verify=package_verify, base=req.base,
                                    trust_catalog=trust_catalog, app_scope=req.app_scope)
    except Exception as e:
        if req.redact_paths:
            root = find_repo_root(req.project)
            redact_error(e, root, redaction_paths(root, req.config_rel))
        raise
    add_release_blockers(envelope)  # alpha.13: what to change when `--release` refuses
    if req.redact_paths:
        root = find_repo_root(req.project)  # Story 5.7: also the files an external config names
        envelope = redact_envelope(envelope, root, redaction_paths(root, req.config_rel))
    return envelope, code
