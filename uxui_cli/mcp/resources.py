"""`resources/list` and `resources/read` (alpha.1 URIs and text, Stories 4.1b, 4.4).

Story 4.4 (MV-17): every resource takes the project it is about from `?projectPath=` (the tool argument's name and
rules: relative to the server's `--project`, boundary checked by the server); without it the server's default
project. alpha.1 always read the default project, so in multi-repo mode `uxui://config` never showed another
repo. The Skill catalog comes from the `hosts` service of `uxui skills list`, the Runtime choice for the Rulebook
and Rule index from `context` (alpha.1 rule).
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlsplit

from ..context import rules_runtime
from ..frameworkdata import RULE_INDEX_FILE, TrustCatalog, framework_text
from ..hosts import SkillsListRequest, run_skills_list
from ..kernel import UxuiError, project_file, read_text

RULEBOOK_FILE = "RULEBOOK.md"
CONFIG_FILE = "design.config.json"
MIME_MARKDOWN, MIME_JSON = "text/markdown", "application/json"
URI_SCHEME = "uxui"
PROJECT_PATH_PARAM = "projectPath"  # same name as the tools' project argument

RESOURCES_SPEC: list[dict[str, Any]] = [
    {"uri": "uxui://rulebook", "name": "UXUI Rulebook", "mimeType": MIME_MARKDOWN},
    {"uri": "uxui://rule-index", "name": "Canonical Rule Index", "mimeType": MIME_JSON},
    {"uri": "uxui://skills", "name": "Portable Skills Catalog", "mimeType": MIME_JSON},
    {"uri": "uxui://config", "name": "Project design.config.json", "mimeType": MIME_JSON},
]
_KNOWN_URIS = frozenset(r["uri"] for r in RESOURCES_SPEC)


class InvalidResourceQuery(ValueError):
    """A known resource URI with a query other than one `projectPath` (answered with -32602 by the server)."""


@dataclass(frozen=True)
class ResourceUri:
    base: str  # one of `RESOURCES_SPEC` URIs, without query
    project_path: str | None  # `?projectPath=` value, None when left out


def parse_resource_uri(uri: str) -> ResourceUri:
    """Split `uxui://<name>?projectPath=<path>`; an unknown base URI is `UNKNOWN_RESOURCE` (alpha.1)."""
    parts = urlsplit(uri)
    base = f"{parts.scheme}://{parts.netloc}{parts.path}"
    if parts.scheme != URI_SCHEME or base not in _KNOWN_URIS or parts.fragment:
        raise UxuiError(f"Unknown resource URI: {uri}", reason_code="UNKNOWN_RESOURCE")
    if not parts.query:
        return ResourceUri(base, None)
    pairs = [item.partition("=") for item in parts.query.split("&")]
    unknown = sorted({unquote(k) for k, _, _ in pairs} - {PROJECT_PATH_PARAM})
    if unknown:
        raise InvalidResourceQuery(f"Unknown query parameter of resource URI {uri}: {', '.join(unknown)}")
    # RFC 6570 `{?projectPath}` percent-encodes the value; `+` is a plain character, not a space.
    values = [unquote(v) for _, _, v in pairs]
    if len(values) != 1 or not values[0]:
        raise InvalidResourceQuery(f"Resource URI {uri} needs exactly one non-empty {PROJECT_PATH_PARAM}")
    return ResourceUri(base, values[0])


def read_resource(uri: str, base: str, root: Path, trust_catalog: TrustCatalog | None = None) -> dict[str, Any]:
    """Contents item of resource `base` for project `root`; `uri` (as asked, query included) is echoed.

    Story 3.3 (AD-4): Rulebook, Rule index and Skills are the verified bytes of `frameworkdata.open_runtime`."""
    if base == "uxui://rulebook":
        rt = rules_runtime(root, trust_catalog)
        text = rt.read_text(RULEBOOK_FILE) if rt.has(RULEBOOK_FILE) else framework_text(RULEBOOK_FILE)
        return {"uri": uri, "mimeType": MIME_MARKDOWN, "text": text}
    if base == "uxui://rule-index":
        return {"uri": uri, "mimeType": MIME_JSON, "text": rules_runtime(root, trust_catalog).read_text(RULE_INDEX_FILE)}
    if base == "uxui://skills":
        skills = run_skills_list(SkillsListRequest(project=root), trust_catalog=trust_catalog)["skills"]
        return {"uri": uri, "mimeType": MIME_JSON, "text": json.dumps(skills, ensure_ascii=False, indent=2)}
    cfg_p = project_file(root, CONFIG_FILE)  # `uxui://config`: `parse_resource_uri` let only known URIs through
    txt = read_text(cfg_p) if cfg_p.is_file() else json.dumps({"initialized": False})
    return {"uri": uri, "mimeType": MIME_JSON, "text": txt}
