"""Optional read-only MCP server adapter files (`adapters/mcp/`; FR-18), moved unchanged from
`tools/build_adapters.py` (Story 8.1; AD-15). Returns text only; `tools/build_adapters.py` writes it.

Edit the README wording here, then re-run `tools/build_adapters.py` (`tests/test_doc_claims.py` checks it).
"""
from __future__ import annotations

from ..kernel import VERSION, comment_marker_line, dump_json
from .workflow_contract import WORKFLOW_CONTRACT_REL

MCP_ADAPTER_DIR = "mcp"
MCP_CONFIG_EXAMPLE = {
    "perRepoExample": {
        "mcpServers": {
            "uxui-engineering": {
                "command": "<UXUI_REPO>/.venv/bin/uxui",
                "args": ["mcp", "serve", "--project", "<TARGET_PROJECT_ROOT>"],
                "env": {"PYTHONUTF8": "1"},
            }
        }
    },
    "globalMultiRepoExample": {
        "mcpServers": {
            "uxui-engineering": {
                "command": "<UXUI_REPO>/.venv/bin/uxui",
                "args": ["mcp", "serve", "--project", "<PARENT_WORKSPACE_DIR>"],
                "env": {"PYTHONUTF8": "1"},
            }
        }
    },
}


def _mcp_readme(generator: str) -> str:
    return comment_marker_line(generator, ".md", WORKFLOW_CONTRACT_REL) + "\n" + f"""# Optional Read-Only MCP Server Adapter (`uxui mcp serve`)

- **Version:** `{VERSION}` · **Protocol:** MCP `2024-11-05` (stdio JSON-RPC 2.0)
- **Status:** Opt-in adapter (`FR-18`); core `uxui` CLI and portable skills have zero dependency on MCP (`D-08`).
- **Deployment Modes:** Supports **both per-repo (recommended)** and **global multi-repo** installation using one shared `uxui` binary.

## 1. Per-Repo Installation (Recommended — Strictest Isolation)

Place a project-scoped MCP config inside your target repository (e.g. `.mcp.json` for Claude Code, `.cursor/mcp.json` for Cursor, `.gemini/settings.json` for Gemini CLI):

```json
{{
  "mcpServers": {{
    "uxui-engineering": {{
      "command": "/path/to/uxui-engineering/.venv/bin/uxui",
      "args": ["mcp", "serve", "--project", "/path/to/your-repo"],
      "env": {{"PYTHONUTF8": "1"}}
    }}
  }}
}}
```

- Automatically reads that repo's own `design.config.json`, `.uxui/lock.json`, and pinned `vendor/rulebook/`.
- Enforces strict path containment (`PATH_BOUNDARY_DENIED` for any path outside `--project`).
- `--project` must be the repository root, the directory that holds `design.config.json`. The server never looks above `--project`: started in a subdirectory whose configuration sits higher up (`--project /path/to/monorepo/apps/web` with one `design.config.json` at the monorepo root), it refuses calls with `PATH_BOUNDARY_DENIED`. Point `--project` at the monorepo root, or give the app its own `design.config.json`.

## 2. Global Installation (Shared Across Multiple Repos)

Register once in your host's global MCP config pointing `--project` at your workspace parent directory (e.g. `/Users/<you>/github`), or pass `--allow-external-paths` if repos live across multiple roots:

```json
{{
  "mcpServers": {{
    "uxui-engineering": {{
      "command": "/path/to/uxui-engineering/.venv/bin/uxui",
      "args": ["mcp", "serve", "--project", "/path/to/workspace-root"],
      "env": {{"PYTHONUTF8": "1"}}
    }}
  }}
}}
```

- When calling tools (`uxui_status`, `uxui_context`, `uxui_verify`, etc.), pass `"projectPath": "/path/to/specific-repo"` — each repo still resolves its own pinned config and runtime independently. A relative `projectPath` starts at `--project`.

### Quick CLI Registration Examples

```bash
# Claude Code (project-scoped)
claude mcp add --scope project uxui-engineering -- /path/to/uxui-engineering/.venv/bin/uxui mcp serve --project .

# Codex CLI (user/global)
codex mcp add uxui-engineering -- /path/to/uxui-engineering/.venv/bin/uxui mcp serve --project /path/to/workspace-root
```

## 3. Security Guarantees

1. **Strictly Read-Only:** Never modifies project files, `design.config.json`, `.uxui/lock.json`, or `vendor/rulebook/`. `uxui_verify` runs the verify engine of the installed CLI in its own process and reads `vendor/rulebook/` as data only: no file of the checked repository is executed or imported (audit `MV-01`, closed).
2. **Zero Network / Zero Telemetry:** All tools run offline against local pinned artifacts.
3. **Strict Path Containment & Input Validation:** Rejects paths outside `--project` (unless `--allow-external-paths`), also when `..`, a symlink or the search for the repository root leads there. A `design.config.json`, `.uxui/lock.json`, Token bridge or `vendor/rulebook/` that is a symlink to a place outside its repository is never read. Rejects invalid/traversal `skillName` values.
4. **No Arbitrary Shell Execution:** Starts three kinds of process only, each with a fixed argv list and never through a shell: `git`, read-only (`uxui_verify` in every scope lists the project's files, changes and version; `uxui_context` and `uxui_doctor` ask which files are ignored), and `<host> --version` for each Agent Host CLI found on `PATH` (`uxui_doctor` only: `claude`, `codex`, `gemini`, ...), and, for a large project, worker processes of the installed CLI itself (`uxui_verify`, `verify.workers`). A Host CLI inside the project is never run.

## 4. Exposed Tools (8), Resources (4), Prompts (4)

- **Tools:** `uxui_status`, `uxui_doctor`, `uxui_context`, `uxui_rules`, `uxui_skills_list`, `uxui_skill_read`, `uxui_verify`, `uxui_tokens`
- **Resources:** `uxui://rulebook`, `uxui://rule-index`, `uxui://skills`, `uxui://config`
- **Prompts:** `uxui-audit`, `uxui-review`, `uxui-design`, `uxui-verify`

See ready-to-copy JSON in [mcp-config.example.json](mcp-config.example.json).
"""


def mcp_adapter_files(generator: str) -> dict[str, str]:
    """Path under `adapters/` -> text of the MCP adapter files; markers name `generator`."""
    return {
        f"{MCP_ADAPTER_DIR}/mcp-config.example.json": dump_json(MCP_CONFIG_EXAMPLE),
        f"{MCP_ADAPTER_DIR}/README.md": _mcp_readme(generator),
    }
