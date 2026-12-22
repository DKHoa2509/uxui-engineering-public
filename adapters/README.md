# Host, Stack & MCP Adapters

UXUI Engineering v4 separates its deterministic core (`uxui_cli/` + `skills/` + `tokens/`) from host-specific and stack-specific adapters.

## 1. Generated AI Host Adapters (from canonical `skills/`)

Regenerated deterministically via `python tools/build_adapters.py` (byte-identical skill SHA-256 across all hosts):

| Adapter | Path | Delivery Artifacts | Notes |
|---|---|---|---|
| **Claude Code** | `adapters/claude/` | `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json` (Story 8.8), `uxui-compat.json`, 18 skills, `bin/uxui` + `bin/uxui.cmd` launchers (Story 8.6; see `adapters/claude/README.md`) | Validated with real `claude plugin validate` (`2.1.334`, 0 manifest warnings) |
| **Codex CLI** | `adapters/codex/` | `.codex-plugin/plugin.json` (`skills: ./skills/`), `.agents/plugins/marketplace.json` (Codex schema, Story 8.8), `uxui-compat.json`, 18 skills | Local marketplace + `.agents/skills/` project projection; real install: `tools/host_install_probe.py` / `.github/workflows/host-install.yml` |
| **Gemini CLI** | `adapters/gemini/` | `gemini-extension.json` (only keys of the Gemini CLI extension reference, Story 8.9), `uxui-compat.json`, `commands/uxui/*.toml` (one per user-invocable Skill), 18 skills | Spec-checked by `tools/validate_skills.py` (`SCHEMA_ONLY` in `docs/status/host-adapters.json`); live Gemini CLI install not run |
| **Optional Read-Only MCP** | [adapters/mcp/README.md](mcp/README.md) | `mcp-config.example.json`, `uxui mcp serve` (JSON-RPC 2.0) | Opt-in (`FR-18`); supports both **per-repo** and **global** installation |

Antigravity has no Host adapter (Story 8.9): it reads the `.agents/skills` Projection and the Managed block in `AGENTS.md` that `uxui init --agents antigravity` writes.

Legacy instruction stubs for manual merge remain available in [agent/README.md](agent/README.md).

## 2. Application Stack Lint Adapters

- **Executed & verified baseline:** `css-html` (tinycss2 CSS Syntax AST + HTML parser). Verify starts no Node process (since 4.0.0-alpha.2); since Story 6.3 the `jsx` Source adapter (`tree-sitter`) parses `.tsx`/`.jsx`/`.js`/`.mjs`/`.cjs` files in-process: static class strings, `style` objects, `fill`/`stroke`/`color` and CSS-in-JS templates become facts; a recovered syntax error or a dynamic class/style expression makes the file `PARTIAL`.
- **Optional templates (not executed by default CI):** `adapters/stylelint.config.mjs` and `adapters/eslint.config.mjs` in the Framework source repository are provided as starting points (they are code, so the Runtime in `vendor/rulebook/` does not ship them); lock npm dependencies and run in a dedicated job before advertising them.
- **Explicitly unsupported by static baseline:** Vue, Svelte, Astro and MDX files are listed as `UNSUPPORTED` (the raw-literal sweep still reads them); a Tailwind class or config value that cannot be resolved statically is reported as `NOT_RUN`; native iOS/Android/Flutter code is not read. Report all of these as not checked, never as `PASS`.
