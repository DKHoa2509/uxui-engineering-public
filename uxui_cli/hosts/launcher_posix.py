"""Story 8.6 (FR-28, AD-2): `bin/uxui` of the Claude Code plugin, a POSIX `sh` launcher rendered from
`CLI_RESOLUTION_ORDER`.

The launcher walks the order, resolves the real path of every candidate (symlinks included) and starts the first one
outside the project root and its git root (or under a git-ignored directory with no tracked file, like
`<project>/.venv/`). It never starts itself or another launcher (they carry `LAUNCHER_MARK`). When no step gives a
CLI it prints `CLI_NOT_RESOLVABLE` and the order on stderr and exits with `LAUNCHER_EXIT` (the exit code the Reason
code declares; not an Envelope, not `kernel.exit_code`).
"""
from __future__ import annotations

from .cli_resolution import (CLI_COMMAND, CLI_RESOLUTION_ORDER, STEP_ENV, STEP_PATH, STEP_USER_BIN, UXUI_BIN_ENV,
                             USER_BIN_PARTS, cli_resolution_text)
from .launcher_text import LAUNCHER_EXIT, LAUNCHER_MARK, LAUNCHER_MARK_SCAN_BYTES, not_resolvable_message

SHEBANG = "#!/bin/sh"

# One `sh` function per step of the order (`uxui_step_<step>`, `-` → `_`); each prints the real path it resolved.
_STEP_FUNCTIONS = {
    STEP_ENV: f'uxui_step_env() {{ [ -n "${{{UXUI_BIN_ENV}:-}}" ] || return 1; uxui_try "${UXUI_BIN_ENV}"; }}',
    STEP_PATH: f"""uxui_step_path() (
  [ -n "${{PATH:-}}" ] || exit 1
  set -f; IFS=:
  for d in $PATH; do
    IFS=$UXUI_IFS
    uxui_try "${{d:-.}}/{CLI_COMMAND}" && exit 0
  done
  exit 1
)""",
    STEP_USER_BIN: f'uxui_step_user_bin() {{ [ -n "${{HOME:-}}" ] || return 1; uxui_try "$HOME/{"/".join(USER_BIN_PARTS)}/{CLI_COMMAND}"; }}',
}

_BODY = r"""set -u
UXUI_LAUNCHER_MARK='@MARK@'
UXUI_IFS=$IFS
NL='
'

uxui_real() {
  p=$1
  case $p in /*) ;; *) p=$(pwd -P)/$p ;; esac
  n=0
  while [ -h "$p" ]; do
    n=$((n + 1)); [ "$n" -gt 64 ] && return 1
    t=$(readlink "$p") || return 1
    case $t in /*) p=$t ;; *) p=$(dirname "$p")/$t ;; esac
  done
  d=$(cd -P "$(dirname "$p")" 2>/dev/null && pwd -P) || return 1
  b=$(basename "$p")
  case $d in /) printf '/%s\n' "$b" ;; *) printf '%s/%s\n' "$d" "$b" ;; esac
}

# git with every GIT_* variable removed (as kernel.git does), never a shell string.
uxui_git() (
  for v in $(env | sed -n 's/^\(GIT_[A-Za-z0-9_]*\)=.*/\1/p'); do unset "$v"; done
  exec git "$@" 2>/dev/null
)

uxui_under() {
  case $2 in /) return 0 ;; esac
  case $1 in "$2"|"$2"/*) return 0 ;; esac
  return 1
}

# Nearest directory up from $1 with design.config.json, .uxui/lock.json or .git (kernel.find_repo_root), else $1.
uxui_project_root() {
  d=$1
  while :; do
    if [ -f "$d/design.config.json" ] || [ -f "$d/.uxui/lock.json" ] || [ -e "$d/.git" ] || [ -h "$d/.git" ]; then
      printf '%s\n' "$d"; return 0
    fi
    [ "$d" = / ] && break
    d=$(dirname "$d")
  done
  printf '%s\n' "$1"
}

# Every root a CLI may not sit in: the project root, the nearest .git holder and the git work tree root.
UXUI_ROOTS=
UXUI_GIT_ROOTS=
uxui_add_roots() {
  [ -d "$1" ] || return 0
  start=$(cd -P "$1" && pwd -P) || return 0
  proj=$(uxui_project_root "$start")
  UXUI_ROOTS="$UXUI_ROOTS$proj$NL"
  m=$proj
  while :; do
    if [ -e "$m/.git" ] || [ -h "$m/.git" ]; then
      UXUI_ROOTS="$UXUI_ROOTS$m$NL"
      top=$(uxui_git -C "$proj" rev-parse --show-toplevel) && [ -n "$top" ] && top=$(cd -P "$top" && pwd -P) &&
        UXUI_ROOTS="$UXUI_ROOTS$top$NL" && UXUI_GIT_ROOTS="$UXUI_GIT_ROOTS$top$NL"
      break
    fi
    [ "$m" = / ] && break
    m=$(dirname "$m")
  done
}
uxui_add_roots "$(pwd -P)"
[ -n "${CLAUDE_PROJECT_DIR:-}" ] && uxui_add_roots "$CLAUDE_PROJECT_DIR"

# 0 when $2 lies under a directory a tracked .gitignore of git root $1 ignores and no file under it is tracked.
uxui_ignored_ok() (
  rel=${2#"$1"/}
  dirs=$(dirname "$rel")
  [ "$dirs" = . ] && exit 1
  acc=
  set -f; IFS=/
  for part in $dirs; do
    IFS=$UXUI_IFS
    acc=${acc:+$acc/}$part
    out=$(printf '%s/\000' "$acc" | uxui_git -C "$1" check-ignore -v -z --stdin | tr '\000' '\n')
    src=$(printf '%s\n' "$out" | sed -n 1p)
    pat=$(printf '%s\n' "$out" | sed -n 3p)
    [ -n "$src" ] || continue
    case $pat in '!'*) continue ;; esac
    case $src in .gitignore|*/.gitignore) ;; *) exit 1 ;; esac
    tracked_src=$(uxui_git -C "$1" --literal-pathspecs ls-files --cached -- "$src") || exit 1
    [ -n "$tracked_src" ] || exit 1
    tracked=$(uxui_git -C "$1" --literal-pathspecs ls-files --cached -- "$acc/") || exit 1
    [ -z "$tracked" ] && exit 0
    exit 1
  done
  exit 1
)

uxui_allowed() (
  inside=1
  IFS=$NL
  for root in $UXUI_ROOTS; do uxui_under "$1" "$root" && inside=0; done
  [ "$inside" = 1 ] && exit 0
  for g in $UXUI_GIT_ROOTS; do uxui_under "$1" "$g" && uxui_ignored_ok "$g" "$1" && exit 0; done
  exit 1
)

UXUI_SELF=$(uxui_real "$0")

# Print the real path of candidate $1 and return 0 when it may be started; never starts it.
uxui_try() {
  [ -f "$1" ] && [ -x "$1" ] || return 1
  r=$(uxui_real "$1") || return 1
  [ -f "$r" ] && [ -x "$r" ] || return 1
  [ "$r" = "$UXUI_SELF" ] && return 1
  head -c @SCAN@ "$r" 2>/dev/null | grep -q "$UXUI_LAUNCHER_MARK" && return 1
  if ! uxui_allowed "$r"; then
    printf 'uxui launcher: skipped %s (real path %s): inside the project or its git root (CLI_NOT_RESOLVABLE inside-project)\n' "$1" "$r" >&2
    return 1
  fi
  printf '%s\n' "$r"
}

@STEPS@

for uxui_step in @ORDER@; do
  UXUI_RESOLVED=$("uxui_step_$uxui_step") && [ -n "$UXUI_RESOLVED" ] && exec "$UXUI_RESOLVED" "$@"
done
printf '%s\n' '@MESSAGE@' >&2
exit @EXIT@
"""


def render_posix_launcher(marker_line: str) -> str:
    """Text of `bin/uxui`: shebang, generated-file marker (`#` comment, line 2), header, body."""
    header = [SHEBANG, marker_line,
              f"# uxui launcher of the UXUI Engineering Claude Code plugin ({LAUNCHER_MARK}). Story 8.6 (FR-28, AD-2).",
              f"# Resolution order: {cli_resolution_text()}.",
              "# A candidate whose real path lies inside the project root or its git root is skipped and never started,",
              "# unless it lies under a directory a tracked .gitignore ignores and no file under it is tracked.",
              f"# No CLI: CLI_NOT_RESOLVABLE on stderr, exit {LAUNCHER_EXIT}. Never starts itself or another launcher."]
    body = (_BODY.replace("@MARK@", LAUNCHER_MARK)
            .replace("@STEPS@", "\n\n".join(_STEP_FUNCTIONS[s.step] for s in CLI_RESOLUTION_ORDER))
            .replace("@ORDER@", " ".join(s.step.replace("-", "_") for s in CLI_RESOLUTION_ORDER))
            .replace("@MESSAGE@", not_resolvable_message().replace("'", "'\\''"))
            .replace("@EXIT@", str(LAUNCHER_EXIT)).replace("@SCAN@", str(LAUNCHER_MARK_SCAN_BYTES)))
    return "\n".join(header) + "\n" + body
