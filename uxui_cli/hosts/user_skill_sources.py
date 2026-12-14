"""User-level Skill sources each Host reads besides the project (Story 8.11; FR-31; AD-16, AD-23; audit SA-13).

Pure: inputs are the Host list, the user's home and config-dir environment values, and the parsed Claude Code plugin
records. `context.doctor` reads the files and directories these functions name (never writes) and turns
`user_duplicate_skill_sources` into `DUPLICATE_SKILL_SOURCE` findings. No glob of the Claude Code plugins folder:
plugin Skill folders come only from `installPath` of the enabled entries in `installed_plugins.json`.
"""
from __future__ import annotations

import os.path
from collections.abc import Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import PurePath

# Base a user-level path is relative to: the home directory, or Claude Code's config directory.
HOME_BASE = "home"
CLAUDE_CONFIG_BASE = "claude-config"
# Claude Code: `CLAUDE_CONFIG_DIR` replaces `~/.claude` ("All settings, session history, and plugins are stored under
# this path"); `CLAUDE_CODE_PLUGIN_CACHE_DIR` replaces the plugins root `~/.claude/plugins`
# (code.claude.com/docs/en/env-vars).
CLAUDE_CONFIG_DIR_ENV = "CLAUDE_CONFIG_DIR"
CLAUDE_PLUGIN_ROOT_ENV = "CLAUDE_CODE_PLUGIN_CACHE_DIR"
CLAUDE_DEFAULT_CONFIG_DIR = ".claude"
CLAUDE_PLUGIN_ROOT_REL = "plugins"
# Install records and the user settings holding `enabledPlugins` (code.claude.com/docs/en/plugins/loading.md).
CLAUDE_INSTALLED_PLUGINS_FILE = "installed_plugins.json"
CLAUDE_USER_SETTINGS_FILE = "settings.json"
CLAUDE_PLUGIN_DOC = "https://code.claude.com/docs/en/plugins/loading.md"
# Default Skill folder inside a plugin, one `<name>/SKILL.md` per Skill (code.claude.com/docs/en/plugins-reference).
CLAUDE_PLUGIN_SKILLS_REL = "skills"
# `scope` values of an install record: these load in every project; the per-project ones only where `projectPath` is
# the project being checked (code.claude.com/docs/en/plugins/loading.md, «Find where a plugin is enabled»).
GLOBAL_PLUGIN_SCOPES = ("user", "managed")
PROJECT_PLUGIN_SCOPES = ("project", "local")


@dataclass(frozen=True)
class UserSkillDir:
    """One user-level Skill directory a Host reads: `base` + `rel`, with the documentation page checked."""

    host: str
    base: str
    rel: str
    doc: str


# Story 8.11: user-level Skill directories per Host, in Host table order, each with the page it was checked against.
HOST_USER_SKILL_DIRS: dict[str, tuple[UserSkillDir, ...]] = {
    # Personal Skills `~/.claude/skills/<name>/SKILL.md`.
    "claude": (UserSkillDir("claude", CLAUDE_CONFIG_BASE, "skills", "https://code.claude.com/docs/en/skills"),),
    # USER scope `$HOME/.agents/skills`.
    "codex": (UserSkillDir("codex", HOME_BASE, ".agents/skills", "https://learn.chatgpt.com/docs/build-skills"),),
    # User Skills «in `~/.gemini/skills/` or the `~/.agents/skills/` alias».
    "gemini": (UserSkillDir("gemini", HOME_BASE, ".gemini/skills", "https://geminicli.com/docs/cli/skills/"),
               UserSkillDir("gemini", HOME_BASE, ".agents/skills", "https://geminicli.com/docs/cli/skills/")),
    # `~/.agents/skills` «is visible to Antigravity» (Google codelab); the Antigravity docs list the global
    # `~/.gemini/config/skills/` and the legacy `~/.gemini/antigravity/skills/` (IDE).
    "antigravity": (
        UserSkillDir("antigravity", HOME_BASE, ".agents/skills",
                     "https://codelabs.developers.google.com/getting-started-with-antigravity-skills"),
        UserSkillDir("antigravity", HOME_BASE, ".gemini/config/skills", "https://antigravity.google/docs/skills"),
        UserSkillDir("antigravity", HOME_BASE, ".gemini/antigravity/skills", "https://antigravity.google/docs/skills"),
    ),
}
# Hosts whose user-level plugins `doctor` reads (Claude Code only: `installed_plugins.json` + `enabledPlugins`).
HOST_USER_PLUGIN_SOURCES: dict[str, str] = {"claude": CLAUDE_PLUGIN_DOC}


@dataclass(frozen=True)
class ClaudePluginFiles:
    """Absolute paths of Claude Code's install records and user settings."""

    installed_plugins: str
    user_settings: str


def claude_config_dir(home: str, env: Mapping[str, str]) -> str:
    """Claude Code's config directory: `CLAUDE_CONFIG_DIR` when set, else `<home>/.claude`."""
    return env.get(CLAUDE_CONFIG_DIR_ENV) or os.path.join(home, CLAUDE_DEFAULT_CONFIG_DIR)


def claude_plugin_files(home: str, env: Mapping[str, str]) -> ClaudePluginFiles:
    config = claude_config_dir(home, env)
    plugin_root = env.get(CLAUDE_PLUGIN_ROOT_ENV) or os.path.join(config, CLAUDE_PLUGIN_ROOT_REL)
    return ClaudePluginFiles(os.path.join(plugin_root, CLAUDE_INSTALLED_PLUGINS_FILE),
                             os.path.join(config, CLAUDE_USER_SETTINGS_FILE))


def user_skill_dirs(hosts: Iterable[str], home: str, env: Mapping[str, str]) -> list[tuple[str, str]]:
    """(Host, absolute directory) for every user-level Skill directory the selected Hosts read."""
    bases = {HOME_BASE: home, CLAUDE_CONFIG_BASE: claude_config_dir(home, env)}
    # Table entries use '/' on every OS; user-level findings expose native paths.
    return [(d.host, os.path.join(bases[d.base], *d.rel.split("/")))
            for host in sorted(set(hosts)) for d in HOST_USER_SKILL_DIRS.get(host, ())]


def _records(installed: object) -> list[tuple[str, Mapping[str, object]]]:
    """(plugin id, install record) pairs; a record list (version 2) or a single record per id."""
    plugins = installed.get("plugins") if isinstance(installed, Mapping) else None
    if not isinstance(plugins, Mapping):
        return []
    out: list[tuple[str, Mapping[str, object]]] = []
    for pid, value in plugins.items():
        for rec in value if isinstance(value, list) else [value]:
            if isinstance(rec, Mapping):
                out.append((str(pid), rec))
    return out


def claude_plugin_skill_dirs(installed: object, settings: object,
                             project_roots: Collection[str]) -> list[tuple[str, str]]:
    """(plugin id, absolute Skill folder) for each install record that loads in this project: enabled (`true`) in the
    user settings' `enabledPlugins`; scope `user`/`managed`, or `project`/`local` with `projectPath` one of
    `project_roots`. Anything malformed is skipped."""
    enabled = settings.get("enabledPlugins") if isinstance(settings, Mapping) else None
    if not isinstance(enabled, Mapping):
        return []
    roots = {os.path.normpath(r) for r in project_roots}
    out: set[tuple[str, str]] = set()
    for pid, rec in _records(installed):
        path, scope = rec.get("installPath"), rec.get("scope")
        # Unlike os.path.isabs before Python 3.13, reject Windows paths rooted only on the current drive.
        if enabled.get(pid) is not True or not isinstance(path, str) or not PurePath(path).is_absolute():
            continue
        project = rec.get("projectPath")
        if scope in GLOBAL_PLUGIN_SCOPES or (scope in PROJECT_PLUGIN_SCOPES and isinstance(project, str)
                                             and os.path.normpath(project) in roots):
            out.add((pid, os.path.join(path, CLAUDE_PLUGIN_SKILLS_REL)))
    return sorted(out)


@dataclass(frozen=True)
class UserSkillDuplicate:
    """A Host reading the same Skills from a project directory and a user-level directory."""

    host: str
    project_dir: str
    user_dir: str
    skills: tuple[str, ...]


def user_duplicate_skill_sources(hosts: Iterable[str], project_present: Mapping[str, Iterable[str]],
                                 user_present: Sequence[tuple[str, str, Iterable[str]]],
                                 read_dirs: Mapping[str, Sequence[str]]) -> list[UserSkillDuplicate]:
    """Pure check behind `doctor`'s user-level `DUPLICATE_SKILL_SOURCE` (Story 8.11). `project_present`: project
    directory -> Skill names there; `user_present`: (Host, user-level directory, Skill names). One entry per
    (Host, project directory, user directory) sharing Skill names."""
    selected = set(hosts)
    out: list[UserSkillDuplicate] = []
    for host, user_dir, names in user_present:
        if host not in selected:
            continue
        user_names = set(names)
        for proj in read_dirs.get(host, ()):
            common = tuple(sorted(user_names & set(project_present.get(proj, ()))))
            if common:
                out.append(UserSkillDuplicate(host, proj, user_dir, common))
    return out
