"""SA-03 / SA-04 regression (Story 8.8, FR-29): the Codex and Claude Code marketplaces can be added by their Host.

alpha.1 wrote the Claude Code marketplace at `adapters/claude/marketplace.json` (Claude Code reads only
`<root>/.claude-plugin/marketplace.json`: «Marketplace file not found») and a Codex marketplace without `name` or
`plugins[].source` («missing field `source`»), with a manifest using `skillsDir` and `runtimeApiRange`.
The real install runs in `.github/workflows/host-install.yml`; these tests check the file layout and fields.

`baseline-cli` proof: only `tests.ledger` helpers and alpha.1 commands and flags (`skills list --project --json`,
the Skills each adapter must carry); the adapter files are read from `framework_root()`. No `uxui_cli` import.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from tests.ledger.cli import framework_root, run_cli
from tests.ledger.constants import finding_marker

SA03, SA04 = finding_marker("SA-03"), finding_marker("SA-04")
CODEX_FORBIDDEN_MANIFEST_KEYS = ("skillsDir", "runtimeApiRange", "schemaVersion")


def _cli_skill_names(tmp_path: Path) -> list[str]:
    project = tmp_path / "consumer"
    project.mkdir()
    proc = run_cli("skills", "list", "--project", project, "--json")
    assert proc.returncode == 0, proc.stdout[-500:] + proc.stderr[-500:]
    names = sorted(s["name"] for s in json.loads(proc.stdout)["skills"])
    assert names, proc.stdout[-500:]
    return names


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _local_dir(root: Path, rel: object, marker: str) -> Path:
    assert isinstance(rel, str) and rel.startswith("./"), f"{marker} source path {rel!r} does not start with ./"
    target = (root / rel).resolve()
    assert target.is_dir() and target.is_relative_to(root.resolve()), f"{marker} {rel!r} is not a folder inside {root}"
    return target


def _missing_skills(skills_dir: Path, names: list[str]) -> list[str]:
    return [n for n in names if not (skills_dir / n / "SKILL.md").is_file()]


def test_sa04_claude_marketplace_sits_in_dot_claude_plugin_with_name_owner_and_local_plugins(tmp_path: Path) -> None:
    names = _cli_skill_names(tmp_path)
    adapter = framework_root() / "adapters" / "claude"
    market = adapter / ".claude-plugin" / "marketplace.json"
    assert market.is_file(), f"{SA04} no marketplace at adapters/claude/.claude-plugin/marketplace.json"
    assert not (adapter / "marketplace.json").exists(), f"{SA04} adapters/claude/marketplace.json still exists"
    doc = _read_json(market)
    assert isinstance(doc.get("name"), str) and doc["name"], f"{SA04} marketplace has no name: {doc}"
    assert isinstance(doc.get("owner"), dict) and doc["owner"].get("name"), f"{SA04} marketplace has no owner: {doc}"
    plugins = doc.get("plugins")
    assert isinstance(plugins, list) and plugins, f"{SA04} marketplace has no plugins[]: {doc}"
    for entry in plugins:
        assert isinstance(entry.get("name"), str) and entry["name"], f"{SA04} plugin entry without name: {entry}"
        plugin_dir = _local_dir(adapter, entry.get("source"), SA04)
        assert (plugin_dir / ".claude-plugin" / "plugin.json").is_file(), f"{SA04} {entry['source']} has no plugin.json"
        assert _missing_skills(plugin_dir / "skills", names) == [], f"{SA04} plugin lacks Skills the CLI lists"


def test_sa03_codex_marketplace_and_manifest_follow_the_codex_plugin_schema(tmp_path: Path) -> None:
    names = _cli_skill_names(tmp_path)
    adapter = framework_root() / "adapters" / "codex"
    doc = _read_json(adapter / ".agents" / "plugins" / "marketplace.json")
    assert isinstance(doc.get("name"), str) and doc["name"], f"{SA03} Codex marketplace has no name: {doc}"
    plugins = doc.get("plugins")
    assert isinstance(plugins, list) and plugins, f"{SA03} Codex marketplace has no plugins[]: {doc}"
    for entry in plugins:
        assert isinstance(entry.get("name"), str) and entry["name"], f"{SA03} plugin entry without name: {entry}"
        source = entry.get("source")
        assert isinstance(source, dict) and source.get("source") == "local", f"{SA03} source is not local: {entry}"
        plugin_dir = _local_dir(adapter, source.get("path"), SA03)
        policy = entry.get("policy")
        assert isinstance(policy, dict) and {"installation", "authentication"} <= set(policy), \
            f"{SA03} policy lacks installation/authentication: {entry}"
        assert isinstance(entry.get("category"), str) and entry["category"], f"{SA03} plugin entry without category: {entry}"
        manifest = _read_json(plugin_dir / ".codex-plugin" / "plugin.json")
        bad = [k for k in CODEX_FORBIDDEN_MANIFEST_KEYS if k in manifest]
        assert bad == [] and "skills" in manifest, f"{SA03} Codex manifest keys {sorted(manifest)} (forbidden {bad})"
        skills_dir = _local_dir(plugin_dir, manifest["skills"], SA03)
        assert _missing_skills(skills_dir, names) == [], f"{SA03} manifest `skills` folder lacks Skills the CLI lists"
