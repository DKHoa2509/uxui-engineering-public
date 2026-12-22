"""The resolved import graph of one project, kept between verify runs (perf of `changed`/`staged`).

Resolving every specifier of a large project (`import_resolve`) costs about a second per run. The result is a pure
function of its inputs: every project path (a specifier resolves only to a listed file), the alias configs and the
specifiers of each JS/TS file. `import_graph` hashes exactly those inputs into a key (`GRAPH_SCHEMA_VERSION` and the
CLI version included) and finds the graph here only when the stored key is the same; any other input is a miss.

One sealed document (`sealed`) per project root and source (`disk`/`index`) in the private verify cache directory,
overwritten by the next miss, so it never grows. A document of the wrong shape reads as missing.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ...kernel import VERSION
from .sealed import seal, unseal
from .store import CacheDir

GRAPH_SCHEMA_VERSION = "3"  # aliases: every `extends`, `references` and `package.json` `imports`
GRAPH_PREFIX = "import-graph-"
# Largest graph document read or written (~100 bytes per import edge); a larger graph is resolved in every run.
MAX_GRAPH_BYTES = 128 * 1024 * 1024
Graph = dict[str, tuple[str, ...]]


def _edges(value: Any) -> Graph | None:
    if not isinstance(value, list):
        return None
    out: Graph = {}
    for item in value:
        if not (isinstance(item, list) and len(item) == 2 and isinstance(item[0], str) and isinstance(item[1], list)
                and all(isinstance(t, str) for t in item[1])):
            return None
        out[item[0]] = tuple(item[1])
    return out


@dataclass(frozen=True)
class GraphMemo:
    cache: CacheDir
    name: str | None

    def get(self, key: str) -> Graph | None:
        if self.name is None:
            return None
        doc = unseal(self.cache.get_bytes(self.name, MAX_GRAPH_BYTES))
        if not isinstance(doc, dict) or set(doc) != {"key", "edges"} or doc["key"] != key:
            return None
        return _edges(doc["edges"])

    def put(self, key: str, graph: Graph) -> None:
        if self.name is None:
            return
        data = seal({"key": key, "edges": [[rel, list(targets)] for rel, targets in graph.items()]})
        if len(data) <= MAX_GRAPH_BYTES:
            self.cache.put_bytes(self.name, data)


def graph_key(parts: Any) -> str:
    """Key of the graph of the inputs `parts` (JSON-ready)."""
    return hashlib.sha256(json.dumps([VERSION, GRAPH_SCHEMA_VERSION, parts]).encode("utf-8")).hexdigest()


def open_graph_memo(cache: CacheDir, root: Path, source: str) -> GraphMemo:
    if not cache.on:
        return GraphMemo(cache, None)
    name = hashlib.sha256(json.dumps([VERSION, GRAPH_SCHEMA_VERSION, source, str(root)]).encode("utf-8")).hexdigest()
    return GraphMemo(cache, GRAPH_PREFIX + name)
