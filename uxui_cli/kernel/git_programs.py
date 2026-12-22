"""Programs a git config names, switched off for the calls that compare the work tree (AD-2, AD-5; alpha.9).

`git diff` and `git status` run the clean filter (`filter.<name>.clean`, `.process`) of a file whose size or time
differs from the index, and config-based hooks (`hook.<name>.event`, git 2.54) when they write a refreshed index.
Only the config knows the names, so `git.py` lists its keys (`LIST_KEYS_ARGS`, a call that starts nothing) and sets
each of these to the empty value: git then runs no program and compares the bytes as they are on disk. `required` is
emptied too (false), or git would fail because the filter did nothing.

Every config level counts, the user's own included: a user-level filter such as Git LFS reads the config of the
repository and can start what that names. The price: an unchanged file with a filter may be listed as changed when its
time differs from the index. A changed file is never left out: its bytes differ from the stored ones.
"""
from __future__ import annotations

import re

LIST_KEYS_ARGS = ("config", "--list", "--name-only", "-z")
EMPTY_VARIABLE = "UXUI_EMPTY"  # an environment variable `git.py` sets to "", for `--config-env`
# git prints section and variable in lower case; the name between them is any text without NUL or line feed.
_PROGRAM_KEY = re.compile(rb"filter\..*\.(?:clean|process|required)|hook\..*\.event")


def programs_off(keys: bytes) -> tuple[str, ...] | None:
    """git options that empty each program key of `keys` (output of `LIST_KEYS_ARGS`); None when a name is not UTF-8
    and so cannot be passed on safely: the caller then must not run its call."""
    found = dict.fromkeys(k for k in keys.split(b"\0") if _PROGRAM_KEY.fullmatch(k))
    try:
        names = [k.decode("utf-8") for k in found]
    except UnicodeDecodeError:
        return None
    # `-c` ends the key at its first `=`; `--config-env` (git 2.31) at the last one. An older git stops on the option.
    return tuple(part for name in names for part in
                 ((f"--config-env={name}={EMPTY_VARIABLE}",) if "=" in name else ("-c", f"{name}=")))
