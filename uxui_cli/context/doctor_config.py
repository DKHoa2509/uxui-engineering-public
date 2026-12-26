"""`doctor` findings about the config itself (Story 5.8; FR-24; AD-1, AD-5, AD-9; audit E2E-03).

- `ADAPTER_UNUSABLE`: a Source adapter an App scope in scope enables reads none of that App scope's File UI. The File
  UI come from the pure `config.select_ui_files` (Story 5.1) over the project's paths, and what an adapter reads from
  the Source adapter -> suffix table `config.SOURCE_ADAPTER_SUFFIXES`; `context` never imports `verify`. The finding
  names the App scope, the Source adapter and how many File UI of the App scope no enabled Source adapter checks.
- `HOST_NOT_AVAILABLE`: a Host of `agentIntegration.hosts` whose CLI command (`hosts.HOST_COMMANDS`) is not on PATH.
  A Host without a CLI (command None: Antigravity, Story 8.9) is never checked, so it gets no finding.

Both codes are `warning` Reason codes: they only add findings, so `doctor` says `ISSUES_FOUND` with its alpha.1 exit;
they never carry a verify status. An App scope declared `inScope: false` is never opened, so it gets no finding.
`load_doctor_config` reads the config `doctor` reports on: the project's `design.config.json`, or `--config` (absolute
as given, else relative to the project root), converted in memory; None when absent or invalid (`status` reports it).
Read-only: the config is the only file opened here, and (Story 7.1a) the Token bridge `token_bridge_digest` reads.
- `tokenBridgeDigest` (Story 7.1a; AD-14): the content digest of the Token bridge at `paths.tokenBridge` (next to an
  external config, as verify reads it), computed by `tokens.bridge_digest` as verify computes it, for the reviewer to
  copy into `approvedDigest`. With the project config a Token bridge outside the project is refused (`kernel.project_file`),
  never read; None when there is no config, no file, or the file is not a JSON object.
- `tokenRolesUnmapped` (Story 7.3a; FR-57): per App scope in scope using the Token bridge, the roles of the Runtime's
  contrast pairs its effective mapping leaves out (the document as written; verify validates it).
"""
from __future__ import annotations

import shutil
from pathlib import Path, PurePosixPath
from typing import Any, Iterable, Mapping, Sequence

from ..config import PROJECT_CONFIG_FILE, SOURCE_ADAPTER_SUFFIXES, config_hosts, config_path, convert_config, select_ui_files
from ..config import app_scopes  # Story 7.3a
from ..hosts import HOST_COMMANDS
from ..tokens import ContrastPair, bridge_digest, document_mapping, missing_roles
from ..kernel import InvalidError, load_json, project_file

ADAPTER_UNUSABLE = "ADAPTER_UNUSABLE"
HOST_NOT_AVAILABLE = "HOST_NOT_AVAILABLE"
# Severity of both findings: the config does not do what it says, like the alpha.1 P1 findings (Managed drift).
CONFIG_FINDING_SEVERITY = "P1"


def config_file(root: Path, config_arg: str = PROJECT_CONFIG_FILE) -> Path:
    raw = Path(config_arg)
    return raw if raw.is_absolute() else Path(root) / raw


def load_doctor_config(root: Path, config_arg: str = PROJECT_CONFIG_FILE) -> dict[str, Any] | None:
    path = config_file(root, config_arg)
    if not path.is_file():
        return None
    try:
        return convert_config(load_json(path))[0]
    except InvalidError:  # CONFIG_INVALID / INVALID_JSON: `status` reports the project config; no config finding
        return None


def _reads(adapter: str, files: Iterable[str]) -> int:
    suffixes = SOURCE_ADAPTER_SUFFIXES.get(adapter, ())
    return sum(1 for rel in files if PurePosixPath(rel).suffix.lower() in suffixes)


def adapter_findings(cfg: Mapping[str, Any], paths: Iterable[str], *, trusted_lock: bool,
                     templates: frozenset[str] = frozenset()) -> list[dict[str, Any]]:
    """One `ADAPTER_UNUSABLE` finding per (App scope in scope, Source adapter) reading none of its File UI
    (`templates`: `ProjectScan.templates`)."""
    out: list[dict[str, Any]] = []
    for sel in select_ui_files(paths, cfg, trusted_lock=trusted_lock, templates=templates).scopes:
        if not sel.scope.in_scope:
            continue
        unchecked = len(sel.unsupported)
        for adapter in sel.scope.adapters:
            if _reads(adapter, sel.files):
                continue
            out.append({"severity": CONFIG_FINDING_SEVERITY, "code": ADAPTER_UNUSABLE, "appScope": sel.scope.name,
                        "adapter": adapter, "uncheckedUiFileCount": unchecked,
                        "message": f"Source adapter '{adapter}' of App scope '{sel.scope.name}' reads none of its "
                                   f"{len(sel.files)} File UI; {unchecked} File UI of the App scope are not checked"})
    return out


def host_findings(cfg: Mapping[str, Any]) -> list[dict[str, Any]]:
    """One `HOST_NOT_AVAILABLE` finding per configured Host whose CLI command is not on PATH; none for a Host
    without a CLI."""
    out: list[dict[str, Any]] = []
    for host in config_hosts(cfg):
        command = HOST_COMMANDS.get(host, host)
        if command is None:
            continue
        if shutil.which(command) is None:
            out.append({"severity": CONFIG_FINDING_SEVERITY, "code": HOST_NOT_AVAILABLE, "host": host,
                        "message": f"Host '{host}' is configured in agentIntegration.hosts but `{command}` is not "
                                   f"on PATH"})
    return out


def _bridge_doc(root: Path, cfg: Mapping[str, Any] | None, config_arg: str) -> Any | None:
    """The Token bridge document at `paths.tokenBridge` as verify finds it; None: no config, no file or bad JSON."""
    if cfg is None:
        return None
    rel = Path(config_path(cfg, "tokenBridge"))
    source = config_file(root, config_arg).resolve()
    external = source != (Path(root) / PROJECT_CONFIG_FILE).resolve()  # as `verify.resolve_config_source`
    path = source.parent / rel if external else project_file(root, rel)  # an absolute `rel` replaces the base
    if not path.is_file():
        return None
    try:
        return load_json(path)
    except InvalidError:  # INVALID_JSON: verify reports it as TOKEN_BRIDGE_INVALID / INVALID_JSON; no digest here
        return None


def token_bridge_digest(root: Path, cfg: Mapping[str, Any] | None, config_arg: str = PROJECT_CONFIG_FILE) -> str | None:
    """`tokenBridgeDigest` (see the module text)."""
    doc = _bridge_doc(root, cfg, config_arg)
    return bridge_digest(doc) if isinstance(doc, dict) else None


def token_roles_unmapped(root: Path, cfg: Mapping[str, Any] | None, pairs: Sequence[ContrastPair],
                         config_arg: str = PROJECT_CONFIG_FILE) -> dict[str, list[str]]:
    """`tokenRolesUnmapped` (Story 7.3a): App scope in scope using the Token bridge -> the roles of the contrast
    pairs no token of its effective mapping maps (`TOKEN_ROLE_UNMAPPED` of verify); App scopes not using it absent."""
    doc = _bridge_doc(root, cfg, config_arg)
    if cfg is None or not isinstance(doc, dict):
        return {}
    mappings = {s.name: document_mapping(doc, s.name) for s in app_scopes(cfg) if s.in_scope}
    return {name: list(missing_roles(m, pairs)) for name, m in mappings.items() if m}
