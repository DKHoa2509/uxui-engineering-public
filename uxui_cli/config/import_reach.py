"""Framework test/story files that product code imports (Story 6.2; FR-22; AD-9, AD-10; PRD §3).

A file matching the Framework test/story globs (`FRAMEWORK_TEST_STORY_GLOBS`) is not File UI by default, but it is
File UI when a file outside those globs imports it statically, directly or transitively through other files inside
the globs (`import`, `export … from`, `import()` / `require()` with a static string, `tsconfig` `paths`/`baseUrl`
aliases). Pure: the caller gives the import graph with every specifier already resolved to a project-relative POSIX
path; this module only walks it. Building the graph (parser + resolution) is the engine's job.
"""
from __future__ import annotations

import functools
from collections.abc import Iterable, Mapping

from .defaults import FRAMEWORK_TEST_STORY_GLOBS
from .globs import any_glob_matches
from .scopes import PATH_MEMO_SIZE

# Import graph: project-relative POSIX path -> the project paths it imports statically (resolved).
ImportGraph = Mapping[str, Iterable[str]]


@functools.lru_cache(maxsize=PATH_MEMO_SIZE)  # pure; asked for every project path several times per run
def in_framework_globs(rel: str) -> bool:
    return any_glob_matches(rel, FRAMEWORK_TEST_STORY_GLOBS)


def imported_framework_files(imports: ImportGraph) -> frozenset[str]:
    """Files inside the Framework test/story globs reachable from a file outside them (see the module text)."""
    reached: set[str] = set()
    stack = [target for source, targets in imports.items() if not in_framework_globs(source) for target in targets]
    while stack:
        rel = stack.pop()
        if rel in reached or not in_framework_globs(rel):
            continue  # a product file is a start node already; its own imports were queued from `imports`
        reached.add(rel)
        stack.extend(imports.get(rel, ()))
    return frozenset(reached)
