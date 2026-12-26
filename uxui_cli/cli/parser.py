"""Argument parser of the `uxui` CLI (moved verbatim from `uxui_cli/main.py`).

Service parameters carry no CLI default: an option left out keeps the request type's default (AD-23).
"""
from __future__ import annotations

import argparse
from pathlib import Path
from typing import NoReturn

from ..context import RULE_LEVELS
from ..frameworkdata import TOKEN_EXPORT_FORMATS
from ..kernel import VERSION
from ..mcp import MAX_LINE_BYTES
from ..verify import VERIFY_PARTS, VERIFY_SCOPES
from .output import OUTPUT_FORMATS

VERBOSE_HELP = "Write a detailed diagnostic (traceback) of an internal error to stderr; stdout is unchanged"

# Service parameters carry no CLI default: an option left out keeps the request type's default (AD-23).
_UNSET = argparse.SUPPRESS
# Story 2.10b (AD-4): explicit opt-in of `init`, `install`, `update` for a Runtime the Trust catalog does not list.
ALLOW_UNTRUSTED_HELP = "Install a Runtime that is not in the Trust catalog and is not this CLI's own payload; the Lock records it"
# Story 2.12 (AD-9): the flags only seed a fresh design.config.json; once it exists they are CONFIG_IS_SOURCE.
AGENTS_HELP = ("Comma-separated host adapters for a new design.config.json (default claude,codex,gemini); "
               "once the config exists, edit agentIntegration.hosts instead")
CHANNEL_HELP = ("Channel for a new design.config.json (default preview); once the config exists, edit "
                "agentIntegration.channel instead")

# Story 5.4 (AD-9): `--app-scope` of `verify` and `context`.
APP_SCOPE_VERIFY_HELP = ("Run the Checks of this App scope only (File UI the repo excludes anywhere are still counted; "
                         "not with --release)")
APP_SCOPE_CONTEXT_HELP = "Rules for this App scope: its detected Profiles, its declared profiles and Profile `all`"


class UsageExit(SystemExit):
    """argparse's exit for a usage error (usage text already on stderr), with the message for the JSON Envelope."""

    def __init__(self, code: int | str | None, message: str) -> None:
        super().__init__(code)
        self.message = message


class UxuiArgumentParser(argparse.ArgumentParser):
    """Sub-command parsers get this class too (argparse makes them with the class of their parent)."""

    def error(self, message: str) -> NoReturn:
        try:
            super().error(message)
        except SystemExit as e:
            raise UsageExit(e.code, message) from None


def build_parser() -> argparse.ArgumentParser:
    ap = UxuiArgumentParser(prog="uxui", description=f"UXUI Engineering Framework CLI v{VERSION}")
    ap.add_argument("--version", action="version", version=f"uxui {VERSION}")
    # Story 3.4a: common flag; a detailed diagnostic (traceback) of an internal error goes to stderr.
    ap.add_argument("--verbose", action="store_true", help=VERBOSE_HELP)
    sub = ap.add_subparsers(dest="command", required=True)

    # init
    p_init = sub.add_parser("init", help="Detect project stack and preview/apply initialization")
    p_init.add_argument("--project", type=Path, default=Path("."))
    p_init.add_argument("--agents", default=None, help=AGENTS_HELP)
    p_init.add_argument("--profile", default=None)
    p_init.add_argument("--tier", choices=("lite", "standard", "strict"), default="standard")
    p_init.add_argument("--owner", default=None)
    p_init.add_argument("--product", default=None)
    p_init.add_argument("--version", dest="target_version", default=None)  # Story 2.10a: None = the CLI payload
    p_init.add_argument("--channel", choices=("stable", "preview", "dev"), default=None, help=CHANNEL_HELP)
    p_init.add_argument("--artifact", type=Path, default=None)
    p_init.add_argument("--sha256", default=None)
    p_init.add_argument("--enable-mcp", action="store_true")
    p_init.add_argument("--allow-untrusted-runtime", action="store_true", help=ALLOW_UNTRUSTED_HELP)
    p_init.add_argument("--apply", action="store_true", help="Apply writes (default is dry-run)")
    p_init.add_argument("--dry-run", action="store_true", help="Preview only (zero writes)")
    p_init.add_argument("--json", action="store_true")

    # install (offline trusted artifact)
    p_inst = sub.add_parser("install", help="Install from offline verified artifact + SHA-256")
    p_inst.add_argument("--project", type=Path, default=Path("."))
    p_inst.add_argument("--version", dest="target_version", required=True)
    p_inst.add_argument("--artifact", type=Path, required=True)
    p_inst.add_argument("--sha256", required=True)
    p_inst.add_argument("--agents", default=None, help=AGENTS_HELP)
    p_inst.add_argument("--profile", default=None)
    p_inst.add_argument("--tier", choices=("lite", "standard", "strict"), default="standard")
    p_inst.add_argument("--allow-untrusted-runtime", action="store_true", help=ALLOW_UNTRUSTED_HELP)
    p_inst.add_argument("--apply", action="store_true")
    p_inst.add_argument("--json", action="store_true")

    # status
    p_st = sub.add_parser("status", help="Show local installed lock, pin, drift and adapters (offline)")
    p_st.add_argument("--project", type=Path, default=_UNSET)
    p_st.add_argument("--json", action="store_true")

    # doctor
    p_doc = sub.add_parser("doctor", help="Diagnose runtime, hosts, conflicts and duplicates (read-only)")
    p_doc.add_argument("--project", type=Path, default=_UNSET)
    p_doc.add_argument("--config", dest="config_rel", default=_UNSET)  # Story 5.8
    p_doc.add_argument("--json", action="store_true")

    # context
    p_ctx = sub.add_parser("context", help="Resolve project context, stack, rules and pin status")
    p_ctx.add_argument("--project", type=Path, default=_UNSET)
    p_ctx.add_argument("--task", default=_UNSET)
    p_ctx.add_argument("--app-scope", dest="app_scope", default=_UNSET, help=APP_SCOPE_CONTEXT_HELP)  # Story 5.4
    p_ctx.add_argument("--full", action="store_true", default=_UNSET,  # Story 9.4 (FR-27)
                       help="Full text of every Rule entry (default: summary; one Rule in full: uxui rules --id)")
    p_ctx.add_argument("--json", action="store_true")

    # check-update
    p_chk = sub.add_parser("check-update", help="Explicit read-only release catalog check")
    p_chk.add_argument("--project", type=Path, default=Path("."))
    p_chk.add_argument("--channel", choices=("stable", "preview", "dev"), default="stable")
    p_chk.add_argument("--catalog", type=Path, default=None, help="release-manifest.json of a Release (offline check)")
    p_chk.add_argument("--json", action="store_true")

    # update
    p_upd = sub.add_parser("update", help="Dry-run or apply verified release update")
    p_upd.add_argument("--project", type=Path, default=Path("."))
    p_upd.add_argument("--to", dest="to_version", required=True)
    p_upd.add_argument("--artifact", type=Path, required=True)
    p_upd.add_argument("--sha256", required=True)
    p_upd.add_argument("--channel", choices=("stable", "preview", "dev"), default=None, help=CHANNEL_HELP)
    p_upd.add_argument("--allow-major", action="store_true")
    p_upd.add_argument("--allow-downgrade", action="store_true")
    p_upd.add_argument("--allow-untrusted-runtime", action="store_true", help=ALLOW_UNTRUSTED_HELP)
    p_upd.add_argument("--dry-run", action="store_true")
    p_upd.add_argument("--apply", action="store_true")
    p_upd.add_argument("--json", action="store_true")

    # rollback
    p_rb = sub.add_parser("rollback", help="Dry-run or apply rollback to retained version")
    p_rb.add_argument("--project", type=Path, default=Path("."))
    p_rb.add_argument("--to", dest="to_version", required=True)
    p_rb.add_argument("--dry-run", action="store_true")
    p_rb.add_argument("--apply", action="store_true")
    p_rb.add_argument("--json", action="store_true")

    # repair (Story 2.8): without --apply it prints the plan
    p_rep = sub.add_parser("repair", help="Plan or apply recovery from a damaged Transaction Journal")
    p_rep.add_argument("--project", type=Path, default=Path("."))
    p_rep.add_argument("--apply", action="store_true", help="Apply the repair (default prints the plan)")
    p_rep.add_argument("--json", action="store_true")

    # uninstall
    p_un = sub.add_parser("uninstall", help="Dry-run or apply uninstall of unchanged managed files")
    p_un.add_argument("--project", type=Path, default=Path("."))
    p_un.add_argument("--dry-run", action="store_true")
    p_un.add_argument("--apply", action="store_true")
    p_un.add_argument("--purge-backups", action="store_true",
                      help="Also delete every Backup slot (default keeps them for a later rollback; Story 2.13)")
    p_un.add_argument("--json", action="store_true")

    # verify
    p_ver = sub.add_parser("verify", help="Run deterministic verification (no AI model required)")
    p_ver.add_argument("--project", type=Path, default=_UNSET)
    p_ver.add_argument("--scope", choices=VERIFY_SCOPES, default=_UNSET)
    p_ver.add_argument("--base", default=_UNSET)  # Story 3.5
    p_ver.add_argument("--redact-paths", action="store_true", default=_UNSET,  # Story 3.6 (MV-20)
                       help="Every path of the Envelope relative to the project root (no absolute path, cwd or home)")
    p_ver.add_argument("--release", action="store_true", default=_UNSET)
    p_ver.add_argument("--package", dest="package_mode", action="store_true", default=_UNSET,
                       help="Verify canonical framework package itself")
    p_ver.add_argument("--config", dest="config_rel", default=_UNSET)
    p_ver.add_argument("--app-scope", dest="app_scope", default=_UNSET, help=APP_SCOPE_VERIFY_HELP)  # Story 5.4
    p_ver.add_argument("--json", action="store_true")
    p_ver.add_argument("--format", choices=OUTPUT_FORMATS, default=None,  # Story 3.7
                       help="json: the Envelope (as --json); sarif: a SARIF 2.1.0 log carrying the run status; "
                            "summary: status, gaps, counts and the first Issues as JSON, under 12 KB")
    p_ver.add_argument("--part", choices=VERIFY_PARTS, default=_UNSET,  # alpha.13
                       help="Only the summary, or one list of the Envelope page by page (default: the whole Envelope)")
    p_ver.add_argument("--page", type=int, default=_UNSET, help="Page of the list --part names, from 1")
    p_ver.add_argument("--verbose", action="store_true", default=argparse.SUPPRESS, help=VERBOSE_HELP)

    # rules
    p_rul = sub.add_parser("rules", help="Query canonical rules by profile, task, level or ID")
    p_rul.add_argument("--project", type=Path, default=_UNSET)
    p_rul.add_argument("--profile", default=_UNSET)
    p_rul.add_argument("--task", default=_UNSET)
    p_rul.add_argument("--level", choices=RULE_LEVELS, default=_UNSET)
    p_rul.add_argument("--id", dest="rule_id", default=_UNSET)
    p_rul.add_argument("--cursor", default=_UNSET, help="nextCursor of the previous page (Story 4.4)")
    p_rul.add_argument("--json", action="store_true")

    # skills
    p_sk = sub.add_parser("skills", help="Inspect portable skills")
    sk_sub = p_sk.add_subparsers(dest="skills_cmd", required=True)
    p_sk_ls = sk_sub.add_parser("list", help="List discoverable skills")
    p_sk_ls.add_argument("--project", type=Path, default=_UNSET)
    p_sk_ls.add_argument("--json", action="store_true")

    # tokens export (Story 6.8): a write command (AD-6), dry-run unless --apply
    p_tok = sub.add_parser("tokens", help="Export Framework tokens for Tailwind and TypeScript")
    tok_sub = p_tok.add_subparsers(dest="tokens_cmd", required=True)
    p_tok_ex = tok_sub.add_parser("export", help="Write a Tailwind v3 preset, a Tailwind v4 @theme block or a TS module")
    p_tok_ex.add_argument("--project", type=Path, default=Path("."))
    p_tok_ex.add_argument("--format", dest="export_format", choices=TOKEN_EXPORT_FORMATS, default=None,
                          help="Format to export (default: every format the Lock records)")
    p_tok_ex.add_argument("--out", type=Path, default=None,
                          help="Output directory inside the project (default: the recorded one, else src)")
    p_tok_ex.add_argument("--preset", default=None,
                          help="Visual preset name (default: modes.preset from design.config.json, else default)")
    p_tok_ex.add_argument("--dry-run", action="store_true")
    p_tok_ex.add_argument("--apply", action="store_true")
    p_tok_ex.add_argument("--json", action="store_true")

    # baseline (Story 7.4): a write command (AD-6), dry-run unless --apply
    p_base = sub.add_parser("baseline", help="Record the current Issues as the Baseline (governance/uxui-baseline.json)")
    p_base.add_argument("--project", type=Path, default=Path("."))
    p_base.add_argument("--dry-run", action="store_true")
    p_base.add_argument("--apply", action="store_true")
    # Story 7.5a: without it, a Baseline on disk only shrinks (no new Issue is added)
    p_base.add_argument("--rewrite", action="store_true", help="Record every current Issue again")
    p_base.add_argument("--json", action="store_true")

    # release
    p_rel = sub.add_parser("release", help="Build deterministic release artifacts locally")
    rel_sub = p_rel.add_subparsers(dest="release_cmd", required=True)
    p_rel_b = rel_sub.add_parser("build", help="Build source, consumer, adapter ZIPs, SBOM and SHA256SUMS")
    p_rel_b.add_argument("--out", type=Path, required=True)
    p_rel_b.add_argument("--version", dest="release_version", default=VERSION)
    p_rel_b.add_argument("--allow-dirty", action="store_true", help="Build the last commit although the work tree is dirty (commitSha <sha>+dirty, channel dev)")
    p_rel_b.add_argument("--wheel", type=Path, default=None, help="Add this wheel (tools/build_release_wheel.py of the same commit); checked file by file first")
    p_rel_b.add_argument("--json", action="store_true")

    # mcp (optional read-only stdio server)
    p_mcp = sub.add_parser("mcp", help="Optional read-only local MCP server (stdio JSON-RPC 2.0)")
    mcp_sub = p_mcp.add_subparsers(dest="mcp_cmd", required=True)
    p_mcp_srv = mcp_sub.add_parser("serve", help="Serve read-only MCP tools over stdio")
    p_mcp_srv.add_argument("--project", type=Path, default=Path("."))
    p_mcp_srv.add_argument("--allow-external-paths", action="store_true", help="Allow querying projects outside --project root")
    p_mcp_srv.add_argument("--max-line-bytes", type=int, default=MAX_LINE_BYTES, help="Longest JSON-RPC line in bytes (Story 4.2)")

    return ap
