"""Host tables: Host -> Skill directories it reads, Host -> instruction file (alpha.1 instruction files moved unchanged
from `uxui_cli/lifecycle.py`, Story 2.1b; AD-16).

Story 8.4 (FR-31; SA-13): `HOST_SKILL_READ_DIRS` lists every project Skill directory each Host reads, most preferred
first; the Projection goes into the smallest set of them that covers the selected Hosts (`skill_cover.py`).
`.gemini/skills` is never chosen while Gemini CLI also reads `.agents/skills` (AD-16).
"""
from __future__ import annotations

CLAUDE_SKILLS_DIR = ".claude/skills"
AGENTS_SKILLS_DIR = ".agents/skills"
GEMINI_SKILLS_DIR = ".gemini/skills"

# Claude Code: code.claude.com/docs/en/skills. Codex: learn.chatgpt.com/docs/build-skills. Gemini CLI reads
# `.agents/skills` as an alias of `.gemini/skills` and prefers it (geminicli.com/docs/cli/skills/). Antigravity:
# `.agents/skills`.
HOST_SKILL_READ_DIRS: dict[str, tuple[str, ...]] = {
    "claude": (CLAUDE_SKILLS_DIR,),
    "codex": (AGENTS_SKILLS_DIR,),
    "gemini": (AGENTS_SKILLS_DIR, GEMINI_SKILLS_DIR),
    "antigravity": (AGENTS_SKILLS_DIR,),
}

# Where each Host's Projection lands when it is the only Host selected (its most preferred directory).
HOST_SKILL_DIRS: dict[str, str] = {host: dirs[0] for host, dirs in HOST_SKILL_READ_DIRS.items()}

# Every project Skill directory any Host reads, `.gemini/skills` included: the Framework zone (AD-8) keeps it so an
# alpha.1 Projection there can still be recovered or removed (AD-25).
ALL_SKILL_DIRS: tuple[str, ...] = tuple(sorted({d for dirs in HOST_SKILL_READ_DIRS.values() for d in dirs}))

HOST_DISPLAY_NAMES: dict[str, str] = {
    "claude": "Claude Code",
    "codex": "Codex",
    "gemini": "Gemini CLI",
    "antigravity": "Antigravity",
}

HOST_INSTRUCTION_FILES: dict[str, str] = {
    "claude": "CLAUDE.md",
    "codex": "AGENTS.md",
    "gemini": "GEMINI.md",
    "antigravity": "AGENTS.md",
}

# Story 5.8 (FR-24; audit E2E-03): the command a Host's CLI is started with; `doctor` reports a configured Host whose
# command is not on PATH (`HOST_NOT_AVAILABLE`). None where the Host has no CLI: Antigravity is an editor read through
# its `.agents/skills` folder and AGENTS.md (Story 8.9), so `doctor` checks no command for it.
HOST_COMMANDS: dict[str, str | None] = {
    "claude": "claude",
    "codex": "codex",
    "gemini": "gemini",
    "antigravity": None,
}
# Story 8.7 (FR-32, AD-16; SA-14): every project instruction file each Host reads, in Host table order. Claude Code:
# `CLAUDE.md` (code.claude.com/docs/en/memory). Codex: `AGENTS.md` (developers.openai.com/codex/guides/agents-md).
# Gemini CLI: `GEMINI.md` (geminicli.com/docs/cli/gemini-md). Antigravity reads both `AGENTS.md` and `GEMINI.md`
# (antigravity.google/docs/rules-workflows). The Managed block goes into the smallest set covering the selected Hosts.
HOST_INSTRUCTION_READS: dict[str, tuple[str, ...]] = {
    "claude": ("CLAUDE.md",),
    "codex": ("AGENTS.md",),
    "gemini": ("GEMINI.md",),
    "antigravity": ("AGENTS.md", "GEMINI.md"),
}
# Instruction files whose Host follows a whole line `@<path>` as an import (Claude Code memory imports,
# code.claude.com/docs/en/memory#claude-md-imports). Other files are read as plain text.
IMPORTING_INSTRUCTION_FILES: tuple[str, ...] = ("CLAUDE.md",)

# Story 8.3 (FR-30, SA-09): the no-implicit-invocation flag each Host reads, None where the Host has none.
# Claude Code: SKILL.md frontmatter `disable-model-invocation: true` (code.claude.com/docs/en/skills).
CLAUDE_FLAG = "disable-model-invocation"
# Codex: `agents/openai.yaml` in the Skill directory, `policy.allow_implicit_invocation: false`
# (learn.chatgpt.com/docs/build-skills).
CODEX_POLICY_FILE = "agents/openai.yaml"
CODEX_POLICY_KEY = "allow_implicit_invocation"
CODEX_FLAG = f"{CODEX_POLICY_FILE} policy.{CODEX_POLICY_KEY}"
# Gemini CLI and Antigravity document no such flag: the Skill check never asks for one there.
HOST_IMPLICIT_INVOCATION_FLAGS: dict[str, str | None] = {
    "claude": CLAUDE_FLAG,
    "codex": CODEX_FLAG,
    "gemini": None,
    "antigravity": None,
}

# Story 8.4: Skill files (path under a Skill directory) only one Host reads. A Projection directory gets such a file
# only when a selected Host reading that directory is its Host: Codex's policy never lands in `.claude/skills`.
HOST_ONLY_SKILL_FILES: dict[str, str] = {CODEX_POLICY_FILE: "codex"}

# Story 8.6 (FR-28, AD-2): project MCP config files each Host reads; `doctor` reads (never runs) every server they
# declare. Claude Code: `.mcp.json` (code.claude.com/docs/en/mcp). Codex: `.codex/config.toml`, `[mcp_servers.<name>]`
# (developers.openai.com/codex/mcp). Gemini CLI: `.gemini/settings.json`, `mcpServers`
# (geminicli.com/docs/tools/mcp-server). Antigravity keeps its MCP config outside the project.
HOST_MCP_CONFIG_FILES: dict[str, tuple[str, ...]] = {
    "claude": (".mcp.json",),
    "codex": (".codex/config.toml",),
    "gemini": (".gemini/settings.json",),
    "antigravity": (),
}

# Host CLI commands `doctor` asks for their version (alpha.1 list; Antigravity has no CLI).
HOST_CLI_COMMANDS: tuple[str, ...] = ("claude", "codex", "gemini")
