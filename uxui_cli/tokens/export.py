"""`tokens export` content (Story 6.8; FR-23; AD-6, AD-14, AD-15): output files per format, and the token-file test.

`export_files` is pure: a `TokenSet`, a format and the project-relative output directory give the file set (path ->
text). `cli` hands it to the `lifecycle` planner (AD-6); `tools/build_tokens.py` writes the Framework's sample
outputs with it. `is_framework_token_file` decides from trusted data only whether bytes at a path are a Framework
token file (Story 6.9b exempts those from `raw-literal-sweep`): `.uxui/managed-files.json` never proves it.
Story 6.8 follow-up: `cli` binds `runtime_export_variants` (rollback re-renders the exports from the Backup slot's
Runtime, in their own preset) and `runtime_export_hashes` (recovery's only proof for an export file) to a Runtime tree `lifecycle` names.
"""
from __future__ import annotations

from pathlib import Path, PurePosixPath
from typing import Callable

from ..frameworkdata import (
    TOKEN_EXPORT_FILE_NAMES,
    TOKEN_EXPORT_FORMATS,
    OpenedRuntime,
    lock_tokens_exports,
    runtime_member_rel,
)
from ..kernel import InvalidError, comment_marker_line, sha256_bytes
from .export_set import RUNTIME_TOKEN_DIR, TokenSet, token_set_from_dir, token_set_from_runtime
from .presets import preset_names
from .tailwind import render_tailwind_v3, render_tailwind_v4
from .ts_module import render_ts

# Generator named in the marker line of a Consumer repo export (AD-15 marker wording).
EXPORT_GENERATOR = "uxui tokens export"
_RENDERERS: dict[str, Callable[[TokenSet, str], str]] = {
    "tailwind-v3": render_tailwind_v3,
    "tailwind-v4": render_tailwind_v4,
    "ts": render_ts,
}


def export_file_rel(fmt: str, out_dir: str) -> str:
    """Project-relative path of the file `fmt` writes into `out_dir` (`""` or `.` = the project root)."""
    if fmt not in TOKEN_EXPORT_FILE_NAMES:
        raise InvalidError(f"Unknown token export format {fmt!r}; use one of {', '.join(TOKEN_EXPORT_FORMATS)}")
    name = TOKEN_EXPORT_FILE_NAMES[fmt]
    base = PurePosixPath(out_dir).as_posix() if out_dir else "."
    return name if base == "." else f"{base}/{name}"


def export_files(tokens: TokenSet, fmt: str, out_dir: str, *, generator: str = EXPORT_GENERATOR) -> dict[str, str]:
    """Output file set of format `fmt` written into `out_dir`: project-relative path -> text (LF, UTF-8)."""
    rel = export_file_rel(fmt, out_dir)
    marker = comment_marker_line(generator, PurePosixPath(rel).suffix)
    return {rel: _RENDERERS[fmt](tokens, marker)}


def runtime_export_variants(runtime_dir: Path) -> dict[str, dict[str, str]]:
    """format -> visual preset -> export text of the Runtime tree `runtime_dir` (the text is the same in any output
    directory)."""
    td = Path(runtime_dir) / RUNTIME_TOKEN_DIR
    out: dict[str, dict[str, str]] = {fmt: {} for fmt in TOKEN_EXPORT_FORMATS}
    for preset in preset_names(td):
        token_set = token_set_from_dir(td, preset=preset)
        for fmt in TOKEN_EXPORT_FORMATS:
            ((_, out[fmt][preset]),) = export_files(token_set, fmt, ".").items()
    return out


def runtime_export_hashes(runtime_dir: Path) -> frozenset[str]:
    """SHA-256 of every format's export rendered from the Runtime tree `runtime_dir` across all verified presets."""
    return frozenset(sha256_bytes(text.encode("utf-8")) for by_preset in runtime_export_variants(runtime_dir).values()
                     for text in by_preset.values())


def sample_exports(token_dir: Path, out_dir: str, generator: str) -> dict[str, str]:
    """Every format's export of the token directory `token_dir` (the Framework's AD-15 samples)."""
    token_set = token_set_from_dir(token_dir)
    return {rel: text for fmt in TOKEN_EXPORT_FORMATS for rel, text in export_files(token_set, fmt, out_dir,
                                                                                     generator=generator).items()}


def is_framework_token_file(rel: str, data: bytes, runtime: OpenedRuntime, tokens: TokenSet | None = None) -> bool:
    """Whether `data` at project-relative `rel` is a Framework token file of the pinned `runtime`.

    True only when (a) the project has a trusted Lock (`runtime.lock`; `open_runtime` refused every other) and `rel`
    is a token file of its Runtime under `vendor/rulebook/` whose bytes equal the verified Runtime bytes, or (b) the
    trusted Lock's `tokensExports` lists `rel` and `data` equals the export rebuilt in memory from `runtime`. A Lock
    without `tokensExports` lists nothing. The Ownership manifest is not an input: a hash there never proves it.
    `tokens`: the token set of `runtime` when the caller already has it (else it is read from `runtime`).
    """
    if runtime.lock is None:
        return False
    inner = runtime_member_rel(rel)
    if inner is not None:
        return inner.startswith(f"{RUNTIME_TOKEN_DIR}/") and runtime.has(inner) and runtime.read_bytes(inner) == data
    for fmt, path in lock_tokens_exports(runtime.lock).items():
        if path == rel:
            out_dir = str(PurePosixPath(rel).parent)
            if tokens is not None:
                built = export_files(tokens, fmt, out_dir)
                if built.get(rel, "").encode("utf-8") == data:
                    return True
            with runtime.materialized() as root:
                td = root / RUNTIME_TOKEN_DIR
                for preset in preset_names(td):
                    built = export_files(token_set_from_dir(td, preset=preset), fmt, out_dir)
                    if built.get(rel, "").encode("utf-8") == data:
                        return True
            return False
    return False
