"""Story 8.11 (NFR-3): every test runs with an empty temporary home, so no test reads the user's real Host profiles.

`doctor` reads user-level Skill folders and Claude Code plugin records (`~/.claude`, `~/.agents/skills`,
`~/.gemini/...`). The autouse fixture in `conftest.py` points `HOME` (and `USERPROFILE`), `CLAUDE_CONFIG_DIR` and
`CODEX_HOME` at a new empty folder and removes the other Host profile overrides. Playwright keeps finding its
browsers: the browser cache under the real home is passed on through `PLAYWRIGHT_BROWSERS_PATH`, read-only.
Standard library only (the audit-regression-proof job loads `conftest.py` under the baseline interpreter).
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

# Host profile variables removed so a child or in-process CLI falls back to the temporary home.
CLEARED_ENV = ("CLAUDE_CODE_PLUGIN_CACHE_DIR", "GEMINI_CLI_HOME", "XDG_CONFIG_HOME", "XDG_DATA_HOME")
PLAYWRIGHT_ENV = "PLAYWRIGHT_BROWSERS_PATH"
# Playwright's default browser cache per platform, relative to the home directory (playwright.dev/python/docs/browsers).
_PLAYWRIGHT_CACHE_REL = {"darwin": "Library/Caches/ms-playwright", "linux": ".cache/ms-playwright"}


def _playwright_cache(real_home: str) -> str | None:
    if sys.platform == "win32":
        local = os.environ.get("LOCALAPPDATA")
        path = Path(local) / "ms-playwright" if local else None
    else:
        rel = _PLAYWRIGHT_CACHE_REL.get(sys.platform)
        path = Path(real_home) / rel if rel else None
    return str(path) if path is not None and path.is_dir() else None


def isolate_home(monkeypatch: pytest.MonkeyPatch, home: Path) -> None:
    """Point every Host profile location at `home` (an empty temporary folder)."""
    real_home = os.path.expanduser("~")
    if PLAYWRIGHT_ENV not in os.environ:
        cache = _playwright_cache(real_home)
        if cache is not None:
            monkeypatch.setenv(PLAYWRIGHT_ENV, cache)
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(home / ".claude"))
    monkeypatch.setenv("CODEX_HOME", str(home / ".codex"))
    for name in CLEARED_ENV:
        monkeypatch.delenv(name, raising=False)
