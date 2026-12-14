"""Gemini CLI extension spec: manifest keys and the TOML command files (Story 8.9; FR-29; AD-15, AD-16; SA-15).

Source: https://geminicli.com/docs/extensions/reference/ (read 2026-12-13). `gemini-extension.json` documents only
the keys of `GEMINI_MANIFEST_KEYS`; Gemini CLI finds `commands/` and `skills/` by folder name, so the manifest has no
`skills`, `commands` or `runtimeApiRange` key. A command file `commands/<group>/<name>.toml` is `/<group>:<name>`;
`prompt` (string) is required, `description` (string) optional (https://geminicli.com/docs/cli/custom-commands/).
The checks are pure (texts and the Workflow contract in, error strings out; empty = clean); `gemini_adapter_errors`
reads the adapter folder of a Framework checkout and calls them.
"""
from __future__ import annotations

import json
import tomllib
from collections.abc import Mapping
from pathlib import Path
from typing import Any

# Every top-level key the Gemini CLI extension reference documents, in its order.
GEMINI_MANIFEST_KEYS = ("name", "version", "description", "migratedTo", "mcpServers", "contextFileName",
                        "excludeTools", "plan", "settings", "themes")
# Keys a manifest must carry (the reference: `name` identifies the extension, `version` is its version).
GEMINI_REQUIRED_KEYS = ("name", "version")
# Command group folder: `commands/uxui/<name>.toml` is `/uxui:<name>`.
GEMINI_COMMAND_GROUP = "uxui"
# Prefix every Skill name carries; the command name is the Skill name without it (`uxui-audit` -> `/uxui:audit`).
SKILL_NAME_PREFIX = "uxui-"
GEMINI_COMMAND_REQUIRED = ("prompt",)
GEMINI_COMMAND_KEYS = ("prompt", "description")
TOML_SUFFIX = ".toml"
# The Gemini CLI Host adapter under the Framework root, and its manifest file name.
GEMINI_ADAPTER_REL = "adapters/gemini"
GEMINI_MANIFEST_FILE = "gemini-extension.json"


def gemini_command_name(skill_name: str) -> str:
    """Command file stem of a Skill (`uxui-audit` -> `audit`)."""
    return skill_name[len(SKILL_NAME_PREFIX):] if skill_name.startswith(SKILL_NAME_PREFIX) else skill_name


def user_invocable_skills(contract: Mapping[str, Any]) -> list[str]:
    """Skills the user can call (`userInvocable: true` in the Workflow contract), in contract order."""
    return [s["name"] for s in contract["skills"] if s.get("userInvocable") is True]


def gemini_manifest_errors(manifest: Any) -> list[str]:
    """Keys outside the reference, a missing required key, or a non-string `name` / `version` / `description`."""
    if not isinstance(manifest, dict):
        return ["gemini-extension.json: not a JSON object"]
    errors = [f"gemini-extension.json: key {k!r} is not in the Gemini CLI extension reference"
              for k in sorted(set(manifest) - set(GEMINI_MANIFEST_KEYS))]
    errors += [f"gemini-extension.json: missing {k!r}" for k in GEMINI_REQUIRED_KEYS if k not in manifest]
    errors += [f"gemini-extension.json: {k!r} is not a string" for k in ("name", "version", "description")
               if k in manifest and not isinstance(manifest[k], str)]
    return errors


def _command_errors(rel: str, text: str) -> list[str]:
    try:
        doc = tomllib.loads(text)
    except tomllib.TOMLDecodeError as e:
        return [f"{rel}: not valid TOML ({e})"]
    errors = [f"{rel}: missing {k!r}" for k in GEMINI_COMMAND_REQUIRED if k not in doc]
    errors += [f"{rel}: key {k!r} is not a command field" for k in sorted(set(doc) - set(GEMINI_COMMAND_KEYS))]
    errors += [f"{rel}: {k!r} is not a string" for k in GEMINI_COMMAND_KEYS if k in doc and not isinstance(doc[k], str)]
    return errors


def gemini_command_errors(command_files: Mapping[str, str], contract: Mapping[str, Any]) -> list[str]:
    """`command_files`: file name under `commands/uxui/` -> TOML text. Exactly one file per user-invocable Skill."""
    expected = {gemini_command_name(n) + TOML_SUFFIX: n for n in user_invocable_skills(contract)}
    errors = [f"commands/{GEMINI_COMMAND_GROUP}/: no command for user-invocable Skill {expected[f]} ({f})"
              for f in sorted(set(expected) - set(command_files))]
    errors += [f"commands/{GEMINI_COMMAND_GROUP}/{f}: no user-invocable Skill of that name"
               for f in sorted(set(command_files) - set(expected))]
    for name in sorted(set(command_files) & set(expected)):
        errors += _command_errors(f"commands/{GEMINI_COMMAND_GROUP}/{name}", command_files[name])
    return errors


def gemini_adapter_errors(root: Path, contract: Mapping[str, Any]) -> list[str]:
    """Spec errors of `<root>/adapters/gemini/` (read-only): manifest keys and the command files."""
    adapter = Path(root) / GEMINI_ADAPTER_REL
    manifest = json.loads((adapter / GEMINI_MANIFEST_FILE).read_text(encoding="utf-8"))
    commands_dir = adapter / "commands" / GEMINI_COMMAND_GROUP
    commands = ({p.name: p.read_text(encoding="utf-8") for p in sorted(commands_dir.iterdir()) if p.is_file()}
                if commands_dir.is_dir() else {})
    return gemini_manifest_errors(manifest) + gemini_command_errors(commands, contract)
