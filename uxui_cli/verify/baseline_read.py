"""Read the Baseline file a verify run filters through (Story 7.4; FR-52; AD-9, AD-13, AD-22).

`paths.baseline` (default `<paths.root>/governance/uxui-baseline.json`): with the project config, from the work tree
through the one safe reader (`safe_read.read_project_file`: inside the root, no symlink, regular file, size cap) or
from the index in a `--scope staged` run; next to an external `--config` (Story 5.7) like every seeded file. No file:
no Baseline. A refused, oversized, non-UTF-8 or invalid file is `BASELINE_INVALID` (`baseline.load_baseline`).
Bytes found valid are remembered in the private verify cache (key: CLI version, schema, fingerprint formula, SHA-256
of the bytes), so a later run on the same bytes skips the schema and fingerprint checks; an invalid file is checked
again in every run.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from ..config import config_path as seeded_path
from ..kernel import VERSION
from .baseline import Baseline, baseline_invalid, baseline_schema, load_baseline
from .cache import CacheDir, CacheTally, open_cache
from .fingerprint import FINGERPRINT_VERSION
from .config_source import resolve_config_source, seeded_file
from .index_view import IndexView
from .safe_read import read_project_file, too_large_reason

BASELINE_KEY = "baseline"
# Verify cache entry «these Baseline bytes are valid» (the checks of `load_baseline` take seconds on ~150k entries).
VERDICT_PREFIX = "baseline-valid-"
BASELINE_VERDICT_VERSION = "1"
VALID_KEY = "validSha256"
# Largest Baseline read: about 200 000 entries of ~300 bytes; a larger file is refused, never read in part.
BASELINE_MAX_BYTES = 64 * 1024 * 1024
NOT_UTF8_REASON = "not UTF-8 text"


def _text(data: bytes, label: str) -> str:
    if len(data) > BASELINE_MAX_BYTES:
        raise baseline_invalid(label, [{"pointer": "", "error": too_large_reason(BASELINE_MAX_BYTES)}])
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError as e:
        raise baseline_invalid(label, [{"pointer": "", "error": NOT_UTF8_REASON}]) from e


def _verdict_key(data: bytes) -> tuple[str, dict[str, str]]:
    """Cache key and value of «these bytes are a valid Baseline» for this CLI, schema and fingerprint formula."""
    digest = hashlib.sha256(data).hexdigest()
    schema = hashlib.sha256(json.dumps(baseline_schema(), sort_keys=True).encode("utf-8")).hexdigest()
    parts = [VERSION, BASELINE_VERDICT_VERSION, schema, FINGERPRINT_VERSION, digest]
    return VERDICT_PREFIX + hashlib.sha256(json.dumps(parts).encode("utf-8")).hexdigest(), {VALID_KEY: digest}


def baseline_of_bytes(data: bytes, label: str, cache: CacheDir | None = None,
                      tally: CacheTally | None = None) -> Baseline:
    """The Baseline in `data` (read from `label`), or `BASELINE_INVALID` (too large, not UTF-8, invalid). With the
    verify cache, bytes a run already found valid are not checked again (only a valid verdict is ever kept).
    Story 7.6a: the verdict is one cache item of `tally`."""
    text = _text(data, label)
    if cache is None or not cache.on:
        return load_baseline(text, label)
    key, verdict = _verdict_key(data)
    hit = cache.get(key) == verdict
    if tally is not None:
        tally.count(hit)
    if hit:
        return load_baseline(text, label, checked=True)
    baseline = load_baseline(text, label)
    cache.put(key, verdict)
    return baseline


def read_baseline(root: Path, config_arg: str, cfg: dict[str, Any], view: IndexView | None,
                  tally: CacheTally | None = None) -> Baseline | None:
    """The run's Baseline, None when the file does not exist (`tally`: Story 7.6a, the verdict cache item)."""
    source = resolve_config_source(root, config_arg)
    if source.external:
        path = seeded_file(root, source, cfg, BASELINE_KEY, exists=False)
        if not path.is_file():
            return None
        if path.stat().st_size > BASELINE_MAX_BYTES:
            raise baseline_invalid(str(path), [{"pointer": "", "error": too_large_reason(BASELINE_MAX_BYTES)}])
        return baseline_of_bytes(path.read_bytes(), str(path), open_cache(), tally)
    rel = seeded_path(cfg, BASELINE_KEY)
    if view is not None:
        return baseline_of_bytes(view.read_bytes(rel), rel, open_cache(), tally) if view.is_file(rel) else None
    read = read_project_file(root, rel, BASELINE_MAX_BYTES)
    if read.refused is not None:
        raise baseline_invalid(rel, [{"pointer": "", "error": read.refused}])
    return None if read.data is None else baseline_of_bytes(read.data, rel, open_cache(), tally)
