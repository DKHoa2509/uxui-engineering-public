"""Suffix lists of consumer verify (moved out of `consumer_scan.py` by Story 3.5 so `scope` reads the same lists).

Suffixes are compared lower-case (PRD §3). Review H-3 (AD-9): the File UI list and the Source adapter table are the
Framework's, in the `config` defaults module; this module only derives the views `verify` reads.
Story 6.2 (FR-21): `.ts` is no longer listed as unsupported (PRD §3: `.ts`/`.js` are not File UI), `.htm` is read by
the HTML adapter, and a File UI is `UNSUPPORTED` when no Source adapter its App scope enables reads its suffix.
"""
from __future__ import annotations

from pathlib import PurePosixPath

from ..config import (JSX_SOURCE_ADAPTER, SOURCE_ADAPTER_SUFFIXES, SWEEP_CONFIG_NAME_PREFIXES, SWEEP_SUFFIXES,
                      UI_FILE_SUFFIXES)

CSS_EXT = ".css"
HTML_EXT = ".html"
HTM_EXT = ".htm"
HTML_EXTS = (HTML_EXT, HTM_EXT)
# Suffixes some Source adapter of this install reads.
ADAPTER_EXT = frozenset(s for suffixes in SOURCE_ADAPTER_SUFFIXES.values() for s in suffixes)
# Story 6.3 (AD-11): suffixes the JSX/TSX Source adapter reads in a verify run (grammar `tsx`); `.ts`/`.mts`/`.cts`
# (grammar `typescript`, `TS_EXT`) are read for class strings only (Story 6.4).
JSX_EXT = SOURCE_ADAPTER_SUFFIXES[JSX_SOURCE_ADAPTER]
# File UI no Source adapter of this install reads (`UNSUPPORTED` whatever `adapters` says): `.vue`, `.astro` ...
UNSUPPORTED_EXT = UI_FILE_SUFFIXES - ADAPTER_EXT
# Not File UI (PRD §3) but read by the JSX/TSX adapter when the App scope enables it.
JS_EXT = (".js", ".mjs", ".cjs")
# Story 6.4: not File UI; read by the JSX/TSX adapter (grammar `typescript`) for their class strings (`cva()` in
# `button.variants.ts`) when the App scope enables that adapter, and counted apart (`tsFilesScanned`).
TS_EXT = (".ts", ".mts", ".cts")
# Story 3.5 (AD-13): suffixes of a File UI. Story 6.9b: a changed file is in the Scope file of a `changed`/`staged`
# run when it is File UI or swept by `raw-literal-sweep` (`is_swept`: `.js`/`.ts` alone included).
UI_SUFFIXES = frozenset(UI_FILE_SUFFIXES)


def is_swept(rel: str) -> bool:
    """Story 6.9b (AD-10): `rel` has a sweep suffix or is a Tailwind/PostCSS config file (`config` defaults)."""
    path = PurePosixPath(rel)
    return path.suffix.lower() in SWEEP_SUFFIXES or path.name.lower().startswith(SWEEP_CONFIG_NAME_PREFIXES)
