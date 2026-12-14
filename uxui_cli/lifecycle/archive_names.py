"""Release artifact member names (Story 2.11; FR-7, FR-9; LC-14, LC-16): checked before any file is extracted.

A name must be writable the same way on Linux, macOS and Windows, so a Release artifact installs the same tree
everywhere: no Windows reserved device name, no character Windows forbids (`:` also opens an NTFS alternate data
stream), no component ending with a dot or a space (Windows drops them). Two members whose paths are equal after
Unicode NFC normalization and casefolding would land on one file of a case-insensitive or normalizing file system
(`ARCHIVE_DUPLICATE_CASEFOLD`, alpha.1 code); a member that is a file where another member needs a directory
would make extraction fail half-way (`ARCHIVE_PATH_CONFLICT`).
"""
from __future__ import annotations

import unicodedata

from ..kernel import ConflictError

# Windows device names, reserved with or without an extension (`aux.md`) and in any case.
WINDOWS_RESERVED_NAMES = frozenset(
    {"CON", "PRN", "AUX", "NUL", "CONIN$", "CONOUT$"}
    | {f"{dev}{n}" for dev in ("COM", "LPT") for n in (*"123456789", "¹", "²", "³")}
)
# Characters Windows forbids in a file name; `:` is also the NTFS alternate data stream separator.
FORBIDDEN_NAME_CHARS = frozenset('<>:"|?*')
# Characters below this code point are control characters, forbidden in Windows file names.
FIRST_PRINTABLE_CODE_POINT = 0x20
# Windows strips these from the end of a name component, so `trail.` and `trail` would be one file.
FORBIDDEN_TRAILING_CHARS = (".", " ")
# Path components that never name a member (empty, current or parent directory).
NON_NAME_COMPONENTS = frozenset({"", ".", ".."})

UNSAFE_NAME_CODE = "ARCHIVE_UNSAFE_NAME"
PATH_CONFLICT_CODE = "ARCHIVE_PATH_CONFLICT"
DUPLICATE_CODE = "ARCHIVE_DUPLICATE_CASEFOLD"
TRAVERSAL_CODE = "ARCHIVE_PATH_TRAVERSAL"


def member_parts(name: str) -> tuple[str, ...]:
    """POSIX components of a ZIP member name; a directory member's trailing `/` is dropped.

    Raises `ARCHIVE_PATH_TRAVERSAL` for an absolute, home-relative or backslash name and for an empty, `.` or `..`
    component (alpha.1 L-05 checks, split on `/` only so a Windows drive letter is never parsed out of a name).
    """
    if not name or "\\" in name or name.startswith(("/", "~")):
        raise ConflictError(f"Unsafe archive member path: {name}", reason_code=TRAVERSAL_CODE)
    parts = tuple(name[:-1].split("/") if name.endswith("/") else name.split("/"))
    if any(p in NON_NAME_COMPONENTS for p in parts):
        raise ConflictError(f"Path traversal in archive member: {name}", reason_code=TRAVERSAL_CODE)
    return parts


def unsafe_component_reason(part: str) -> str | None:
    """Why `part` cannot be a file or directory name on every OS, or None when it can."""
    if part.split(".", 1)[0].rstrip(" ").upper() in WINDOWS_RESERVED_NAMES:
        return "Windows reserved device name"
    bad = sorted({c for c in part if c in FORBIDDEN_NAME_CHARS or ord(c) < FIRST_PRINTABLE_CODE_POINT})
    if bad:
        return f"forbidden characters {bad!r}"
    if part.endswith(FORBIDDEN_TRAILING_CHARS):
        return "ends with a dot or a space"
    return None


def check_member_name(name: str, parts: tuple[str, ...]) -> None:
    for part in parts:
        why = unsafe_component_reason(part)
        if why is not None:
            raise ConflictError(f"Unsafe archive member name ({why}): {name}", reason_code=UNSAFE_NAME_CODE)


def fold_key(parts: tuple[str, ...]) -> str:
    """Comparison key of a member path: NFC, then casefold (NFC again: casefolding can denormalize)."""
    return unicodedata.normalize("NFC", unicodedata.normalize("NFC", "/".join(parts)).casefold())


class MemberIndex:
    """Folded keys of the members seen so far: duplicates at once, file/directory conflicts at the end."""

    def __init__(self) -> None:
        self._files: dict[str, str] = {}
        self._dirs: dict[str, str] = {}
        self._parents: dict[str, str] = {}

    def add(self, name: str, parts: tuple[str, ...], *, is_dir: bool) -> None:
        key = fold_key(parts)
        same_kind = self._dirs if is_dir else self._files
        if key in same_kind:
            raise ConflictError(f"Duplicate casefold archive member: {name} (also {same_kind[key]})",
                                reason_code=DUPLICATE_CODE)
        same_kind[key] = name
        for depth in range(1, len(parts)):
            self._parents.setdefault(fold_key(parts[:depth]), name)

    def check_conflicts(self) -> None:
        """A file member whose folded path is also a directory (explicit, or the parent of another member)."""
        for key, file_name in sorted(self._files.items()):
            other = self._dirs.get(key) or self._parents.get(key)
            if other is not None:
                raise ConflictError(f"Archive member {file_name} is a file, but {other} needs it to be a directory",
                                    reason_code=PATH_CONFLICT_CODE)
