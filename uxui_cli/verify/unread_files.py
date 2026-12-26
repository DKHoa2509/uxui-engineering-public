"""Files a run knows of but cannot read or place, added to the File UI the run leaves unchecked (`SCOPE_EXCLUDED`).

- `sparse-checkout`: a File UI or swept file of the index that a sparse checkout left out of the work tree (a template file,
  whose text would tell whether it is File UI, included);
- `unresolved-import`: a File UI of the Framework test/story globs that no import reaches, while an import through an
  alias nothing resolves may name it (`import_unresolved`): it may be product code, so it is not silently left out;
- of a narrow run, what changed and cannot be read (`scope.ScopeSelection.unread`), `submodule` included.
Such a run is never `PASS`; it is not refused either: the gap says what was not checked.
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from ..config import SPARSE_CHECKOUT, SUBMODULE, UNRESOLVED_IMPORT, is_template_candidate, is_ui_file
from .file_kinds import is_swept

if TYPE_CHECKING:
    from .run_selection import RunSelection


@dataclass(frozen=True)
class Unread:
    sparse: frozenset[str] = frozenset()
    unresolved_imports: frozenset[str] = frozenset()
    changed: Mapping[str, tuple[str, ...]] = field(default_factory=dict)


def add_unread(run: RunSelection, unread: Unread) -> None:
    """Put the files of `unread` in `run.uncovered`, each path under one detail code only."""
    listed = {rel for paths in run.uncovered.values() for rel in paths}
    sparse = {rel for rel in unread.sparse | set(unread.changed.get(SPARSE_CHECKOUT, ()))
              if (is_ui_file(rel) or is_swept(rel) or is_template_candidate(rel)) and not run.framework_hidden(rel) and not run.place(rel).runtime}
    imports = {rel for rel in unread.unresolved_imports
               if is_ui_file(rel) and run.framework_hidden(rel) and run.place(rel).checked}
    for code, found in ((SPARSE_CHECKOUT, sparse), (UNRESOLVED_IMPORT, imports),
                        (SUBMODULE, set(unread.changed.get(SUBMODULE, ())))):
        if found - listed:
            run.uncovered[code] = sorted({*run.uncovered.get(code, []), *(found - listed)})
