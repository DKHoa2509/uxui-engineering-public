"""The candidate set of `raw-literal-sweep` (Story 6.9b; AD-10, AD-13): every git-listed text file with a sweep
suffix (`project_files.project_listing`: tracked, untracked not ignored; without git the walk of Story 5.2), whatever
`sourceRoots`, `inScope`, `excludeGlobs` or `generatedRoots` say. Left out only: Framework test/story glob files no
file outside the globs imports (Story 6.2; with the import graph unknown, the run's `NOT_RUN` files), `vendor/rulebook/`
with a trusted Lock, and (at read time, `scan.py`)
Framework token files (`tokens.is_framework_token_file`, Story 6.8). Sweeping never makes a file File UI.
"""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import PurePosixPath

from ...config import normalize_root
from ..file_kinds import is_swept
from ..run_selection import RunSelection

SUFFIX_GROUP = "suffix-"
APP_SCOPE_GROUP = "app-scope-"


@dataclass
class Candidates:
    owner: dict[str, str | None] = field(default_factory=dict)  # file -> App scope in scope reading it, or None
    listed: Sequence[str] = ()  # every file of the project

    def groups(self) -> dict[str, list[str]]:
        """Swept files by suffix and by App scope: an exception glob matching every file of one group is invalid."""
        out: dict[str, list[str]] = {}
        for rel, owner in self.owner.items():
            out.setdefault(SUFFIX_GROUP + PurePosixPath(rel).suffix.lower(), []).append(rel)
            if owner is not None:
                out.setdefault(APP_SCOPE_GROUP + owner, []).append(rel)
        return out

    def for_run(self, selected_scopes: Sequence[str]) -> dict[str, str | None]:
        """Files this run sweeps: shared ones (no App scope) and those of the App scopes it selected (`--app-scope`
        leaves out the files of the other App scopes in scope)."""
        return {rel: o for rel, o in self.owner.items() if o is None or o in selected_scopes}


def sweep_candidates(paths: Sequence[str], run: RunSelection) -> Candidates:
    out = Candidates(listed=paths)
    kept_unchecked = set(run.not_run)  # test/story files of an unknown import graph: `NOT_RUN` for every Check
    for rel in sorted({normalize_root(p) for p in paths}):
        if not is_swept(rel) or run.framework_hidden(rel) or rel in kept_unchecked:
            continue
        if run.place(rel).runtime:
            continue  # `vendor/rulebook/` under a trusted Lock: the Runtime, not project code
        out.owner[rel] = run.checking_scope(rel)
    return out
