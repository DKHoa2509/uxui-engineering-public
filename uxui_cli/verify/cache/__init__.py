"""The verify cache (Story 6.10a; AD-21, AD-24): a private per-user directory of Source adapter facts as JSON,
the import specifiers of a project's JS/TS files (`specifiers`), its resolved import graph (`graph_memo`) and the
git blobs a staged run reads (`blobs`); Story 7.6a: what a run used of it (`tally`).
Internal to `verify`: `workers`, `scan_work` and tests import from here or through the `verify` barrel."""
from __future__ import annotations

from .blobs import BLOB_MAX_BYTES, BLOB_PREFIX, cached_blob, keep_blob
from .codec import CacheEntryInvalid, decode_facts, encode_facts
from .graph_memo import GraphMemo, graph_key, open_graph_memo
from .parser_versions import FACTS_PARSER_PACKAGES, facts_parser_versions
from .sealed import HASH_LEN, seal, unseal
from .specifiers import RACY_WINDOW_NS, SpecifierStore, open_specifiers
from .store import CACHE_DIR_PREFIX, MAX_ENTRY_BYTES, PRIVATE_MODE, WARN_PREFIX, CacheDir, open_cache
from .tally import CACHE_FIELD, CACHE_STATES, CacheTally, cache_field, cache_state  # Story 7.6a

__all__ = [
    "BLOB_PREFIX",
    "CACHE_FIELD",
    "CACHE_STATES",
    "CacheTally",
    "cache_field",
    "cache_state",
    "HASH_LEN",
    "RACY_WINDOW_NS",
    "CACHE_DIR_PREFIX",
    "CacheDir",
    "CacheEntryInvalid",
    "FACTS_PARSER_PACKAGES",
    "GraphMemo",
    "MAX_ENTRY_BYTES",
    "PRIVATE_MODE",
    "SpecifierStore",
    "WARN_PREFIX",
    "BLOB_MAX_BYTES",
    "cached_blob",
    "decode_facts",
    "encode_facts",
    "facts_parser_versions",
    "graph_key",
    "keep_blob",
    "open_cache",
    "open_graph_memo",
    "open_specifiers",
    "seal",
    "unseal",
]
