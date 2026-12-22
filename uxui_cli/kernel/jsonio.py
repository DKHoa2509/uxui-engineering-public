"""UTF-8 text/JSON I/O (fail-closed parsing), atomic writes (temp file + fsync + rename + directory fsync) and
SHA-256 helpers."""
from __future__ import annotations

import hashlib
import json
import os
import stat
import uuid
from pathlib import Path
from typing import Any

from .errors import InvalidError


def read_text(path: Path) -> str:
    return Path(path).read_text(encoding="utf-8")


def _atomic_target(path: Path) -> Path:
    # Writing through a symlink keeps alpha.1 semantics (open() followed it): replace its target.
    return path.resolve() if path.is_symlink() else path


def write_text(path: Path, text: str, *, newline: str = "\n") -> None:
    """Write UTF-8 text atomically: temp file in the same directory, fsync, then os.replace."""
    p = _atomic_target(Path(path))
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.parent / f".{p.name}.{uuid.uuid4().hex}.tmp"
    try:
        with tmp.open("x", encoding="utf-8", newline=newline) as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        if p.exists():
            os.chmod(tmp, stat.S_IMODE(p.stat().st_mode))
        os.replace(tmp, p)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise
    fsync_dir(p.parent)


def fsync_dir(directory: Path) -> None:
    """Flush a directory entry change (rename, unlink) to disk (Story 2.7, AD-7). POSIX only: Windows cannot open
    a directory for fsync, and NTFS journals the rename itself."""
    if os.name == "nt":
        return
    fd = os.open(directory, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _unique_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for k, v in pairs:
        if k in out:
            raise InvalidError(f"Duplicate JSON key: {k}", reason_code="DUPLICATE_JSON_KEY")
        out[k] = v
    return out


def parse_json(text: str) -> Any:
    def _bad(val: str) -> None:
        raise InvalidError(f"Invalid JSON number constant: {val}", reason_code="INVALID_JSON")

    try:
        return json.loads(text, object_pairs_hook=_unique_pairs, parse_constant=_bad)
    except json.JSONDecodeError as e:
        raise InvalidError(f"Malformed JSON: {e}", reason_code="INVALID_JSON") from e


def load_json(path: Path, *, rel: str | None = None) -> Any:
    """Parse the JSON file at `path`; an error names the file: `rel` (project-relative, also in the error's `paths`)
    when the caller knows it, else `path`."""
    name, paths = (rel, [rel]) if rel is not None else (str(path), None)
    try:
        return parse_json(read_text(path))
    except UnicodeDecodeError as e:
        raise InvalidError(f"{name}: not UTF-8 text ({e.reason} at byte {e.start})", reason_code="INVALID_JSON",
                           paths=paths) from e
    except InvalidError as e:
        raise InvalidError(f"{name}: {e}", reason_code=e.reason_code, paths=paths) from e


def dump_json(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False) + "\n"


def write_json(path: Path, obj: Any) -> None:
    write_text(path, dump_json(obj))


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(Path(path).read_bytes())


def _source_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for k, v in pairs:
        if k in out:
            raise InvalidError(f"Duplicate JSON key: {k}", reason_code="DUPLICATE_JSON_KEY")
        out[k] = v
    return out


def parse_source_json(text: str) -> Any:
    """Fail-closed parse of a Framework source file (tokens, rules) with alpha.1 error text (Story 1.2b).

    Messages match `tools/common.py:parse` verbatim; the error class is `InvalidError`.
    """

    def _bad(val: str) -> None:
        raise InvalidError(f"Invalid JSON number: {val}", reason_code="INVALID_JSON")

    try:
        return json.loads(text, object_pairs_hook=_source_pairs, parse_constant=_bad)
    except json.JSONDecodeError as e:
        raise InvalidError(str(e), reason_code="INVALID_JSON") from e


def load_source_json(path: Path) -> Any:
    return parse_source_json(read_text(path))
