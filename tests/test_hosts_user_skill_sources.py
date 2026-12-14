"""Story 8.11 AC 1 (FR-31; AD-16, AD-23; SA-13): `hosts` declares each Host's user-level Skill folders and plugin
sources with the documentation page checked, and pure functions give `doctor` the list to read.

`context` reads what these functions name; `cli` and MCP `uxui_doctor` call the same `run_doctor` service.
"""
from __future__ import annotations

import builtins
import os
from pathlib import Path
from typing import Any

import pytest

from uxui_cli import hosts, mcp
from uxui_cli.cli import COMMAND_HANDLERS

# Synthetic absolute paths: a leading separator alone has no drive on Windows.
ROOT = Path.cwd().anchor
HOME = os.path.join(ROOT, "home", "u")
PROJECT = os.path.join(ROOT, "work", "app")
INSTALL = os.path.join(HOME, ".claude", "plugins", "cache", "m", "p", "1")


def _settings(**flags: object) -> dict[str, Any]:
    return {"enabledPlugins": flags}


def test_story_8_11_ac1_host_table_lists_user_skill_folders_and_plugin_sources_with_doc_urls() -> None:
    table = {h: [(d.base, d.rel) for d in dirs] for h, dirs in hosts.HOST_USER_SKILL_DIRS.items()}
    assert table["claude"] == [("claude-config", "skills")]
    assert table["codex"] == [("home", ".agents/skills")]
    assert table["gemini"] == [("home", ".gemini/skills"), ("home", ".agents/skills")]
    assert ("home", ".agents/skills") in table["antigravity"]
    assert set(table) == set(hosts.HOST_SKILL_READ_DIRS)
    docs = [d.doc for dirs in hosts.HOST_USER_SKILL_DIRS.values() for d in dirs]
    assert all(u.startswith("https://") for u in [*docs, *hosts.HOST_USER_PLUGIN_SOURCES.values()])
    assert list(hosts.HOST_USER_PLUGIN_SOURCES) == ["claude"]


def test_story_8_11_ac1_user_dirs_follow_home_and_claude_config_dir() -> None:
    got = hosts.user_skill_dirs(["claude", "codex"], HOME, {})
    assert got == [("claude", os.path.join(HOME, ".claude", "skills")), ("codex", os.path.join(HOME, ".agents", "skills"))]
    alt = os.path.join(ROOT, "cfg")
    assert hosts.user_skill_dirs(["claude"], HOME, {"CLAUDE_CONFIG_DIR": alt}) == [("claude", os.path.join(alt, "skills"))]
    files = hosts.claude_plugin_files(HOME, {})
    assert files.installed_plugins == os.path.join(HOME, ".claude", "plugins", "installed_plugins.json")
    assert files.user_settings == os.path.join(HOME, ".claude", "settings.json")
    moved = hosts.claude_plugin_files(HOME, {"CLAUDE_CODE_PLUGIN_CACHE_DIR": alt})
    assert moved.installed_plugins == os.path.join(alt, "installed_plugins.json")


@pytest.mark.parametrize(("record", "flags", "expected"), [
    ({"scope": "user", "installPath": INSTALL}, {"a@m": True}, True),
    ({"scope": "user", "installPath": INSTALL}, {"a@m": False}, False),
    ({"scope": "user", "installPath": INSTALL}, {}, False),
    ({"scope": "project", "installPath": INSTALL, "projectPath": PROJECT}, {"a@m": True}, True),
    ({"scope": "project", "installPath": INSTALL, "projectPath": os.path.join(ROOT, "other")}, {"a@m": True}, False),
    ({"scope": "project", "installPath": INSTALL}, {"a@m": True}, False),
    ({"scope": "user", "installPath": "relative/path"}, {"a@m": True}, False),
    ({"scope": "user"}, {"a@m": True}, False),
    ({"scope": "user", "installPath": r"\missing-drive"}, {"a@m": True}, False),
    ({"scope": "user", "installPath": r"C:drive-relative"}, {"a@m": True}, False),
])
def test_story_8_11_ac1_plugin_skill_dirs_come_from_enabled_install_records(
    record: dict[str, Any], flags: dict[str, object], expected: bool
) -> None:
    got = hosts.claude_plugin_skill_dirs({"version": 2, "plugins": {"a@m": [record]}}, _settings(**flags), [PROJECT])
    assert got == ([("a@m", os.path.join(INSTALL, "skills"))] if expected else [])


@pytest.mark.parametrize("bad", [None, [], "x", {"plugins": []}, {"plugins": {"a@m": ["x", 3]}}])
def test_story_8_11_ac1_malformed_plugin_records_are_skipped(bad: object) -> None:
    assert hosts.claude_plugin_skill_dirs(bad, _settings(**{"a@m": True}), [PROJECT]) == []
    assert hosts.claude_plugin_skill_dirs({"plugins": {}}, bad, [PROJECT]) == []


def test_story_8_11_ac1_duplicate_check_pairs_project_and_user_folders_per_installed_host() -> None:
    user = os.path.join(HOME, ".agents", "skills")
    got = hosts.user_duplicate_skill_sources(
        ["codex", "gemini"], {".agents/skills": ["uxui-verify", "uxui-build"]},
        [("codex", user, ["uxui-verify"]), ("gemini", user, ["uxui-verify"]), ("antigravity", user, ["uxui-verify"]),
         ("claude", user, ["uxui-verify"])], hosts.HOST_SKILL_READ_DIRS)
    assert [(d.host, d.project_dir, d.user_dir, d.skills) for d in got] == [
        ("codex", ".agents/skills", user, ("uxui-verify",)), ("gemini", ".agents/skills", user, ("uxui-verify",))]


def test_story_8_11_ac1_host_functions_are_pure(monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(*_a: object, **_k: object) -> None:
        raise AssertionError("a pure hosts function opened a file")
    monkeypatch.setattr(builtins, "open", refuse)
    monkeypatch.setattr(Path, "is_dir", refuse)
    hosts.user_skill_dirs(list(hosts.HOST_SKILL_READ_DIRS), HOME, {})
    hosts.claude_plugin_files(HOME, {})
    hosts.claude_plugin_skill_dirs({"plugins": {"a@m": [{"scope": "user", "installPath": INSTALL}]}},
                                   _settings(**{"a@m": True}), [PROJECT])
    module_globals = hosts.user_skill_dirs.__globals__  # the module, reached through the barrel (AD-1)
    assert "Path" not in module_globals and "open" not in module_globals


def test_story_8_11_ac1_cli_and_mcp_doctor_call_one_context_service() -> None:
    mcp_ns = mcp.TOOL_HANDLERS["uxui_doctor"].__globals__
    cli_ns = COMMAND_HANDLERS["doctor"].__globals__
    assert cli_ns["run_doctor"] is mcp_ns["run_doctor"]
    assert cli_ns["run_doctor"].__module__ == "uxui_cli.context.service"
