"""Which template files of the project write HTML (alpha.13; PRD §3, AD-13): the one read before the File UI selection.

`config.template_ui_files` decides from the text; this module supplies it: the work tree through `safe_read`, or the index in a
`--scope staged` run. A file that is there but refused (a symlink, too large, no permission) counts as File UI, so it is listed
as not checked; a file gone from the work tree does not.
"""
from __future__ import annotations

import os
from collections.abc import Callable, Sequence
from pathlib import Path

from ..config import is_template_candidate, template_ui_files
from ..frameworkdata import in_project_runtime_dir
from .index_view import IndexView
from .safe_read import read_project_file
from .source_text import source_text

# A template is one page or a part of one; the same limit as the files `raw-literal-sweep` reads. Larger: listed unread.
TEMPLATE_MAX_FILE_BYTES = 4 * 1024 * 1024
_GONE = ""


def project_templates(root: Path, paths: Sequence[str], view: IndexView | None,
                      disk_name: Callable[[str], str] = str) -> frozenset[str]:
    """The template files of `paths` that are File UI (module text)."""
    candidates = [rel for rel in paths if is_template_candidate(rel) and not in_project_runtime_dir(rel)]
    if view is not None:
        view.prefetch(candidates)

    def read(rel: str) -> str | None:
        if view is not None and rel in view.entries:
            return view.entry_text(rel)
        disk = disk_name(rel)
        found = read_project_file(root, disk, TEMPLATE_MAX_FILE_BYTES)
        if found.data is not None:
            return source_text(found.data, "replace")
        return None if found.refused is not None or os.path.lexists(root / disk) else _GONE

    return template_ui_files(candidates, read)
